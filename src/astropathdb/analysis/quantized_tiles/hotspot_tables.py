"""The CD8 hotspot tables of an AstroPath database, built through ``CasJobs``."""

import warnings
from collections.abc import Sequence
from typing import Self
from uuid import uuid4

import numpy as np
import pandas as pd

from astropathdb.analysis.analysis_utils import AnalysisBase
from astropathdb.analysis.quantized_tiles import _hotspot_sql as sql
from astropathdb.db_io.build_astrodb import AstroDB
from astropathdb.logging._log_constants import WARN
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    CasJobsLoginError,
    CasJobsRequestError,
    DatabaseEntryNotFoundError,
)
from astropathdb.logging.warnings import astropathdb_warning
from astropathdb.shared._constants import APDBTCONST, CASJOBSDCONST, HOTSPOTREF


def _sql_text(value: str) -> str:
    """Escape ``value`` for a T-SQL string literal."""
    return value.replace("'", "''")


class _HotspotPanel:
    """Resolve the database facts a hotspot batch takes as literals from ``astrodb``'s tables.

    Every lookup raises before a statement of the batch is sent.
    """

    def __init__(self, astrodb: AstroDB) -> None:
        self._astrodb = astrodb

    def _select(
        self, table: pd.DataFrame, column: str, names: Sequence | None, argument: str
    ) -> pd.DataFrame:
        """Rows of ``table`` whose ``column`` matches ``names`` in any letter case, or all."""
        if names is None:
            return table
        keys = table[column].astype(str).str.lower()
        requested = [str(name).lower() for name in np.atleast_1d(names)]
        missing = [name for name in requested if name not in set(keys)]
        if missing or not requested:
            raise DatabaseEntryNotFoundError(
                argument, missing, table[column].tolist(), database=self._astrodb.database
            )
        return table[keys.isin(requested)]

    def sampleids(self, sampleid: int | Sequence[int] | None) -> list[int] | None:
        """The sorted sampleids, or ``None`` for every sample."""
        if sampleid is None:
            return None
        samples = self._astrodb.metadata.samples[APDBTCONST.SAMPLEID]
        requested = list(dict.fromkeys(np.atleast_1d(sampleid).tolist()))
        missing = [value for value in requested if value not in set(samples)]
        if missing or not requested:
            raise DatabaseEntryNotFoundError(
                APDBTCONST.SAMPLEID, missing, sorted(samples), database=self._astrodb.database
            )
        return sorted(int(value) for value in requested)

    def ptypes(self, phenotypes: Sequence[str] | None) -> list[int]:
        """The sorted ptypes of ``phenotypes``, or of every phenotype and the pooled one.

        The pooled phenotype is ``max(ptype) + 1``, as ``pCaptureDensity`` numbers it.
        """
        table = self._astrodb.cellmeta.phenotype[[APDBTCONST.PTYPE, APDBTCONST.PHENOTYPE]]
        pooled = [(table[APDBTCONST.PTYPE].max() + 1, HOTSPOTREF.POOLED_PHENOTYPE)]
        table = pd.concat([table, pd.DataFrame(pooled, columns=table.columns)])
        rows = self._select(table, APDBTCONST.PHENOTYPE, phenotypes, "phenotypes")
        return sorted(int(ptype) for ptype in rows[APDBTCONST.PTYPE])

    def _targets(self) -> pd.DataFrame:
        """Each target with its 'opal', 'flux' column, and 'targettype', once."""
        config = self._astrodb.cellmeta.mergeconfig
        targets = config[[APDBTCONST.TARGET, "opal", "compartment", "targettype"]]
        targets = targets.drop_duplicates([APDBTCONST.TARGET, "opal", "compartment"])
        flux = "C" + targets["compartment"] + targets["opal"]
        return targets.assign(flux=flux).reset_index(drop=True)

    def ranking(self) -> tuple[int, str]:
        """The ranking phenotype's ptype and the SQL sum of its flux columns."""
        ptype = self.ptypes([HOTSPOTREF.RANKING_PHENOTYPE])[0]
        targets = self._targets()
        rows = self._select(
            targets, APDBTCONST.TARGET, [HOTSPOTREF.RANKING_PHENOTYPE], APDBTCONST.TARGET
        )
        return ptype, "+".join(f"coalesce({column},0)" for column in rows["flux"])

    def markers(self, names: Sequence[str] | None) -> pd.DataFrame:
        """The expression markers with their 'target', 'opal', 'flux', 'val', and 'bit'."""
        targets = self._targets()
        targets = targets[targets["targettype"] == "Expression"]
        expr = self._astrodb.cellmeta.exprphenotype.assign(
            opal=lambda frame: frame["expr"].str.removeprefix("Opal")
        )
        markers = targets.merge(expr[["opal", "val", "bit"]], on="opal")
        return self._select(markers, APDBTCONST.TARGET, names, "expression_markers")


