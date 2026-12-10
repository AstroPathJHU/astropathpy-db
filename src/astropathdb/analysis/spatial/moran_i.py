"""Global and local Moran's I of cell values from the AstroPath neighbor tables."""

from collections.abc import Sequence

import numpy as np
import pandas as pd
from sidus.utils._utils import _as_list

from astropathdb.analysis.analysis_utils import AnalysisBase
from astropathdb.analysis.spatial._statistics import (
    QUADRANTS,
    benjamini_hochberg,
    binary_p_values,
    local_morans_i,
    morans_i_from_sums,
)
from astropathdb.db_io._mirrors import CellMeta
from astropathdb.db_io.dbconnect import AstroDB
from astropathdb.logging.exceptions import MoransIInputError
from astropathdb.shared._constants import APDBTCONST
from astropathdb.shared._docs import _docstring

# Cells per statement: the server refuses statements near 75 s of queue time.
_CHUNK_CELLS = 100_000
_NOT_SIGNIFICANT = "ns"
_NULLS = ("random_field", "labeling")
_LAG = "cast(e.s{j} as float) / nullif(e.k{j}, 0)"

# Per-marker sums that add across chunks, keyed by the ``morans_i_from_sums`` argument.
_SUMS = {
    "n": "count_big(c.v{j})",
    "sum_value": "sum(cast(c.v{j} as float))",
    "sum_squares": "sum(cast(c.v{j} as float) * c.v{j})",
    "n_with_neighbors": "count_big(case when e.k{j} > 0 then c.v{j} end)",
    "sum_value_with_neighbors": "sum(case when e.k{j} > 0 then cast(c.v{j} as float) end)",
    "sum_lag": f"sum(case when c.v{{j}} is not null then {_LAG} end)",
    "sum_value_lag": f"sum(c.v{{j}} * {_LAG})",
}


def _indicator(column: str, test: str) -> str:
    """A T-SQL 0/1 value of a test on a column."""
    return f"case when {test.format(column)} then 1 else 0 end"


def _marker_columns(
    cells: pd.DataFrame, prefix: str, n_markers: int, dtype: type
) -> np.ndarray:
    """The ``(cells, markers)`` array of one per-marker column family."""
    return cells[[f"{prefix}{j}" for j in range(n_markers)]].to_numpy(dtype)


class _Positivity:
    """A 0/1 value per marker: lineage phenotypes except ``Other``, then expression markers.

    ``panel`` maps each marker to its ``(cell value, neighbor value)`` T-SQL expressions; the
    first reads ``dbo.celltag`` as ``c`` and the second the ``dbo.neighbors`` pair ``nb``.
    """

    random = True
    pair_join = ""
    cell_ctes = (
        (
            "r as (select nb.c1, count_big(*) as n_random from dbo.neighborsdr nb"
            " where {pairs} group by nb.c1)"
        ),
    )
    cell_joins = " left join r on r.c1 = c.cellid"

    def __init__(self, panel: dict[str, tuple[str, str]]) -> None:
        self.panel = panel

    @staticmethod
    def full_panel(cellmeta: CellMeta) -> dict[str, tuple[str, str]]:
        """Every marker of the mode, in panel order."""
        panel = {
            name: (
                _indicator("ptype", f"{{}} = {code}"),
                _indicator("ptype2", f"{{}} = {code}"),
            )
            for code, name in cellmeta.phenotype[["ptype", "phenotype"]].itertuples(
                index=False
            )
            if name != "Other"
        }
        for name, bit in cellmeta.exprmarkers[["target", "val"]].itertuples(index=False):
            test = f"({{}} & {bit}) = {bit}"
            panel[name] = (_indicator("exprphenotype", test), _indicator("pexp2", test))
        return panel

    def cell_columns(self) -> str:
        """Per-cell columns: neighbor count, then each marker's value and positive neighbors."""
        markers = ", ".join(
            f"c.v{j}, coalesce(e.s{j}, 0) as s{j}" for j in range(len(self.panel))
        )
        # An indicator is never NULL, so the first marker counts every neighbor.
        return (
            f"coalesce(e.k0, 0) as n_neighbors, {markers}, coalesce(r.n_random, 0) as n_random"
        )

    @staticmethod
    def n_neighbors(cells: pd.DataFrame) -> np.ndarray:
        """Each cell's neighbor count, shared by every marker."""
        return cells[["n_neighbors"]].to_numpy(np.int64)

    def significance(
        self,
        cells: pd.DataFrame,
        value: np.ndarray,
        n_neighbors: np.ndarray,
        sample: pd.Series,
    ) -> dict[str, np.ndarray]:
        """Each null's p-value, q-value and excess of positive neighbors per cell and marker."""
        random_neighbors = cells[["n_random"]].to_numpy(np.int64)
        tests = binary_p_values(
            value=value,
            n_neighbors=n_neighbors,
            positive_neighbors=_marker_columns(cells, "s", len(self.panel), np.int64),
            random_neighbors=random_neighbors,
            n_positive=value.sum(axis=0),
            n_cells=len(cells),
            n_random=int(sample["n_random"]),
        )
        out = {"n_random": np.broadcast_to(random_neighbors, value.shape)}
        for null, (p, excess) in tests.items():
            q = benjamini_hochberg(p)
            out |= {f"p_{null}": p, f"q_{null}": q, f"excess_{null}": excess}
        return out


