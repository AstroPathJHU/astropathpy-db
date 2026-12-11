# pylint: skip-file

"""tests for the database schema documentation builder."""

import re
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from astropathdb.shared._constants import APDBWSICONST
from astropathdb.shared._docs._build_database_schema import BuildDocsSchema

DOCS_DEFS = Path(__file__).parents[2] / "docs" / "database_schema" / "defs"
SNAPSHOT = Path("defs") / "yml" / "database_columns.yml"
PACKAGE = Path(__file__).parents[2] / "src" / "astropathdb"
DATABASES = ("apmifwsi001_DR2", "apmifwsi002_DR3")  # the documented databases
ASTROID_START = "The AstroID of the sample: a de-identified identifier"


class FakeSession:
    """A database session with the tables of the information schema."""

    def __init__(self, database):
        self.database = database
        self.table_names = ["clinical", "zoomc"]
        self._dbcolumns = pd.DataFrame(
            [("clinical", "astroid", "varchar"), ("zoomc", "sampleid", "int")],
            columns=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE"],
        )


class FakeAstroDB:
    """An AstroDB that holds a fake session for each database it loads."""

    def __init__(self):
        self.wsi_dbs_metadata = {database: {} for database in DATABASES}

    def load_db_session(self, db):
        """Store the session of ``db`` as an attribute, as AstroDB does."""
        setattr(self, db, FakeSession(db))