class _MyDBTable:
    """A 'MyDB' table that one long job fills; it is dropped on exit, also after an error.

    A failed drop warns with the table name and leaves the job's error in place.
    """

    def __init__(self, astrodb: AstroDB, definition: str) -> None:
        self._astrodb = astrodb
        self._definition = definition
        self.name = f"{HOTSPOTREF.MYDB_TABLE_PREFIX}{uuid4().hex[:12]}"

    def __enter__(self) -> Self:
        self._query(sql.CREATE_TABLE.format(table=self.name, definition=self._definition))
        return self

    def __exit__(self, *_: object) -> None:
        try:
            self._query(sql.DROP_TABLE.format(table=self.name))
        except (
            CasJobsConnectionError,
            CasJobsConnectionRefusedError,
            CasJobsLoginError,
            CasJobsRequestError,
        ) as err:
            with astropathdb_warning():
                warnings.warn(WARN.MYDB_TABLE_NOT_DROPPED % (self.name, err), stacklevel=2)

    def _query(self, statement: str) -> pd.DataFrame:
        return self._astrodb.query(statement, db=CASJOBSDCONST.DEFAULT_DATABASE)

    def read(self, columns: str, order: str) -> pd.DataFrame:
        """Read the table's ``columns`` in ``order``."""
        return self._query(
            sql.READ_TABLE.format(columns=columns, table=self.name, order=order)
        )


class _HotspotFields(AnalysisBase):
    """Build the ranked-fields table in one batch, as a CasJobs job or an ordinary query."""

    _columns = HOTSPOTREF.FIELD_COLUMNS
    _definition = sql.FIELDS_TABLE
    _source = "#hotspot_result"
    _order = "sampleid, p, r"

    def __init__(
        self,
        *,
        astrodb: AstroDB,
        sampleid: int | Sequence[int] | None = None,
        long: bool = True,
    ) -> None:
        super().__init__(astrodb=astrodb)
        self._long = long
        self._panel = _HotspotPanel(astrodb)
        self._sampleids = self._panel.sampleids(sampleid)
        self._ranking = self._panel.ranking()

    def _samples(self) -> str:
        if self._sampleids is None:
            return sql.SAMPLES.format(where="")
        return sql.SAMPLES.format(
            where=f" where sampleid in ({', '.join(map(str, self._sampleids))})"
        )

    def _ranked_fields(self) -> str:
        ptype, flux = self._ranking
        tumor_low, tumor_high = HOTSPOTREF.TUMOR_FRACTION
        reduced = sql.REDUCED_TUMOR_FIELDS.format(buffer=f"{HOTSPOTREF.ANNOTATION_BUFFER:g}")
        ranked = sql.RANKED_FIELDS.format(
            tumor_low=f"{tumor_low:g}",
            tumor_high=f"{tumor_high:g}",
            annotation_fraction=f"{HOTSPOTREF.ANNOTATION_FRACTION:g}",
            ptype=ptype,
            flux=flux,
        )
        return self._samples() + reduced + ranked

    def _statements(self) -> str:
        """Every statement of the batch but the last, which reads the rows from ``_source``."""
        return self._ranked_fields()

    def build_and_run_query(self) -> None:
        """Run the batch and keep its rows in ``output_data``."""
        columns = ", ".join(self._columns)
        statements = self._statements()
        if not self._long:
            last = sql.SELECT_RESULT.format(
                columns=columns, source=self._source, order=self._order
            )
            self.output_data = self.astrodb.query(statements + last)
            return
        with _MyDBTable(self.astrodb, self._definition) as table:
            last = sql.INSERT_RESULT.format(
                table=table.name, columns=columns, source=self._source
            )
            self.astrodb.query(statements + last, long=True)
            self.output_data = table.read(columns, self._order)


