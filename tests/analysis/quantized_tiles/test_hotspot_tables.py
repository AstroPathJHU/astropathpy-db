"""Tests for the CD8 hotspot tables built through CasJobs."""

import re
from itertools import product

import numpy as np
import pandas as pd
import pytest

from astropathdb.analysis import (
    estimate_density_table_auc,
    get_hotspot_density_table,
    get_hotspot_fields,
)
from astropathdb.db_io import dbconnect
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsJobError,
    DatabaseEntryNotFoundError,
)
from astropathdb.shared._constants import HOTSPOTREF

# Two small samples of apmifwsi001_DR2, whose CD8 ptype is 1 with flux in CMembrane540,
# and whose PD1 has bit value 64 with flux in CMembrane650.
SAMPLES = [27, 71]


@pytest.fixture(scope="module")
def fields(astrodb_apmifwsi001_dr2):
    """The ranked fields of the two samples, from an ordinary query."""
    return get_hotspot_fields(astrodb=astrodb_apmifwsi001_dr2, sampleid=SAMPLES, long=False)


@pytest.fixture(scope="module")
def density(astrodb_apmifwsi001_dr2):
    """The PD1 density table of CD8 and Tumor cells in the two samples, from an ordinary query."""
    return get_hotspot_density_table(
        astrodb=astrodb_apmifwsi001_dr2,
        expression_markers=["PD1"],
        phenotypes=["CD8", "Tumor"],
        sampleid=SAMPLES,
        long=False,
    )


@pytest.fixture
def panel_astrodb(offline_astrodb, mocker):
    """An offline apmifwsi001_DR2 with its panel tables, a log of its statements, and CasJobs."""
    astrodb, _ = offline_astrodb(database="apmifwsi001_dr2")
    phenotypes = {"ptype": [0, 1, 3], "phenotype": ["Other", "CD8", "Tumor"]}
    astrodb.cellmeta.phenotype = pd.DataFrame(phenotypes)
    targets = [("CD8", "540", "Lineage"), ("PD1", "650", "Expression")]
    astrodb.cellmeta.mergeconfig = pd.DataFrame(
        [(t, o, "Membrane", kind) for t, o, kind in targets],
        columns=["target", "opal", "compartment", "targettype"],
    )
    exprs = {"expr": ["Opal540", "Opal650"], "bit": [3, 6], "val": [8, 64]}
    astrodb.cellmeta.exprphenotype = pd.DataFrame(exprs)
    astrodb.metadata.samples = pd.DataFrame({"sampleid": SAMPLES})
    #
    statements = []
    pool = astrodb._casjobs_urllib3_pool  # pylint: disable=protected-access
    pool.execute_query.side_effect = lambda sql, context, **_: (
        statements.append(("query", context, sql)) or pd.DataFrame()
    )
    casjobs = mocker.patch.object(dbconnect, "CasJobs")
    casjobs.submitJob.side_effect = lambda sql, context: (
        statements.append(("job", context, sql)) or 7
    )
    casjobs.waitForJob.return_value = {"JobID": 7, "Status": 5, "Message": "Query Complete"}
    return astrodb, statements, casjobs