class _Intensity:
    """``log(1 + intensity)`` of each expression column, named by its target.

    ``panel`` maps each marker to its ``(cell value, neighbor value)`` T-SQL expressions; the
    first reads ``dbo.celltag`` as ``c`` and the second the neighbor's row ``t``. A NULL
    intensity leaves the cell out of that marker, as a cell and as a neighbor.
    """

    random = False
    pair_join = " join dbo.celltag t on t.sampleid = {sampleid} and t.cellid = nb.c2"
    cell_ctes = ()
    cell_joins = ""

    def __init__(self, panel: dict[str, tuple[str, str]]) -> None:
        self.panel = panel

    @staticmethod
    def full_panel(cellmeta: CellMeta) -> dict[str, tuple[str, str]]:
        """Every marker of the mode, in panel order."""
        return {
            target: (f"log(1 + cast(c.{col} as float))", f"log(1 + cast(t.{col} as float))")
            for target, col in zip(
                cellmeta.expression_targets, cellmeta.expression_columns, strict=True
            )
        }

    def cell_columns(self) -> str:
        """Per marker: value, neighbors with a value, and their sum; floats as ``real``."""
        return ", ".join(
            f"cast(c.v{j} as real) as v{j}, coalesce(e.k{j}, 0) as k{j},"
            f" cast(e.s{j} as real) as s{j}"
            for j in range(len(self.panel))
        )

    def n_neighbors(self, cells: pd.DataFrame) -> np.ndarray:
        """Each cell's neighbors with a value, per marker."""
        return _marker_columns(cells, "k", len(self.panel), np.int64)

    @staticmethod
    def significance(
        _cells: pd.DataFrame, _value: np.ndarray, _n_neighbors: np.ndarray, _sample: pd.Series
    ) -> dict[str, np.ndarray]:
        """No test for a continuous value."""
        return {}


_MODES = {"positivity": _Positivity, "intensity": _Intensity}


