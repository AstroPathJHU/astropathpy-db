"""tests for the database schema documentation builder."""

import pytest
import yaml

from astropathdb import AstroDB
from astropathdb.shared._constants import APDBWSICONST
from astropathdb.shared._docs._build_database_schema import DocsSchema


class TestSchemaPages:
    """build_schema writes a page of each defined table and a tab of each database."""

    def test_global_page_tabs_each_database_when_built(self, schema_path):
        """Each database, spelled and ordered as in the snapshot, has a tab and a table list."""
        DocsSchema(schema_path, dont_run=True).build_schema()
        generated = schema_path.parent / "_generated"
        documents = ["cell", "celltag", "clinical", "gridarea", "samples"]
        toctree = [f"   rst/{document}_schema" for document in documents]
        tabs = [
            "tab db001_DR2: db001_DR2_schema.csv",
            "",
            "tab db002_DR3: db002_DR3_schema.csv",
        ]
        expected = ["Schema", "", *tabs, "", ".. toctree::", "   :hidden:", "", *toctree]
        table_list = [
            "Table Name, Description ",
            r":ref:`Cell<cell_schema>`,\ |cell_short_description| ",
            r":ref:`Clinical<clinical_schema>`,\ |clinical_short_description| ",
            r":ref:`Gridarea<gridarea_schema>`,\ |gridarea_short_description| ",
            r":ref:`Samples<samples_schema>`,\ |samples_short_description| ",
        ]

        global_page = (generated / "database_schema.rst").read_text(encoding="utf-8")
        assert global_page.splitlines() == expected
        table_csv = (generated / "db001_DR2_schema.csv").read_text(encoding="utf-8")
        assert table_csv.splitlines() == table_list

    @pytest.mark.parametrize(
        ("table", "expected"),
        [
            pytest.param(
                "samples",
                [
                    "Samples (samples) long",
                    "",
                    "tab db001_DR2: csv/db001_DR2/samples_schema.csv",
                    "",
                    "tab db002_DR3: csv/db002_DR3/samples_schema.csv",
                ],
                id="long-in-both-databases",
            ),
            pytest.param(
                "cell",
                ["Cell (cell) short", "", "tab db001_DR2: csv/db001_DR2/cell_schema.csv"],
                id="short-in-one-database",
            ),
        ],
    )
    def test_table_page_tabs_databases_holding_it(self, schema_path, table, expected):
        """A table's page heads with its long description if any, then tabs its databases."""
        DocsSchema(schema_path, dont_run=True).build_schema()
        page = schema_path.parent / "_generated" / "rst" / f"{table}_schema.rst"

        assert page.read_text(encoding="utf-8").splitlines() == expected

    @pytest.mark.parametrize(
        ("table", "rows"),
        [
            pytest.param(
                "samples",
                [
                    'sampleid, int, 4, "The sample."',
                    'astroid, varchar, 1024, "The AstroID."',
                    'slideid, varchar, 1024, "The slide."',
                    'treatment, varchar, 1024, "NA"',
                ],
                id="described-and-without-term",
            ),
            pytest.param(
                "clinical",
                [
                    'astroid, varchar, 1024, "The AstroID."',
                    'sampleid, int, 4, "The sample."',
                    'slideid, varchar, 1024, "NA"',
                ],
                id="clinical-describes-only-identifiers",
            ),
            pytest.param("gridarea", ['area, float, 8, "Region area."'], id="by-table"),
            pytest.param(
                "cell",
                [
                    'mean480, float, 8, "Mean 480."',
                    'meanall, float, 8, "Mean of all."',
                    'area, float, 8, "NA"',
                ],
                id="by-table-not-covering-the-table",
            ),
        ],
    )
    def test_csv_describes_column_when_term_covers_table(self, schema_path, table, rows):
        """A column's row holds its type, length and description in the table, or ``NA``."""
        DocsSchema(schema_path, dont_run=True).build_schema()
        csv = schema_path.parent / "_generated" / "csv" / "db001_DR2" / f"{table}_schema.csv"

        lines = csv.read_text(encoding="utf-8").splitlines()
        assert lines == ["name, type, length, description", *rows]

    def test_description_defs_hold_tables_in_snapshot(self, schema_path):
        """Each description file replaces the descriptions of the snapshot's defined tables."""
        DocsSchema(schema_path, dont_run=True).build_schema()
        defs = schema_path.parent / "_generated" / "defs"
        short = [
            ".. |cell_short_description| replace:: Cells. ",
            ".. |clinical_short_description| replace:: Clinical. ",
            ".. |gridarea_short_description| replace:: Grid. ",
            ".. |samples_short_description| replace:: Samples. ",
            ".. |celltag_short_description| replace:: Cell tags. ",
        ]
        long = [".. |samples_long_description| replace:: One per slide. "]

        short_text = (defs / "short_description.txt").read_text(encoding="utf-8")
        assert short_text.splitlines() == short
        long_text = (defs / "long_description.txt").read_text(encoding="utf-8")
        assert long_text.splitlines() == long

    def test_table_has_no_page_when_undefined(self, schema_path):
        """A table without a definition is kept with its database and gets no page."""
        docs = DocsSchema(schema_path, dont_run=True)
        docs.build_schema()

        assert docs.tables_w_no_defs == [["db002_DR3", "scratch"]]
        assert not (schema_path.parent / "_generated" / "rst" / "scratch_schema.rst").exists()