class TestHotspotTablesQuery:
    """The batches reproduce plain aggregates of the public database."""

    def test_fields_match_cell_and_field_aggregates(self, astrodb_apmifwsi001_dr2, fields):
        """Ranked fields carry their CD8 counts, flux, and areas, ranked and filled on one grid."""
        cells = astrodb_apmifwsi001_dr2.query(
            "select hpfid, sum(case when ptype = 1 then 1 else 0 end) cellcount_x, "
            "sum(coalesce(cmembrane540, 0)) cellflux_x from dbo.CellTag "
            "where sampleid in (27, 71) group by hpfid"
        )
        areas = astrodb_apmifwsi001_dr2.query(
            "select hpfid, primarea primarea_x, annofrac from dbo.FieldGeometry "
            "where sampleid in (27, 71)"
        )
        ranked = fields[fields.hpfid != 0].merge(cells, on="hpfid").merge(areas, on="hpfid")
        assert len(ranked) == (fields.hpfid != 0).sum()
        np.testing.assert_array_equal(ranked.cellcount, ranked.cellcount_x)
        np.testing.assert_allclose(ranked.cellflux, ranked.cellflux_x, rtol=1e-9)
        np.testing.assert_allclose(ranked.annoarea, ranked.primarea_x * ranked.annofrac)
        np.testing.assert_allclose(ranked.cell_d, ranked.cellcount_x / ranked.primarea_x)
        assert (ranked.annofrac >= 0.25).all()
        #
        keys = ["sampleid", "cell_d", "cellflux", "hpfid"]
        ranked = ranked.sort_values(keys, ascending=[True, False, False, True])
        np.testing.assert_array_equal(ranked.r, ranked.groupby("sampleid").cumcount() + 1)
        n = ranked.groupby("sampleid").r.transform("size")
        np.testing.assert_allclose(ranked.p, np.ceil(100 * (ranked.r - 1) / n) / 100)
        #
        fill = fields[fields.hpfid == 0]
        assert not fill.drop(columns=["sampleid", "p"]).to_numpy().any()
        fill_keys = pd.MultiIndex.from_frame(fill[["sampleid", "p"]])
        ranked_keys = pd.MultiIndex.from_frame(ranked[["sampleid", "p"]])
        assert fill_keys.is_unique
        assert set(fill_keys) == set(product(SAMPLES, fields.p)) - set(ranked_keys)
        assert list(fields.sort_values(["sampleid", "p", "r"]).index) == list(fields.index)

    def test_density_matches_cell_counts(self, astrodb_apmifwsi001_dr2, fields, density):
        """Each density is the cells of a kind over the annotated area of the fields up to mrank."""
        counts = astrodb_apmifwsi001_dr2.query(
            "select hpfid, ptype, count(*) n_all, sum(case when (exprphenotype & 64) = 64 "
            "then 1 else 0 end) n_pos from dbo.CellTag where sampleid in (27, 71) "
            "group by hpfid, ptype"
        )
        tertiles = astrodb_apmifwsi001_dr2.query(
            "select hpfid, ptype, ceiling(rn / ((n + 1) / 3e0)) k, count(*) c from ("
            " select hpfid, ptype, row_number() over (order by cmembrane650, cellid) rn,"
            " cast(count(*) over () as float) n from dbo.CellTag"
            " where sampleid in (27, 71) and (exprphenotype & 64) = 64"
            " and cmembrane650 is not null) t"
            " group by hpfid, ptype, ceiling(rn / ((n + 1) / 3e0))"
        )
        counts = counts.assign(**{"PD1-": counts.n_all - counts.n_pos})
        counts = counts.rename(columns={"n_all": "all", "n_pos": "PD1+"})
        cells = [counts.melt(["hpfid", "ptype"], ["all", "PD1+", "PD1-"], "kind", "n")]
        tertiles["kind"] = "PD1+;PD1:" + tertiles.k.astype(int).astype(str) + "of3"
        cells = pd.concat([*cells, tertiles.rename(columns={"c": "n"}).drop(columns="k")])
        types = pd.MultiIndex.from_product([[1, 3], sorted(set(cells.kind))])
        #
        rows = []
        for sampleid, mrank in product(SAMPLES, sorted(set(fields.p) - {0})):
            up_to = fields[(fields.sampleid == sampleid) & (fields.p <= mrank)]
            n = cells[cells.hpfid.isin(up_to.hpfid)].groupby(["ptype", "kind"]).n.sum()
            n = n.reindex(types, fill_value=0) / (up_to.annoarea.sum() / 4e6)
            rows.extend((sampleid, mrank, p, k, dens) for (p, k), dens in n.items())
        expected = pd.DataFrame(rows, columns=["sampleid", "mrank", "ptype", "kind", "dens_x"])
        expected["mytype"] = expected.ptype.map({1: "CD8", 3: "Tumor"}) + ";" + expected.kind
        #
        merged = density.merge(expected, on=["sampleid", "mrank", "mytype"])
        assert len(merged) == len(density) == len(expected)
        np.testing.assert_allclose(merged.dens, merged.dens_x, rtol=1e-9)
        assert set(density.expression[density.mytype.str.endswith(";all")]) == {"all"}
        assert set(density.expression) == {"all", "pd1"}
        assert (density.run == 1).all()
        assert density.id.is_monotonic_increasing

    def test_density_table_feeds_auc(self, density):
        """The density table runs through the AUC estimate as its tertile and negative rows."""
        groups = pd.DataFrame({"sampleid": SAMPLES, "groups": [0, 1]})
        auc = estimate_density_table_auc(
            density, groups, expression_marker="pd1", group_filters=["quantile"]
        )
        kinds = ["PD1-", "PD1+;PD1:1of3", "PD1+;PD1:2of3", "PD1+;PD1:3of3"]
        assert set(auc.index) == {f"{p};{k}" for p, k in product(["CD8", "Tumor"], kinds)}
        assert list(auc.columns) == sorted(density.mrank.unique())