@pytest.fixture
def builder(tmp_path):
    """A builder for a snapshot of the databases that writes into a copy of the definitions."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    tables = "  clinical:\n    astroid: varchar\n  zoomc:\n    sampleid: int\n"
    snapshot = "".join(f"{database}:\n{tables}" for database in DATABASES)
    (tmp_path / SNAPSHOT).write_text(snapshot, encoding="utf-8")
    schema_builder = BuildDocsSchema(tmp_path, dont_run=True)
    schema_builder._get_schema_definition_files()
    return schema_builder


def table_csv(builder, database, table, columns):
    """Write the csv of a table with ``columns``, (name, type) pairs, and read it back."""
    builder.create_table_schema_file(table, {"columns": dict(columns)}, database)
    return (builder.output_path / "csv" / database / f"{table} schema.csv").read_text(
        encoding="utf-8"
    )


def measurement_definitions(schema_path):
    """Build the pages of ``schema_path`` and read the measurement definitions page."""
    BuildDocsSchema(schema_path)
    page = schema_path / "_generated" / "measurement_definitions.rst"
    return page.read_text(encoding="utf-8")


def table_rows(page):
    """The rows of the list-tables of ``page``, each the list of its cells."""
    rows = []
    for line in page.splitlines():
        if line.startswith("   * -"):
            rows.append([line.removeprefix("   * -").strip()])
        elif line.startswith("     -"):
            rows[-1].append(line.removeprefix("     -").strip())
        elif line.startswith("       "):
            rows[-1][-1] += "\n" + line.strip()
    return rows


def test_databases_are_the_public_databases(builder):
    """The documented databases are the ones of the snapshot, in its order."""
    assert tuple(builder.databases) == DATABASES


def test_database_names_keep_their_spelling(builder):
    """Folders, files, tabs and links use the registered name of each database."""
    builder._create_new_global_schema_files()
    global_rst = (builder.output_path / "database_schema.rst").read_text(encoding="utf-8")
    for database in DATABASES:
        assert (builder.output_path / "csv" / database).is_dir()
        assert (builder.output_path / f"{database}_schema.csv").is_file()
        assert f".. tab-item:: {database}\n" in global_rst
        assert f":file: ./{database}_schema.csv\n" in global_rst
        #
        builder.handle_schema_desc_file("samples", {"short_description": "text"}, database)
    table_rst = (builder.output_path / "rst" / "samples schema.rst").read_text(
        encoding="utf-8"
    )
    for database in DATABASES:
        assert f".. tab-item:: {database}\n" in table_rst
        assert f":file: ./../csv/{database}/samples schema.csv\n" in table_rst
    assert "APMIFWSI" not in global_rst + table_rst


def test_new_columns_are_described(builder):
    """The terms of the public databases describe their columns."""
    (builder.output_path / "csv" / DATABASES[0]).mkdir(parents=True)
    for table in ("samples", "clinical"):
        lines = table_csv(
            builder, DATABASES[0], table, [("astroid", "varchar"), ("treatment", "nvarchar")]
        ).splitlines()
        assert lines[1].startswith(f'astroid, varchar, 1024, "{ASTROID_START}')
        assert lines[2] == 'treatment, nvarchar, 1024, "NA"'


def test_terms_depend_on_the_table(builder):
    """A term described for some tables leaves the other tables undescribed."""
    (builder.output_path / "csv" / DATABASES[0]).mkdir(parents=True)
    columns = [("area", "float"), ("ncells", "int")]
    gridarea, samplestats, undescribed = (
        table_csv(builder, DATABASES[0], table, columns).splitlines()[1:]
        for table in ("gridarea", "samplestats", "undescribedtable")
    )
    assert gridarea[0] == 'area, float, 8, "The area of the grid region."'
    assert samplestats[1].startswith('ncells, int, 4, "The number of good cells')
    assert undescribed[0] == 'area, float, 8, "NA"'


def test_clinical_tables_describe_only_astroid_and_sampleid(builder):
    """The other columns of the clinical tables show ``NA``, though their name is a term."""
    (builder.output_path / "csv" / DATABASES[0]).mkdir(parents=True)
    columns = [
        ("astroid", "varchar"),
        ("sampleid", "int"),
        ("slideid", "varchar"),
        ("treatment", "nvarchar"),
    ]
    for table in ("clinical", "extendedclinical"):
        astroid, sampleid, slideid, treatment = table_csv(
            builder, DATABASES[0], table, columns
        ).splitlines()[1:]
        assert astroid.startswith(f'astroid, varchar, 1024, "{ASTROID_START}')
        assert sampleid.startswith('sampleid, int, 4, "The id used in the database')
        assert slideid == 'slideid, varchar, 1024, "NA"'
        assert treatment == 'treatment, nvarchar, 1024, "NA"'
    samples_slideid = table_csv(builder, DATABASES[0], "samples", columns).splitlines()[3]
    assert samples_slideid.startswith('slideid, varchar, 1024, "The slideid is')


def test_snapshot_lists_public_databases_when_one_is_registered():
    """The tracked snapshot holds each registered public database, in the registered order."""
    snapshot = yaml.safe_load((DOCS_DEFS.parent / SNAPSHOT).read_text(encoding="utf-8"))
    assert list(snapshot) == list(APDBWSICONST.WSI_DATABASES)


def test_build_documents_the_public_databases_with_their_zoomc_table(tmp_path):
    """An astrodb replaces the snapshot with its databases, which the pages follow.

    The pages are the only files written outside the definitions, into ``_generated``.
    """
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    definitions = sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*"))
    BuildDocsSchema(tmp_path, astrodb=FakeAstroDB())
    generated = tmp_path / "_generated"
    built = (path.relative_to(tmp_path) for path in tmp_path.rglob("*"))
    assert sorted(path for path in built if path.parts[0] != "_generated") == definitions
    snapshot = yaml.safe_load((tmp_path / SNAPSHOT).read_text(encoding="utf-8"))
    tables = {"clinical": {"astroid": "varchar"}, "zoomc": {"sampleid": "int"}}
    assert snapshot == dict.fromkeys(DATABASES, tables)
    global_rst = (generated / "database_schema.rst").read_text(encoding="utf-8")
    tab_positions = [global_rst.index(f".. tab-item:: {database}\n") for database in DATABASES]
    assert tab_positions == sorted(tab_positions)
    zoomc_rst = (generated / "rst" / "zoomc schema.rst").read_text(encoding="utf-8")
    for database in DATABASES:
        zoomc_csv = generated / "csv" / database / "zoomc schema.csv"
        first_column = zoomc_csv.read_text(encoding="utf-8").splitlines()[1]
        assert first_column.startswith("sampleid, int, 4,")
        assert f":file: ./../csv/{database}/zoomc schema.csv\n" in zoomc_rst
        assert f"   :file: ./{database}_schema.csv\n" in global_rst


def test_docstrings_link_existing_schema_pages(tmp_path):
    """Every schema page that a docstring of the package links to is built from the snapshot."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    BuildDocsSchema(tmp_path)
    schema_pages = (tmp_path / "_generated" / "rst").glob("*.rst")
    pages = {page.name.removesuffix(" schema.rst") for page in schema_pages}
    links = {
        (module.relative_to(PACKAGE).as_posix(), table)
        for module in PACKAGE.rglob("*.py")
        for table in re.findall(
            r":ref:`(?:[^`<]*<)?(\w+)_schema>?`", module.read_text(encoding="utf-8")
        )
    }
    assert {table for _, table in links} >= {"clinical", "samples", "celltag"}
    assert {link for link in links if link[1] not in pages} == set()