class MoransI(AnalysisBase):
    """Global Moran's I per sample and marker, summed on the server over cell id ranges."""

    def __init__(
        self,
        astrodb: AstroDB,
        sampleid: int | str | Sequence[int | str],
        *,
        marker: str | Sequence[str] | None = None,
        value: str = "positivity",
        distance: float | None = None,
    ) -> None:
        super().__init__(astrodb=astrodb)
        if value not in _MODES:
            raise MoransIInputError(MoransIInputError.UNKNOWN_VALUE, (tuple(_MODES), value))
        if distance is not None and not distance > 0:
            raise MoransIInputError(MoransIInputError.NONPOSITIVE_DISTANCE, distance)
        #
        self._value = value
        self._distance = None if distance is None else float(distance)
        self._sampleids = sorted({int(s) for s in _as_list(sampleid)})
        mode = _MODES[value]
        self._mode = mode(self._select_markers(mode.full_panel(astrodb.cellmeta), marker))

    @property
    def _with_random(self) -> bool:
        """Whether the summary counts each sample's random points."""
        return False

    def _select_markers(
        self, panel: dict[str, tuple[str, str]], marker: str | Sequence[str] | None
    ) -> dict[str, tuple[str, str]]:
        """The requested markers of the value mode's panel, in panel order."""
        if marker is None:
            return panel
        requested = set(_as_list(marker))
        unknown = sorted(requested - set(panel))
        if unknown:
            base = (unknown, self._value, ", ".join(panel))
            raise MoransIInputError(MoransIInputError.UNKNOWN_MARKER, base)
        return {name: sql for name, sql in panel.items() if name in requested}

    def _summary_statement(self) -> str:
        """Each sample's chunk starts, last cell id, ``pscale`` and, if needed, random points."""
        samples = ", ".join(map(str, self._sampleids))
        random_column, random_join = "", ""
        if self._with_random:
            random_column = ", coalesce(r.n_random, 0) as n_random"
            random_join = (
                " left join (select sampleid, count_big(*) as n_random from dbo.randomcell"
                f" where sampleid in ({samples}) group by sampleid) r"
                " on r.sampleid = c.sampleid"
            )
        return (
            "with c as (select sampleid, cellid, row_number() over (partition by sampleid"
            f" order by cellid) - 1 as rn from dbo.celltag where sampleid in ({samples})),"
            " m as (select sampleid, max(cellid) as cell_high from dbo.celltag"
            f" where sampleid in ({samples}) group by sampleid)"
            " select c.sampleid, c.cellid as cell_low, m.cell_high,"
            f" p.value as pscale{random_column} from c join m on m.sampleid = c.sampleid"
            " join dbo.constants p on p.sampleid = c.sampleid and p.name = 'pscale'"
            f"{random_join} where c.rn % {_CHUNK_CELLS} = 0"
        )

    def _query_samples(self) -> tuple[list[tuple[int, int, int]], pd.DataFrame]:
        """Each chunk's ``(sampleid, low, high)`` and the per-sample fields by ``sampleid``.

        Both chunk ends are included. The samples and the distance are validated here.
        """
        rows = self.astrodb.query(self._summary_statement())
        unknown = sorted(set(self._sampleids) - set(rows["sampleid"]))
        if unknown:
            base = (unknown, self.astrodb.database)
            raise MoransIInputError(MoransIInputError.UNKNOWN_SAMPLE, base)
        #
        rows = rows.sort_values(["sampleid", "cell_low"], ignore_index=True)
        cap = APDBTCONST.NEIGHBOR_CAP_PIXELS
        samples = rows.groupby("sampleid").first().drop(columns=["cell_low", "cell_high"])
        if self._distance is not None:
            beyond = samples["pscale"][self._distance * samples["pscale"] >= cap]
            if not beyond.empty:
                base = (self._distance, beyond.index[0], cap / beyond.iloc[0])
                raise MoransIInputError(MoransIInputError.DISTANCE_AT_CAP, base)
        samples["distance"] = (
            cap / samples["pscale"] if self._distance is None else self._distance
        )
        #
        following = rows.groupby("sampleid")["cell_low"].shift(-1)
        high = following.sub(1).fillna(rows["cell_high"]).astype(np.int64)
        chunks = zip(
            rows["sampleid"].tolist(), rows["cell_low"].tolist(), high.tolist(), strict=True
        )
        return list(chunks), samples

    def _pairs(self, sampleid: int, low: int, high: int) -> str:
        """The condition keeping one chunk's neighbor pairs ``nb`` within the cut-off."""
        # A closed range: an open bound plans slowly.
        cut_off = "" if self._distance is None else " and nb.dist <= @dpx"
        return f"nb.sampleid = {sampleid} and nb.c1 between {low} and {high}{cut_off}"

    def _ctes(self, sampleid: int, low: int, high: int) -> list[str]:
        """Cell values ``c`` and per-cell neighbor counts and sums ``e`` of one chunk."""
        values = ", ".join(
            f"{cell} as v{j}" for j, (cell, _) in enumerate(self._mode.panel.values())
        )
        cells = (
            f"c as (select c.cellid, c.px, c.py, {values} from dbo.celltag c"
            f" where c.sampleid = {sampleid} and c.cellid between {low} and {high})"
        )
        sums = ", ".join(
            f"count({pair}) as k{j}, sum({pair}) as s{j}"
            for j, (_, pair) in enumerate(self._mode.panel.values())
        )
        pairs = (
            f"e as (select nb.c1, {sums} from dbo.neighbors nb"
            f"{self._mode.pair_join.format(sampleid=sampleid)}"
            f" where {self._pairs(sampleid, low, high)} group by nb.c1)"
        )
        return [cells, pairs]

    def _select(self, sampleid: int) -> str:
        """The per-marker sums of one chunk."""
        sums = ", ".join(
            f"{template.format(j=j)} as {name}_{j}"
            for j in range(len(self._mode.panel))
            for name, template in _SUMS.items()
        )
        return f"select {sampleid} as sampleid, {sums} from c left join e on e.c1 = c.cellid"

    def _chunk_statement(self, sampleid: int, low: int, high: int) -> str:
        """One statement over one chunk; its rows carry the sample id."""
        declare = ""
        if self._distance is not None:
            declare = (
                f"declare @dpx float = {self._distance!r} * (select value from dbo.constants"
                f" where sampleid = {sampleid} and name = 'pscale'); "
            )
        ctes = ", ".join(self._ctes(sampleid, low, high))
        return f"{declare}with {ctes} {self._select(sampleid)}"

    def _assemble(self, chunks: pd.DataFrame, samples: pd.DataFrame) -> pd.DataFrame:
        """One row per sample and marker from the chunk sums."""
        markers = list(self._mode.panel)
        totals = chunks.set_index("sampleid").astype(float).groupby(level=0).sum()
        sums = {
            name: totals[[f"{name}_{j}" for j in range(len(markers))]].to_numpy()
            for name in _SUMS
        }
        sampleids = totals.index.to_numpy(int)
        out = pd.DataFrame(
            {
                "sampleid": np.repeat(sampleids, len(markers)),
                "marker": pd.Categorical(markers * len(sampleids), categories=markers),
                "distance": np.repeat(samples.loc[sampleids, "distance"], len(markers)),
                "n": sums["n"].ravel().astype(np.int64),
                "n_with_neighbors": sums["n_with_neighbors"].ravel().astype(np.int64),
                "mean": sums["sum_value"].ravel(),
                "morans_i": morans_i_from_sums(**sums).ravel(),
            }
        )
        out["mean"] /= out["n"]
        return out

    def build_and_run_query(self) -> None:
        """Run the summary query, then one statement per chunk in parallel."""
        chunks, samples = self._query_samples()
        statements = [self._chunk_statement(*chunk) for chunk in chunks]
        sums = self.astrodb.query(statements, output_format="pandas_concat")
        self.output_data = self._assemble(sums, samples)