class TestSnapshotRefresh:
    """An astrodb rewrites the snapshot before the pages are built."""

    def test_snapshot_holds_registered_databases_when_astrodb_given(
        self, schema_path, schema_client
    ):
        """Each registered database, in order, holds the tables of its schema query."""
        columns = [("clinical", "astroid", "varchar"), ("samples", "sampleid", "int")]
        client = schema_client(*columns)
        astrodb = AstroDB(database="apmifwsi001_dr2", db_connection=client)
        docs = DocsSchema(schema_path, astrodb=astrodb, dont_run=True)
        tables = {"clinical": {"astroid": "varchar"}, "samples": {"sampleid": "int"}}

        docs.build_schema()

        header = "# Written by DocsSchema(astrodb=AstroDB()), which refreshes it.\n"
        text = (schema_path / "defs" / "yml" / "database_columns.yml").read_text("utf-8")
        assert text.startswith(header)
        snapshot = yaml.safe_load(text)
        assert list(snapshot.items()) == [(db, tables) for db in APDBWSICONST.WSI_DATABASES]
        assert docs.databases == snapshot


class TestMeasurementDefinitions:
    """build_schema writes a section of each measurement category."""

    def test_page_lists_described_columns_by_category(self, schema_path):
        """Each category lists its pattern's parts, then its described columns, with tables."""
        DocsSchema(schema_path, dont_run=True).build_schema()
        page = schema_path.parent / "_generated" / "measurement_definitions.rst"
        term_head = ["   :header-rows: 1", "   :widths: 15, 60, 25", "", "   * - Term"]
        term_head += ["     - Description", "     - Tables"]
        identity = [
            "   * - ``astroid``",
            "     - The AstroID.",
            "     - :ref:`Clinical<clinical_schema>`, :ref:`Samples<samples_schema>`, ``scratch``",
            "   * - ``slideid``",
            "     - The slide.",
            "     - :ref:`Samples<samples_schema>`",
            "   * - ``area``",
            "     - - ``celltag``: Cell area.",
            "       - ``gridarea``: Region area.",
            "     - :ref:`Celltag<celltag_schema>`, :ref:`Gridarea<gridarea_schema>`",
        ]
        pattern = [
            ".. list-table:: Columns named ``<statistic><channel>``",
            "   :header-rows: 1",
            "   :widths: 15, 15, 45, 25",
            "",
            *["   * - Part", "     - Value", "     - Description", "     - Tables"],
            *["   * - statistic", "     - ``mean``", "     - Mean."],
            "     - :ref:`Cell<cell_schema>`",
            *["   * - statistic", "     - ``c``", "     - Calibrated."],
            "     - :ref:`Celltag<celltag_schema>`",
            *["   * - channel", "     - ``480``", "     - Opal 480."],
            "     - :ref:`Cell<cell_schema>`, :ref:`Celltag<celltag_schema>`",
        ]
        intensity = [
            "   * - ``meanall``",
            "     - Mean of all.",
            "     - :ref:`Cell<cell_schema>`",
        ]
        expected = [
            ".. include:: ../../defs/external_refs.txt",
            "",
            "Measurements",
            "",
            *["Identity", "========", "", "Who and where.", ""],
            *[".. list-table::", *term_head, *identity, ""],
            *["Intensity", "=========", "", "Channel intensities.", ""],
            *[*pattern, "", ".. list-table::", *term_head, *intensity],
        ]

        assert page.read_text(encoding="utf-8").splitlines() == expected

    @pytest.mark.parametrize("schema_path", [{"folder": "schema"}], indirect=True)
    def test_page_omits_refs_when_not_in_docs(self, schema_path):
        """Without a docs folder above the schema folder, the page starts at its template."""
        DocsSchema(schema_path, dont_run=True).build_schema()
        page = schema_path.parent / "_generated" / "measurement_definitions.rst"

        assert page.read_text(encoding="utf-8").startswith("Measurements\n")

    @pytest.mark.parametrize(
        "schema_path",
        [{"terms": {"astroid": {"category": "outcomes", "description": "The AstroID."}}}],
        indirect=True,
    )
    def test_unknown_category_logged_and_left_out(self, schema_path, caplog):
        """A term whose category is not defined is logged and left out of the page."""
        with caplog.at_level("WARNING", logger="astropathdb"):
            DocsSchema(schema_path, dont_run=True).build_schema()
        page = schema_path.parent / "_generated" / "measurement_definitions.rst"

        assert "category outcomes of term astroid is not a measurement category" in caplog.text
        assert "``astroid``" not in page.read_text(encoding="utf-8")