def test_measurement_definitions_list_categorized_columns_by_category(tmp_path):
    """Each category is a section, in file order; only categorized terms are listed."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    page = measurement_definitions(tmp_path)
    categories = yaml.safe_load((DOCS_DEFS / "yml" / "measurement_categories.yml").read_text())
    titles = [category["title"] for category in categories.values()]
    positions = [page.index(f"\n{title}\n{'=' * len(title)}\n") for title in titles]
    assert positions == sorted(positions)
    assert page.startswith(".. include:: ../../defs/external_refs.txt\n")
    assert "\n.. _measurement_definitions_doc:\n" in page
    rows = {row[0]: row[1:] for row in table_rows(page)}
    assert rows["``tdist``"][0].startswith("The distance to the nearest tumor boundary")
    assert "``sampleid``" not in rows


def test_measurement_definitions_describe_a_pattern_by_part(tmp_path):
    """A pattern category lists each part of its pattern instead of each column it names."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    page = measurement_definitions(tmp_path)
    assert ".. list-table:: Columns named ``<statistic><compartment><channel>``\n" in page
    parts = {tuple(row[:2]): row[2:] for row in table_rows(page)}
    cell_tables = ":ref:`Cell<cell_schema>`, :ref:`Cellall<cellall_schema>`"
    assert parts["statistic", "``mean``"] == [
        "The mean intensity of the compartment.",
        cell_tables,
    ]
    assert parts["statistic", "``c``"] == [
        "The calibrated intensity of the compartment.",
        ":ref:`Celltag<celltag_schema>`",
    ]
    assert parts["channel", "``480``"] == ["The Opal 480 fluorophore.", cell_tables]
    rows = {row[0]: row[1:] for row in table_rows(page)}
    assert "``meanmembrane520``" not in rows
    assert "``cmembrane520``" not in rows
    assert rows["``ccytomembrane620``"][1] == ":ref:`Celltag<celltag_schema>`"


def test_measurement_definitions_list_the_tables_that_describe_a_column(tmp_path):
    """Only the tables that describe a column are listed with it, linked when they have a page.

    A description that depends on the table keeps the tables it describes, a clinical table
    describes only astroid and sampleid, and a categorized term that names no column of the
    snapshot is left out.
    """
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    tables = {
        "clinical": {"astroid": "varchar", "ncells": "int"},
        "gridarea": {"area": "float"},
        "hotspotcd8": {"area": "float"},
        "hpf": {"ncells": "int"},
        "samples": {"sampleid": "int"},
        "samplestats": {"ncells": "int"},
        "undescribedtable": {"astroid": "varchar"},
    }
    snapshot = yaml.safe_dump(dict.fromkeys(DATABASES, tables))
    (tmp_path / SNAPSHOT).write_text(snapshot, encoding="utf-8")
    rows = {row[0]: row[1:] for row in table_rows(measurement_definitions(tmp_path))}
    assert rows["``astroid``"][1] == ":ref:`Clinical<clinical_schema>`, ``undescribedtable``"
    ncells_description, ncells_tables = rows["``ncells``"]
    samplestats_ncells = (
        "- ``samplestats``: The number of good cells: the cells with ``isprimary`` of 1 and"
        " ``isgood`` of 0."
    )
    assert ncells_description.splitlines() == [
        "- ``hpf``: Number of cells in an hpf.",
        samplestats_ncells,
    ]
    assert ncells_tables == ":ref:`Hpf<hpf_schema>`, :ref:`Samplestats<samplestats_schema>`"
    assert rows["``area``"] == [
        "The area of the grid region.",
        ":ref:`Gridarea<gridarea_schema>`",
    ]
    assert "``tdist``" not in rows


def test_measurement_definitions_log_an_unknown_category(tmp_path, caplog):
    """A term whose category is not defined is logged and left out of the page."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    terms_path = tmp_path / "defs" / "yml" / "terms.yml"
    terms = yaml.safe_load(terms_path.read_text(encoding="utf-8"))
    terms["astroid"]["category"] = "outcomes"
    terms_path.write_text(yaml.safe_dump(terms), encoding="utf-8")
    with caplog.at_level("WARNING", logger="astropathdb"):
        page = measurement_definitions(tmp_path)
    assert "category outcomes of term astroid is not a measurement category" in caplog.text
    assert "``astroid``" not in page