class LocalMoransI(MoransI):
    """Local Moran's I per cell and marker, with exact p-values for positivity.

    Each chunk returns one row per cell; statistics that need the whole sample (mean,
    standard deviation, positive totals, and the multiple-testing correction) are taken
    after every chunk of a sample has arrived.
    """

    @property
    def _with_random(self) -> bool:
        """Whether the summary counts each sample's random points."""
        return self._mode.random

    def _ctes(self, sampleid: int, low: int, high: int) -> list[str]:
        """Add the value mode's per-cell CTEs."""
        pairs = self._pairs(sampleid, low, high)
        cell_ctes = [cte.format(pairs=pairs) for cte in self._mode.cell_ctes]
        return [*super()._ctes(sampleid, low, high), *cell_ctes]

    def _select(self, sampleid: int) -> str:
        """One row per cell with the value mode's per-cell columns."""
        return (
            f"select {sampleid} as sampleid, c.cellid, c.px, c.py,"
            f" {self._mode.cell_columns()}"
            f" from c left join e on e.c1 = c.cellid{self._mode.cell_joins}"
        )

    def _sample_frame(self, cells: pd.DataFrame, sample: pd.Series) -> pd.DataFrame:
        """One sample's long frame, marker-major, without cells lacking a value."""
        n_markers = len(self._mode.panel)
        value = _marker_columns(cells, "v", n_markers, float)
        n_neighbors = self._mode.n_neighbors(cells)
        positive = _marker_columns(cells, "s", n_markers, float)
        lag = np.divide(
            positive, n_neighbors, out=np.full(value.shape, np.nan), where=n_neighbors > 0
        )
        z, lag, local_i, quadrant = local_morans_i(value, lag)
        stats = {"value": value, "z": z, "lag": lag, "local_i": local_i, "quadrant": quadrant}
        stats["n_neighbors"] = np.broadcast_to(n_neighbors, value.shape)
        stats |= self._mode.significance(cells, value, n_neighbors, sample)
        #
        frame = pd.DataFrame(
            {
                "sampleid": int(sample.name),
                **{
                    col: np.tile(cells[col].to_numpy(), n_markers)
                    for col in ("cellid", "px", "py")
                },
                "marker": np.repeat(list(self._mode.panel), len(cells)),
                "distance": sample["distance"],
                **{name: values.T.ravel() for name, values in stats.items()},
            }
        )
        return frame[frame["value"].notna()]

    def _assemble(self, chunks: pd.DataFrame, samples: pd.DataFrame) -> pd.DataFrame:
        """One row per cell and marker, sorted by sample, panel order and cell id."""
        chunks = chunks.sort_values(["sampleid", "cellid"], ignore_index=True)
        out = pd.concat(
            [
                self._sample_frame(cells, samples.loc[sampleid])
                for sampleid, cells in chunks.groupby("sampleid", sort=True)
            ],
            ignore_index=True,
        )
        out["cellid"] = out["cellid"].astype(np.int64)
        out["marker"] = pd.Categorical(out["marker"], categories=list(self._mode.panel))
        quadrant = out["quadrant"]
        out["quadrant"] = pd.Categorical(quadrant.mask(quadrant == ""), categories=QUADRANTS)
        return out