class _HotspotDensityTable(_HotspotFields):
    """Build the density table, ranked fields included, in one batch."""

    _columns = HOTSPOTREF.DENSITY_COLUMNS
    _definition = sql.DENSITY_TABLE
    _source = "#long_results"
    _order = "id"

    def __init__(
        self,
        *,
        astrodb: AstroDB,
        expression_markers: Sequence[str] | None = None,
        phenotypes: Sequence[str] | None = None,
        sampleid: int | Sequence[int] | None = None,
        long: bool = True,
    ) -> None:
        super().__init__(astrodb=astrodb, sampleid=sampleid, long=long)
        self._markers = self._panel.markers(expression_markers)
        self._ptypes = self._panel.ptypes(phenotypes)

    def _marker_densities(self) -> str:
        labels = ", ".join(f"({c})" for c in range(1, HOTSPOTREF.QUANTILES + 1))
        statements = []
        for i, marker in enumerate(self._markers.itertuples()):
            values = {
                "m": f"m{i}",
                "val": marker.val,
                "bit": marker.bit,
                "opal": marker.opal,
                "flux": marker.flux,
                "target": _sql_text(marker.target),
                "expression": _sql_text(marker.target.lower()),
                "labels": f"(values {labels})",
                "area_unit": f"{HOTSPOTREF.AREA_UNIT:.0E}",
            }
            statements.append(sql.MARKER_TERTILES.format(**values))
            statements.append(sql.MARKER_DENSITIES.format(**values))
        return "".join(statements)

    def _statements(self) -> str:
        quantile_list = ",".join(
            f"{_sql_text(target)}-{HOTSPOTREF.QUANTILES}" for target in self._markers["target"]
        )
        inputs = sql.DENSITY_INPUTS.format(
            quantile_list=quantile_list, mrank=HOTSPOTREF.MRANK, run=HOTSPOTREF.RUN
        )
        names = sql.DENSITY_NAMES.format(ptypes=", ".join(map(str, self._ptypes)))
        return self._ranked_fields() + inputs + self._marker_densities() + names


def get_hotspot_fields(
    *, astrodb: AstroDB, sampleid: int | Sequence[int] | None = None, long: bool = True
) -> pd.DataFrame:
    """Rank the tumor fields of each sample by their density of CD8 cells.

    The fields are those whose primary area is 5% to 100% tumor, measured against the
    tumor annotation smoothed by a 100 pixel buffer, and at least 25% inside the
    annotation. Within a sample, the fields are ranked by CD8 cell density, then by the
    density of CD8 marker flux, then by ``hpfid``, so the ranks are the same on every run.

    Each ranked field gets the fraction ``p`` of its sample's fields ranked before it,
    rounded up to hundredths. The rank grid is the set of fractions over all the samples
    passed: a sample with no field at a fraction of the grid gets a row with ``hpfid`` 0
    and zero values there. The grid is computed over the samples passed, so a subset of
    samples is not a slice of the whole-cohort table.

    Args:
        astrodb: The connection, in the context of the database to rank.
        sampleid: The samples to rank. Defaults to every sample of the database.
        long: Run as a ``CasJobs`` job, needed for a whole database. ``False`` sends an
            ordinary query, which stays under its 60 second limit only for a few
            samples.

    Returns:
        One row per ranked field or grid fraction, with 'sampleid', 'hpfid', 'annoarea',
        'primarea', 'cellcount', 'cell_d', 'cellflux', 'cellflux_d', the rank 'r', and
        the fraction 'p', ordered by 'sampleid', 'p', and 'r'. Areas are in pixels.

    Raises:
        DatabaseEntryNotFoundError: A sample is not in the database, ``sampleid`` is
            empty, or the database has no CD8 phenotype.
        CasJobsJobError: The ``CasJobs`` job failed or was cancelled.

    Examples:
        .. code-block:: python

            from astropathdb import AstroDB
            from astropathdb.analysis import get_hotspot_fields

            astrodb = AstroDB(database="apmifwsi001_DR2")
            fields = get_hotspot_fields(astrodb=astrodb)
    """
    builder = _HotspotFields(astrodb=astrodb, sampleid=sampleid, long=long)
    builder.build_and_run_query()
    return builder.output_data