class TestHotspotTablesLongJob:
    """A long job writes into one MyDB table that is created, read back, and dropped."""

    @pytest.mark.parametrize(
        ("build", "order"),
        [(get_hotspot_fields, "sampleid, p, r"), (get_hotspot_density_table, "id")],
        ids=["fields", "density"],
    )
    def test_job_fills_one_mydb_table_when_long(self, panel_astrodb, build, order):
        """Create, job, read, and drop name one table; the job differs only in its last line."""
        astrodb, statements = panel_astrodb[:2]
        build(astrodb=astrodb, sampleid=SAMPLES, long=True)
        build(astrodb=astrodb, sampleid=SAMPLES, long=False)
        #
        long = [
            ("query", "MyDB"),
            ("job", "apmifwsi001_DR2"),
            ("query", "MyDB"),
            ("query", "MyDB"),
        ]
        assert [s[:2] for s in statements] == [*long, ("query", "apmifwsi001_DR2")]
        create, job, read, drop, query = (s[2] for s in statements)
        name = create.split()[2]
        assert re.fullmatch(f"{HOTSPOTREF.MYDB_TABLE_PREFIX}[0-9a-f]{{12}}", name)
        job, query = job.splitlines(), query.splitlines()
        assert job[:-1] == query[:-1]
        assert job[-1].startswith(f"insert into MyDB.{name} select ")
        assert query[-1].endswith(f" order by {order};")
        assert read.endswith(f" from {name} order by {order}")
        assert drop == f"drop table {name}"

    def test_job_error_survives_failed_drop_when_job_fails(self, panel_astrodb, caplog):
        """A failed job raises after the drop is sent, and a failed drop warns with the name."""
        astrodb, statements, casjobs = panel_astrodb
        casjobs.waitForJob.return_value = {"JobID": 7, "Status": 4, "Message": "Overflow."}

        def execute(sql, context, **_):
            statements.append(("query", context, sql))
            if sql.startswith("drop"):
                raise CasJobsConnectionError(500, "Server Error")
            return pd.DataFrame()

        pool = astrodb._casjobs_urllib3_pool  # pylint: disable=protected-access
        pool.execute_query.side_effect = execute
        with (
            caplog.at_level("WARNING", logger="astropathdb"),
            pytest.raises(CasJobsJobError, match="job 7 failed"),
        ):
            get_hotspot_fields(astrodb=astrodb, long=True)
        name = statements[0][2].split()[2]
        assert statements[-1] == ("query", "MyDB", f"drop table {name}")
        assert f"table {name} was not dropped" in caplog.text


class TestHotspotTablesInputs:
    """Inputs resolve against the database's panel before any statement is sent."""

    @pytest.mark.parametrize(
        ("phenotypes", "ptypes"),
        [(None, "0, 1, 3, 4"), (["all", "cd8"], "1, 4")],
        ids=["default", "named"],
    )
    def test_default_and_all_keep_pooled_ptype(self, panel_astrodb, phenotypes, ptypes):
        """The default keeps every ptype and the pooled max(ptype) + 1, which 'all' names."""
        astrodb, statements = panel_astrodb[:2]
        get_hotspot_density_table(astrodb=astrodb, phenotypes=phenotypes, long=False)
        assert f"where a.ptype = b.ptype and a.ptype in ({ptypes});" in statements[0][2]

    @pytest.mark.parametrize(
        ("inputs", "fragment"),
        [
            ({"expression_markers": ["LAG3"]}, r"expression_markers \['lag3'\] not found"),
            ({"phenotypes": ["CD8", "CD3"]}, r"phenotypes \['cd3'\] not found"),
            ({"sampleid": [27, 99]}, r"sampleid \[99\] not found"),
            ({"expression_markers": []}, "expression_markers selects nothing"),
            ({"phenotypes": []}, "phenotypes selects nothing"),
            ({"sampleid": []}, "sampleid selects nothing"),
        ],
        ids=["marker", "phenotype", "sample", "no-marker", "no-phenotype", "no-sample"],
    )
    def test_unknown_input_raises_before_any_statement(self, panel_astrodb, inputs, fragment):
        """An unknown or empty marker, phenotype, or sample selection raises; nothing is sent."""
        astrodb, statements, _ = panel_astrodb
        with pytest.raises(DatabaseEntryNotFoundError, match=fragment):
            get_hotspot_density_table(astrodb=astrodb, **inputs)
        assert not statements
