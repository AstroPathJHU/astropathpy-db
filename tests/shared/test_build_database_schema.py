# pylint: skip-file

"""tests for the database schema documentation builder."""

import shutil
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from astropathdb.shared._docs._build_database_schema import BuildDocsSchema

DOCS_DEFS = Path(__file__).parents[2] / "docs" / "database_schema" / "defs"
DATABASES = ("apmifwsi001_DR2", "apmifwsi002_DR3")
ASTROID_START = "The identifier of a sample in the public databases"


@pytest.fixture
def builder(tmp_path):
    """A builder for two databases that writes into a copy of the definitions."""
    shutil.copytree(DOCS_DEFS, tmp_path / "defs")
    astrodb = SimpleNamespace(public_dbs_metadata={database: {} for database in DATABASES})
    schema_builder = BuildDocsSchema(tmp_path, astrodb=astrodb, dont_run=True)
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
    """The documented databases are the public ones of the astrodb."""
    assert builder.databases is builder.astrodb.public_dbs_metadata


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
    gridarea, samplestats, hotspotcd8 = (
        table_csv(builder, DATABASES[0], table, columns).splitlines()[1:]
        for table in ("gridarea", "samplestats", "hotspotcd8")
    )
    assert gridarea[0] == 'area, float, 8, "The area of the grid region."'
    assert samplestats[1].startswith('ncells, int, 4, "The number of good cells')
    assert hotspotcd8[0] == 'area, float, 8, "NA"'
