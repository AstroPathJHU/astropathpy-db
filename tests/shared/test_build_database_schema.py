# pylint: skip-file

"""tests for the database schema documentation builder."""

import re
import shutil
from pathlib import Path

import pandas as pd
import pytest

from astropathdb.shared._docs._build_database_schema import BuildDocsSchema

DOCS_DEFS = Path(__file__).parents[2] / "docs" / "database_schema" / "defs"
SCHEMA_PAGES = Path(__file__).parents[2] / "docs" / "database_schema" / "rst"
PACKAGE = Path(__file__).parents[2] / "src" / "astropathdb"
PUBLIC_DATABASES = ("apmifwsi001_DR2", "apmifwsi002_DR3")
PRIVATE_DATABASES = ("wsi01", "wsi02")
DATABASES = PUBLIC_DATABASES  # the documented databases
ASTROID_START = "The AstroID of the sample: a de-identified identifier"
SYNONYM_TABLE = "zoomc"


class FakeSession:
    """A database session whose synonym table only joins the tables once it is loaded."""

    def __init__(self, database):
        self.database = database
        self.table_names = ["clinical"]
        self._dbcolumns = pd.DataFrame(
            [("clinical", "astroid", "varchar")],
            columns=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE"],
        )

    def load_synonym_tables(self):
        """Add the synonym table, as :meth:`.LoadDBSession.load_synonym_tables` does."""
        if SYNONYM_TABLE in self.table_names:
            return
        self.table_names = [*self.table_names, SYNONYM_TABLE]
        synonym_columns = pd.DataFrame(
            [(SYNONYM_TABLE, "sampleid", "int")], columns=self._dbcolumns.columns
        )
        self._dbcolumns = pd.concat([self._dbcolumns, synonym_columns], ignore_index=True)


class FakeAstroDB:
    """An AstroDB that holds a fake session for each database it loads."""

    def __init__(self):
        self.public_dbs_metadata = {database: {} for database in PUBLIC_DATABASES}
        self.wsi_dbs_metadata = {database: {} for database in PRIVATE_DATABASES}

    def load_db_session(self, db):
        """Store the session of ``db`` as an attribute, as AstroDB does."""
        setattr(self, db, FakeSession(db))


@pytest.fixture
def builder(tmp_path):
    """A builder for the databases that writes into a copy of the definitions."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    schema_builder = BuildDocsSchema(tmp_path, astrodb=FakeAstroDB(), dont_run=True)
    schema_builder._get_schema_definition_files()
    return schema_builder


def table_csv(builder, database, table, columns):
    """Write the csv of a table with ``columns``, (name, type) pairs, and read it back."""
    frame = pd.DataFrame(columns, columns=["COLUMN_NAME", "DATA_TYPE"])
    builder.create_table_schema_file(table, {"columns": frame}, database)
    return (builder.schema_path / "csv" / database / f"{table} schema.csv").read_text(
        encoding="utf-8"
    )


def test_databases_are_the_public_databases(builder):
    """The documented databases are the public ones of the astrodb, in its order."""
    assert tuple(builder.databases) == DATABASES


def test_database_names_keep_their_spelling(builder):
    """Folders, files, tabs and links use the registered name of each database."""
    builder._create_new_global_schema_files()
    global_rst = (builder.schema_path / "database_schema.rst").read_text(encoding="utf-8")
    for database in DATABASES:
        assert (builder.schema_path / "csv" / database).is_dir()
        assert (builder.schema_path / f"{database}_schema.csv").is_file()
        assert f".. tab-item:: {database}\n" in global_rst
        assert f":file: ./{database}_schema.csv\n" in global_rst
        #
        builder.handle_schema_desc_file("samples", {"short_description": "text"}, database)
    table_rst = (builder.schema_path / "rst" / "samples schema.rst").read_text(
        encoding="utf-8"
    )
    for database in DATABASES:
        assert f".. tab-item:: {database}\n" in table_rst
        assert f":file: ./../csv/{database}/samples schema.csv\n" in table_rst
    assert "APMIFWSI" not in global_rst + table_rst


def test_new_columns_are_described(builder):
    """The terms of the public databases describe their columns."""
    (builder.schema_path / "csv" / DATABASES[0]).mkdir(parents=True)
    for table in ("samples", "clinical"):
        lines = table_csv(
            builder, DATABASES[0], table, [("astroid", "varchar"), ("treatment", "nvarchar")]
        ).splitlines()
        assert lines[1].startswith(f'astroid, varchar, 1024, "{ASTROID_START}')
        assert lines[2] == 'treatment, nvarchar, 1024, "NA"'


def test_terms_depend_on_the_table(builder):
    """A term described for some tables leaves the other tables undescribed."""
    (builder.schema_path / "csv" / DATABASES[0]).mkdir(parents=True)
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
    (builder.schema_path / "csv" / DATABASES[0]).mkdir(parents=True)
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


def test_build_documents_the_public_databases_with_their_synonym_tables(tmp_path):
    """Each public database has the tables of its synonyms, no private one is written."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    BuildDocsSchema(tmp_path, astrodb=FakeAstroDB())
    global_rst = (tmp_path / "database_schema.rst").read_text(encoding="utf-8")
    tab_positions = [global_rst.index(f".. tab-item:: {database}\n") for database in DATABASES]
    assert tab_positions == sorted(tab_positions)
    zoomc_rst = (tmp_path / "rst" / "zoomc schema.rst").read_text(encoding="utf-8")
    for database in DATABASES:
        zoomc_csv = tmp_path / "csv" / database / "zoomc schema.csv"
        first_column = zoomc_csv.read_text(encoding="utf-8").splitlines()[1]
        assert first_column.startswith("sampleid, int, 4,")
        assert f":file: ./../csv/{database}/zoomc schema.csv\n" in zoomc_rst
        assert f"   :file: ./{database}_schema.csv\n" in global_rst
    for database in PRIVATE_DATABASES:
        assert f".. tab-item:: {database}\n" not in global_rst + zoomc_rst
        assert not (tmp_path / "csv" / database).exists()
        assert not (tmp_path / f"{database}_schema.csv").exists()


def test_docstrings_link_existing_schema_pages():
    """Every schema page that a docstring of the package links to exists in the docs."""
    pages = {page.name.removesuffix(" schema.rst") for page in SCHEMA_PAGES.glob("*.rst")}
    links = {
        (module.relative_to(PACKAGE).as_posix(), table)
        for module in PACKAGE.rglob("*.py")
        for table in re.findall(
            r":ref:`(?:[^`<]*<)?(\w+)_schema>?`", module.read_text(encoding="utf-8")
        )
    }
    assert {table for _, table in links} >= {"clinical", "samples", "celltag"}
    assert {link for link in links if link[1] not in pages} == set()