def get_hotspot_density_table(
    *,
    astrodb: AstroDB,
    expression_markers: Sequence[str] | None = None,
    phenotypes: Sequence[str] | None = None,
    sampleid: int | Sequence[int] | None = None,
    long: bool = True,
) -> pd.DataFrame:
    """Measure cell densities over each sample's CD8 hotspot fields, from the top rank down.

    The fields are ranked as :func:`~.get_hotspot_fields` ranks them, and ``mrank`` takes
    each fraction of its rank grid above 0. At each ``mrank``, ``dens`` is the number of
    cells in the fields ranked at or above that fraction, per 4E6 square pixels of their
    annotated area, which is one square millimetre at 0.5 micron per pixel. Cells are
    counted by phenotype and, for each expression marker, as positive or negative for it.
    The positive cells are also split into three tertiles of the marker's flux, with ties
    in flux broken by cell. The tertile cuts and the rank grid are computed over the
    samples passed, so a subset of samples is not a slice of the whole-cohort table.

    Each row's ``mytype`` names the cells as ``'<phenotype>;all'``,
    ``'<phenotype>;<MARKER>-'``, ``'<phenotype>;<MARKER>+'``, or
    ``'<phenotype>;<MARKER>+;<MARKER>:<k>of3'``, with the marker spelled as the database
    spells it. The phenotype ``'all'`` is the sum over every phenotype of the database and
    has each of these rows but ``'all;all'``. The table is in the form
    :func:`~.estimate_density_table_auc` reads.

    Args:
        astrodb: The connection, in the context of the database to measure.
        expression_markers: The expression markers, by name in any letter case. Defaults
            to every expression marker of the database.
        phenotypes: The phenotypes to keep, by name in any letter case, where 'all' is
            the sum over every phenotype. Defaults to every phenotype of the database and
            'all'.
        sampleid: The samples to measure. Defaults to every sample of the database.
        long: Run as a ``CasJobs`` job, needed for a whole database. ``False`` sends an
            ordinary query, which stays under its 60 second limit only for a few
            samples.

    Returns:
        One row per sample, cell type, and rank fraction, with 'id', 'sampleid',
        'mytype', 'dens', 'mrank', 'run' (always 1), and the lowercase marker name
        'expression' ('all' for the rows of all cells), ordered by 'id'.

    Raises:
        DatabaseEntryNotFoundError: An expression marker, a phenotype, or a sample is not
            in the database, one of ``expression_markers``, ``phenotypes``, or
            ``sampleid`` is empty, or the database has no CD8 phenotype.
        CasJobsJobError: The ``CasJobs`` job failed or was cancelled.

    Examples:
        .. code-block:: python

            from astropathdb import AstroDB
            from astropathdb.analysis import get_hotspot_density_table

            astrodb = AstroDB(database="apmifwsi001_DR2")
            density = get_hotspot_density_table(
                astrodb=astrodb, expression_markers=["PD1"], phenotypes=["CD8", "Tumor"]
            )
    """
    builder = _HotspotDensityTable(
        astrodb=astrodb,
        expression_markers=expression_markers,
        phenotypes=phenotypes,
        sampleid=sampleid,
        long=long,
    )
    builder.build_and_run_query()
    return builder.output_data
