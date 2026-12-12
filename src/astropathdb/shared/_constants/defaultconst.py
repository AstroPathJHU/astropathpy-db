"""default constants used throughout the package."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar

from sidus.shared._constants import DCONST


@dataclass(frozen=True)
class APDBREF:
    """defaults for database things."""

    DEFAULT_DATABASE: ClassVar[str] = "apmifwsi001_DR2"
    """The default database to use for the package."""
    SQL_QUERY: ClassVar[str] = DCONST.EMPTY_STRING
    """The default query string to use for the package."""
    CREDS_FILEPATH: ClassVar[str] = "../../../scicreds/sciserver_creds.txt"
    """The path to the file containing the database credentials."""
    GEOM_WKT_NAME: ClassVar[str] = "wkt"
    """The name of the column in the database that contains the geometry in WKT format."""


@dataclass(frozen=True)
class DocsCONST:
    """defaults for docs building things."""

    DOCS: ClassVar[str] = "docs"
    """The name of the docs folder."""
    SCHEMA: ClassVar[str] = "database_schema"
    """The name of the database schema folder."""
    SCHEMAPATH: ClassVar[str] = f"data_reference/{SCHEMA}"
    """The location of the database schema files relative to the docs folder."""
    DOCS_SCHEMA: ClassVar[str] = f"{DOCS}/{SCHEMAPATH}"
    """The location of the database schema files relative to the repository."""
    GENERATED_SCHEMA: ClassVar[str] = "_generated"
    """The folder of the generated schema pages, beside the database schema folder."""
    DEFS: ClassVar[str] = "defs"
    """The pathname for the definitions files."""
    DEFS_YML: ClassVar[str] = f"{DEFS}/yml"
    """The folder of the YAML definitions relative to the database schema folder."""
    DEFS_RST: ClassVar[str] = f"{DEFS}/rst"
    """The folder of the page templates relative to the database schema folder."""
    EXTERNAL_REFS: ClassVar[str] = f"{DEFS}/external_refs.txt"
    """The substitutions of external links relative to the docs folder."""
    YAML_FILES: ClassVar[tuple[str, ...]] = (
        "terms",
        "data_types",
        "table_definitions",
        "database_columns",
        "measurement_categories",
    )
    """The names of the YAML files used in the docs."""
    TEMPLATE_FILES: ClassVar[list[dict[str, str]]] = [
        {"filename": "schema_template", "defs": "short_description"},
        {"filename": "schema_template_long", "defs": "long_description"},
        {"filename": "schema_template_table"},
        {"filename": "schema_template_global"},
        {"filename": "schema_template_global_table"},
        {"filename": "measurement_definitions_template"},
    ]
    """The page templates, each with the table description its ``defs`` file holds."""
    RST: ClassVar[dict[str, str]] = {"pathname": "rst", "sphinx_ext": "_schema.rst"}
    """The folder and suffix of the schema page of each table."""
    CSV: ClassVar[dict[str, str]] = {"pathname": "csv", "sphinx_ext": "_schema.csv"}
    """The folder and suffix of the column table of each table of each database."""
    TABLE_VARS: ClassVar[tuple[str, ...]] = ("name", "type", "length", "description")
    """The variables to include in the table definitions."""
    SPHINX_INPUT_EXT: ClassVar[str] = ".txt"
    """The extension for the Sphinx input files."""
    GLOBAL_SCHEMA: ClassVar[dict[str, str]] = {
        "rst": "database_schema.rst",
        "header": "Table Name, Description \n",
        "database": "_schema.csv",
    }
    """The database schema page, and the header and suffix of the table list of a database."""
    TEMPLATE: ClassVar[tuple[str, ...]] = ("template", "TEMPLATE")
    """The placeholders of a table name in a template, as written and capitalized."""
    DATABASE: ClassVar[tuple[str, ...]] = ("database", "DATABASE")
    """The placeholders of a database name in a template."""


@dataclass(frozen=True)
class ANALYSISREF:
    """defaults for analysis things."""

    DEFAULT_CUTOFFS: ClassVar[tuple[int, ...]] = (7, 7)
    DEFAULT_FEATURE_GROUPS: ClassVar[Mapping[int, tuple[str, ...]]] = MappingProxyType({
        1: ("CD163;PDL1-", "Tumor;all", "Tumor;PDL1-"),
        2: (
            "Tumor;PDL1+;PDL1:1of3",
            "CD8FoxP3;all",
            "CD8FoxP3;PD1+;PD1:1of3",
            "CD8FoxP3;PD1+;PD1:2of3",
            "CD8FoxP3;PDL1-",
            "CD8FoxP3;PDL1+;PDL1:1of3",
            "CD8;PDL1+;PDL1:1of3",
        ),
    })