@_docstring.interpd
def get_morans_i(
    astrodb: AstroDB,
    sampleid: int | str | Sequence[int | str],
    *,
    marker: str | Sequence[str] | None = None,
    value: str = "positivity",
    distance: float | None = None,
) -> pd.DataFrame:
    """Global Moran's I of each marker in each sample, over its cells and their neighbors.

    Moran's I measures whether a cell's value resembles its neighbors' values: above 0
    when alike values cluster, near 0 when they are spatially random, and below 0 when
    they alternate. A cell's neighbors are the cells within ``distance``, each weighted
    equally. A cell with no neighbor counts toward the marker's mean and spread only.

    Args:
        %{morans_i_args}s

    Returns:
        One row per sample and marker, sorted by sample and then panel order, with columns
        ``sampleid``, ``marker`` (categorical in panel order), ``distance`` (the cut-off in
        microns), ``n`` (cells with a value), ``n_with_neighbors`` (of those, the cells
        with a neighbor that has a value), ``mean`` (the mean value), and ``morans_i``,
        which is NaN when every cell has the same value.

    Raises:
        %{morans_i_raises}s

    Examples:
        .. code-block:: python

            from astropathdb import AstroDB
            from astropathdb.analysis import get_morans_i

            astrodb = AstroDB(database="apmifwsi001_DR2")
            morans_i = get_morans_i(astrodb=astrodb, sampleid=[5, 27], distance=15)
    """
    analysis = MoransI(astrodb, sampleid, marker=marker, value=value, distance=distance)
    analysis.build_and_run_query()
    return analysis.output_data


@_docstring.interpd
def get_local_morans_i(
    astrodb: AstroDB,
    sampleid: int | str | Sequence[int | str],
    *,
    marker: str | Sequence[str] | None = None,
    value: str = "positivity",
    distance: float | None = None,
) -> pd.DataFrame:
    """Local Moran's I of each cell for each marker, with significance for positivity.

    A cell's local Moran's I is its standardized value times the standardized mean value
    of its neighbors, the cells within ``distance``. Its quadrant names whether the cell
    and its neighbors sit above (``H``) or below (``L``) the sample's mean, cell first.
    For positivity, two exact tests ask whether a cell has more or fewer positive
    neighbors than chance. The labeling test compares against the positive cells placed
    at random among the sample's cells, and asks whether positivity clusters. The
    random-field test compares against points spread uniformly over the tissue, and also
    responds to where cells are dense.

    Args:
        %{morans_i_args}s

    Returns:
        One row per cell and marker, sorted by sample, panel order, and ``cellid``, with
        columns ``sampleid``, ``cellid``, ``px`` and ``py`` (the cell center in pixels),
        ``marker`` (categorical in panel order), ``distance`` (the cut-off in microns),
        ``value``, ``z`` (the standardized value), ``lag`` (the standardized mean neighbor
        value), ``local_i``, ``quadrant`` (categorical ``HH``, ``LH``, ``LL``, ``HL``;
        missing for a cell with no neighbor), and ``n_neighbors`` (neighbors with a value
        for the marker). Positivity adds ``n_random`` (random points within ``distance``)
        and, for each test, the two-sided p-value (``p_labeling``, ``p_random_field``),
        its Benjamini-Hochberg q-value corrected within each sample and marker
        (``q_labeling``, ``q_random_field``), and the excess of positive neighbors over
        the test's expectation (``excess_labeling``, ``excess_random_field``), above zero
        when the cell has more positive neighbors than chance. Statistics are NaN for a
        marker whose cells all share one value.

    Raises:
        %{morans_i_raises}s

    Examples:
        Select the CD8 cells that cluster with CD8 neighbors:

        .. code-block:: python

            from astropathdb import AstroDB
            from astropathdb.analysis import get_local_morans_i

            astrodb = AstroDB(database="apmifwsi001_DR2")
            local = get_local_morans_i(astrodb=astrodb, sampleid=27, marker="CD8")
            clusters = local[(local["quadrant"] == "HH") & (local["q_labeling"] <= 0.05)]

    .. note::
        Every marker of a large sample is tens of millions of rows; select markers with
        ``marker`` to bound the result.
    """
    analysis = LocalMoransI(astrodb, sampleid, marker=marker, value=value, distance=distance)
    analysis.build_and_run_query()
    return analysis.output_data


def label_local_morans_i(
    local: pd.DataFrame, *, null: str = "random_field", alpha: float = 0.05
) -> pd.Series:
    """Label each cell and marker of a positivity result by its significant quadrant.

    A row keeps its quadrant when its q-value under ``null`` is at most ``alpha`` and the
    test found more positive neighbors than chance for an ``H`` neighbor side (``HH``,
    ``LH``) or fewer for an ``L`` side (``LL``, ``HL``). Every other row, a cell with no
    neighbor included, is ``ns``.

    Args:
        local: The result of :func:`~.get_local_morans_i` with ``value="positivity"``.
        null: The test that decides significance. ``"random_field"`` asks whether positive
            cells are denser around the cell than in the sample's random field.
            ``"labeling"`` asks whether the mix of positive cells among its neighbors
            differs from the sample's, which is the null of local Moran's I.
        alpha: The largest q-value at which a row is significant.

    Returns:
        The label of each row of ``local``, on its index: categorical ``HH``, ``LH``,
        ``LL``, ``HL``, and ``ns``.

    Raises:
        MoransIInputError: ``null`` is not ``"random_field"`` or ``"labeling"``, or
            ``local`` carries no q-values, as for an ``"intensity"`` result.

    Examples:
        Color the cells of a sample by their CD8 label with
        :class:`~sidus.plotting.spatial_plots.SpatialPlot`:

        .. code-block:: python

            from sidus import plotting as pl

            from astropathdb import AstroDB, load_astrosample
            from astropathdb.analysis import get_local_morans_i, label_local_morans_i

            astrodb = AstroDB(database="apmifwsi001_DR2")
            local = get_local_morans_i(astrodb=astrodb, sampleid=27, marker="CD8")
            labels = label_local_morans_i(local, null="labeling")
            #
            sdata = load_astrosample(
                27, astrodb=astrodb, annotations=False, cells_positions=True
            )
            cells = sdata["sampleid_27_cells_positions"]
            cells["CD8"] = labels.set_axis(local["cellid"].astype(str))
            pl.SpatialPlot(
                sdata,
                sampleid=27,
                shapes={"cells_positions": {"column": "CD8", "legend": True}},
            ).show()
    """
    if null not in _NULLS:
        raise MoransIInputError(MoransIInputError.UNKNOWN_NULL, (_NULLS, null))
    if f"q_{null}" not in local:
        raise MoransIInputError(MoransIInputError.NO_Q_VALUES, (f"q_{null}",))
    #
    high_neighbors = local["quadrant"].str[1] == "H"
    excess = local[f"excess_{null}"]
    agrees = (excess > 0).where(high_neighbors, excess < 0)
    labels = local["quadrant"].cat.add_categories(_NOT_SIGNIFICANT)
    return labels.where((local[f"q_{null}"] <= alpha) & agrees, _NOT_SIGNIFICANT)
