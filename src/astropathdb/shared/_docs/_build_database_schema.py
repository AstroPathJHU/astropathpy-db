"""Build the database schema and measurement definitions pages of the documentation."""

import itertools
import pathlib
import shutil
from collections.abc import Iterable

import yaml as yml

from astropathdb.db_io._orm import SchemaColumnNames
from astropathdb.db_io.dbconnect import AstroDB
from astropathdb.logging.astropathdb_logging import astropathdb_logger
from astropathdb.shared._constants import DocsCONST

CLINICAL_TABLES = ("clinical", "extendedclinical")
"""The tables of clinical study columns, whose names can collide with unrelated terms.

The extended clinical was a view used for analysis that joined the clinical table with the
sample table, and was removed from subsequent builds. Its presence should not be relied
upon.
"""

DESCRIBED_CLINICAL_COLUMNS = ("astroid", "sampleid")
"""The columns of the clinical tables that specify the sample identifiers.

The AstroID is the unique multi-part identifier designating the patient, diagnosis, clinical
visit a sample was collected on, and the sample itself. The SampleID is the unique identifier
for a sample or slide in the database.
"""

SNAPSHOT_HEADER = "# Written by DocsSchema(astrodb=AstroDB()), which refreshes it.\n"

DESCRIPTION_TEMPLATES = {
    entry["defs"]: entry["filename"] for entry in DocsCONST.TEMPLATE_FILES if "defs" in entry
}
"""The head template of a table's schema page by the longest description the table has."""

SHORT_DESCRIPTION, LONG_DESCRIPTION = DESCRIPTION_TEMPLATES


class SchemaUtils:
    """Sphinx syntax of the schema pages."""

    @staticmethod
    def format_sphinx_replace(term: str, value: str) -> str:
        """Format a sphinx replace:: statement. These are the definitions.

        Args:
            term: the term for the replace statement
            value: the value for the replace statement
        """
        return f".. |{term}| replace:: {value} \n"

    @staticmethod
    def format_sphinx_ref_link(term: str) -> str:
        """Format a link to the schema page of the table ``term``.

        Args:
            term: the term for the naming and reference
        """
        return f":ref:`{term.capitalize()}<{term}_schema>`"

    @staticmethod
    def format_sphinx_insert_with_appends(term: str, append: str) -> str:
        """Format a sphinx substitution with an appending variable.

        Args:
            term: the term to substitute
            append: the value to append to the term
        """
        return rf"\ |{term}_{append}| "

    @staticmethod
    def format_sphinx_list_table(rows: list[list[str]], widths: str, title: str = "") -> str:
        """Format a list-table whose first row is the header; a cell may span several lines."""
        table = [
            f".. list-table:: {title}".rstrip(),
            "   :header-rows: 1",
            f"   :widths: {widths}",
            "",
        ]
        for row in rows:
            for index, cell in enumerate(row):
                bullet = "   * - " if index == 0 else "     - "
                table.extend(
                    (bullet if line_index == 0 else "       ") + line
                    for line_index, line in enumerate(cell.splitlines() or [""])
                )
        return "\n".join(line.rstrip() for line in table)

    @staticmethod
    def fill_template(
        template: str, table: str | None = None, database: str | None = None
    ) -> str:
        """Replace the table and database placeholders of a template.

        Args:
            template: the template text
            table: the table name, written as is and capitalized
            database: the database name
        """
        if table is not None:
            names = (table, table.capitalize())
            for placeholder, name in zip(DocsCONST.TEMPLATE, names, strict=True):
                template = template.replace(placeholder, name)
        if database is not None:
            for placeholder in DocsCONST.DATABASE:
                template = template.replace(placeholder, database)
        return template


class Measurements:
    """The sections of the Measurement Definitions page, one per category, in file order.

    A section lists the terms of its category that name a column of the snapshot, each with
    the tables that hold it. A category with a ``pattern`` describes each part of the pattern
    in place of the columns the pattern names.

    Args:
        categories: The categories of measurement_categories.yml.
        terms: The terms of terms.yml, whose ``category`` places them in a section.
        column_descriptions: The description of each column of the snapshot in each table
            that describes it.
        schema_tables: The tables that have a schema page.
    """

    def __init__(
        self,
        categories: dict,
        terms: dict,
        column_descriptions: dict[str, dict[str, str]],
        schema_tables: list[str],
    ) -> None:
        self.categories = categories
        self.column_descriptions = column_descriptions
        self.schema_tables = set(schema_tables)
        self.category_terms = self._categorize(terms)

    def _categorize(self, terms: dict) -> dict[str, list[str]]:
        """Map each category to its terms that name a described column of the snapshot."""
        category_terms = {category: [] for category in self.categories}
        for term, term_data in terms.items():
            category = term_data.get("category")
            if category is None:
                continue
            if category not in category_terms:
                astropathdb_logger.warning(
                    "category %s of term %s is not a measurement category", category, term
                )
            elif term in self.column_descriptions:
                category_terms[category].append(term)
        return category_terms

    def _table_links(self, tables: Iterable[str]) -> str:
        """Link each of ``tables`` that has a schema page and name the others."""
        return ", ".join(
            SchemaUtils.format_sphinx_ref_link(table)
            if table in self.schema_tables
            else f"``{table}``"
            for table in sorted(tables)
        )

    def _describe(self, term: str) -> str:
        """Format the description of a term, by table when it differs between its tables."""
        tables_by_text = {}
        for table, text in self.column_descriptions[term].items():
            if text != "NA":
                tables_by_text.setdefault(" ".join(text.split()), []).append(f"``{table}``")
        if len(tables_by_text) == 1:
            return next(iter(tables_by_text))
        return "\n".join(
            f"- {', '.join(tables)}: {text}" for text, tables in tables_by_text.items()
        )

    def _pattern_table(
        self, pattern: dict[str, dict[str, str]], names: dict[tuple[str, ...], str]
    ) -> str:
        """Format the parts of a pattern, each with the tables of the columns it names."""
        rows = [["Part", "Value", "Description", "Tables"]]
        for index, (part, values) in enumerate(pattern.items()):
            for value, text in values.items():
                tables = set().union(
                    *(
                        self.column_descriptions.get(name, {})
                        for parts, name in names.items()
                        if parts[index] == value
                    )
                )
                rows.append([part, f"``{value}``", text, self._table_links(tables)])
        title = "".join(f"<{part}>" for part in pattern)
        return SchemaUtils.format_sphinx_list_table(
            rows, "15, 15, 45, 25", f"Columns named ``{title}``"
        )

    def _term_table(self, terms: list[str]) -> str:
        """Format the terms, each with its description and the tables that describe it."""
        rows = [["Term", "Description", "Tables"]]
        rows.extend(
            [
                f"``{term}``",
                self._describe(term),
                self._table_links(self.column_descriptions[term]),
            ]
            for term in terms
        )
        return SchemaUtils.format_sphinx_list_table(rows, "15, 60, 25")

    def _section(self, category: str) -> str:
        """Format the section of a category."""
        category_data = self.categories[category]
        title = category_data["title"]
        blocks = [
            f"{title}\n{'=' * len(title)}",
            " ".join(category_data["description"].split()),
        ]
        terms = self.category_terms[category]
        pattern = category_data.get("pattern")
        if pattern:
            names = {parts: "".join(parts) for parts in itertools.product(*pattern.values())}
            blocks.append(self._pattern_table(pattern, names))
            terms = [term for term in terms if term not in names.values()]
        if terms:
            blocks.append(self._term_table(terms))
        return "\n\n".join(blocks)

    def sections(self) -> str:
        """Format the sections of the categories."""
        return "\n\n".join(self._section(category) for category in self.categories) + "\n"


class DocsSchema:
    """Build the schema pages of the documentation from a snapshot of the database columns.

    The snapshot, ``defs/yml/database_columns.yml`` under ``schema_path``, holds the data type
    of each column of each table of :attr:`~.DocsSchema.databases`. The other yml files of
    that folder define the columns (terms), the data types, the tables and the categories of
    the measurement definitions page. The pages are written into ``_generated`` beside
    ``schema_path``, a folder that git ignores and each build replaces. When ``schema_path``
    lies in a ``docs`` folder, the measurement definitions page includes its external refs.

    An ``astrodb`` refreshes the snapshot from the databases of its ``wsi_dbs_metadata``
    before the pages are built. Refresh it from a clone of the repository when a database is
    added to :attr:`~.APDBWSICONST.WSI_DATABASES`::

        from astropathdb import AstroDB
        from astropathdb.shared._docs._build_database_schema import DocsSchema

        DocsSchema(astrodb=AstroDB())

    A column without a definition in the terms is logged, and a table without a definition
    is kept in ``tables_w_no_defs``.

    Args:
        schema_path: The docs/data_reference/database_schema folder, which defaults to the
            one of the repository.
        astrodb: A connection whose databases are written to the snapshot.
        dont_run: Skip the build.
    """

    def __init__(
        self,
        schema_path: pathlib.Path | str | None = None,
        *,
        astrodb: AstroDB | None = None,
        dont_run: bool = False,
    ) -> None:
        if schema_path is None:
            # the repository holds src/astropathdb/shared/_docs
            schema_path = pathlib.Path(__file__).parents[4].joinpath(DocsCONST.DOCS_SCHEMA)
        self.schema_path = pathlib.Path(schema_path)
        self.output_path = self.schema_path.parent.joinpath(DocsCONST.GENERATED_SCHEMA)
        self.astrodb = astrodb
        self.tables = []
        self.tables_w_no_defs = []
        self._yml = {}
        self._templates = {}
        if not dont_run:
            self.build_schema()

    @property
    def databases(self) -> dict[str, dict[str, dict[str, str]]]:
        """The tables of each database of the snapshot, by its registered name, after a build.

        Each table maps its columns to their data types.
        """
        return self._yml["database_columns"]

    @staticmethod
    def _page_path(file_type: dict[str, str], table: str, folder: str = "") -> pathlib.Path:
        """Get the path of a table's page of a ``DocsCONST`` file type, under ``folder``."""
        return pathlib.Path(file_type["pathname"], folder, f"{table}{file_type['sphinx_ext']}")

    def _yml_path(self, name: str) -> pathlib.Path:
        """Get the path of a yml definition file."""
        return self.schema_path.joinpath(DocsCONST.DEFS_YML, f"{name}.yml")

    def _write_database_columns(self) -> None:
        """Write the snapshot of the columns of the databases of the astrodb."""
        database_columns = {}
        for db in self.astrodb.wsi_dbs_metadata:
            self.astrodb.load_db_session(db)
            dbsession = getattr(self.astrodb, db)
            # pylint: disable=protected-access
            columns = dbsession._dbcolumns  # noqa: SLF001
            database_columns[dbsession.database] = {
                table: dict(
                    zip(
                        table_columns[SchemaColumnNames.column_name],
                        table_columns[SchemaColumnNames.data_type],
                        strict=True,
                    )
                )
                for table, table_columns in columns.groupby(SchemaColumnNames.table_name)
            }
        #
        definition = SNAPSHOT_HEADER + yml.safe_dump(database_columns, sort_keys=False)
        self._yml_path("database_columns").write_text(definition, encoding="utf-8")

    def _read_definitions(self) -> None:
        """Read the yml definitions and the page templates."""
        self._yml = {
            name: yml.safe_load(self._yml_path(name).read_text(encoding="utf-8"))
            for name in DocsCONST.YAML_FILES
        }
        template_path = self.schema_path.joinpath(DocsCONST.DEFS_RST)
        self._templates = {
            entry["filename"]: template_path.joinpath(
                entry["filename"] + DocsCONST.SPHINX_INPUT_EXT
            ).read_text(encoding="utf-8")
            for entry in DocsCONST.TEMPLATE_FILES
        }

    def _format_to_log(self, c_name: str, table_name: str) -> str:
        """Format a log message for a missing term."""
        return f"{c_name} for table {table_name} not defined in terms"

    def _column_description(self, term: str, table: str) -> str | None:
        """Get the description of a column in a table, or None; log a term that has none.

        A clinical table describes only its ``DESCRIBED_CLINICAL_COLUMNS``.
        """
        if table in CLINICAL_TABLES and term not in DESCRIBED_CLINICAL_COLUMNS:
            return None
        description = self._yml["terms"].get(term, {}).get("description")
        if isinstance(description, dict):
            description = description.get(table)
        if description is None:
            astropathdb_logger.info(self._format_to_log(term, table))
        return description

    def _column_descriptions(self) -> dict[str, dict[str, str]]:
        """Map each categorized column of the snapshot to its description in each table."""
        columns = {
            (column, table)
            for tables in self.databases.values()
            for table, table_columns in tables.items()
            for column in table_columns
            if "category" in self._yml["terms"].get(column, {})
        }
        column_descriptions = {}
        for column, table in sorted(columns):
            description = self._column_description(column, table)
            if description is not None:
                column_descriptions.setdefault(column, {})[table] = description
        return column_descriptions

    def _table_csv(self, table: str, columns: dict[str, str]) -> str:
        """Format the csv of the columns of a table, each with its type, length and description."""
        rows = [", ".join(DocsCONST.TABLE_VARS)]
        for column, data_type in columns.items():
            length = self._yml["data_types"][data_type]["length"]
            description = self._column_description(column, table)
            description = "NA" if description is None else description
            rows.append(f'{column}, {data_type}, {length}, "{description}"')
        return "\n".join(rows) + "\n"

    def _sort_tables(self) -> dict[str, list[str]]:
        """Get the sorted tables of each database that have a definition, and so a page.

        Sets ``tables`` to those tables in the order they are first seen, and
        ``tables_w_no_defs`` to the others.
        """
        definitions = self._yml["table_definitions"]
        database_tables = {}
        self.tables_w_no_defs = []
        for database, tables in self.databases.items():
            database_tables[database] = [
                table for table in sorted(tables) if table in definitions
            ]
            self.tables_w_no_defs.extend(
                [database, table] for table in sorted(tables) if table not in definitions
            )
        self.tables = list(dict.fromkeys(itertools.chain(*database_tables.values())))
        return database_tables

    def _table_header(self, table: str) -> str:
        """Format the head of the schema page of a table, with its long description if any."""
        definition = self._yml["table_definitions"][table]
        description = LONG_DESCRIPTION if LONG_DESCRIPTION in definition else SHORT_DESCRIPTION
        template = self._templates[DESCRIPTION_TEMPLATES[description]]
        return SchemaUtils.fill_template(template, table)

    def _table_pages(self, database_tables: dict[str, list[str]]) -> dict[pathlib.Path, str]:
        """Format the pages of each table and the table list of each database.

        A table's schema page holds a tab for each database that has the table.
        """
        rst, csv = DocsCONST.RST, DocsCONST.CSV
        pages = {
            self._page_path(rst, table): self._table_header(table) for table in self.tables
        }
        for database, tables in database_tables.items():
            table_list = [DocsCONST.GLOBAL_SCHEMA["header"]]
            for table in tables:
                tab = SchemaUtils.fill_template(
                    self._templates["schema_template_table"], table, database
                )
                pages[self._page_path(rst, table)] += f"\n\n{tab}"
                columns = self.databases[database][table]
                pages[self._page_path(csv, table, database)] = self._table_csv(table, columns)
                ref = SchemaUtils.format_sphinx_ref_link(table)
                description = SchemaUtils.format_sphinx_insert_with_appends(
                    table, SHORT_DESCRIPTION
                )
                table_list.append(f"{ref},{description}\n")
            list_path = pathlib.Path(f"{database}{DocsCONST.GLOBAL_SCHEMA['database']}")
            pages[list_path] = "".join(table_list)
        return pages

    def _global_page(self) -> dict[pathlib.Path, str]:
        """Format the database schema page: a tab of each database and a hidden toctree."""
        tabs = (
            SchemaUtils.fill_template(
                self._templates["schema_template_global_table"], database=db
            )
            for db in self.databases
        )
        documents = (
            self._page_path(DocsCONST.RST, table).with_suffix("").as_posix()
            for table in sorted(self.tables)
        )
        toctree = "".join(f"   {document}\n" for document in documents)
        page = "\n\n".join((self._templates["schema_template_global"], *tabs))
        return {
            pathlib.Path(DocsCONST.GLOBAL_SCHEMA["rst"]): (
                f"{page}\n\n.. toctree::\n   :hidden:\n\n{toctree}"
            )
        }

    def _description_defs(self) -> dict[pathlib.Path, str]:
        """Format the replace definitions of the short and long descriptions of the tables."""
        definitions = self._yml["table_definitions"]
        return {
            pathlib.Path(DocsCONST.DEFS, desc).with_suffix(
                DocsCONST.SPHINX_INPUT_EXT
            ): "".join(
                SchemaUtils.format_sphinx_replace(f"{table}_{desc}", definitions[table][desc])
                for table in self.tables
                if desc in definitions[table]
            )
            for desc in DESCRIPTION_TEMPLATES
        }

    def _external_refs_include(self) -> str:
        """Format the include of the external refs of the docs folder, or "" without one."""
        docs = next(
            (
                folder
                for folder in self.schema_path.resolve().parents
                if folder.name == DocsCONST.DOCS
            ),
            None,
        )
        if docs is None:
            return ""
        refs = docs.joinpath(DocsCONST.EXTERNAL_REFS).relative_to(
            self.output_path.resolve(), walk_up=True
        )
        return f".. include:: {refs.as_posix()}\n\n"

    def _measurement_definitions(self) -> dict[pathlib.Path, str]:
        """Format the measurement definitions page from the categorized terms."""
        measurements = Measurements(
            self._yml["measurement_categories"],
            self._yml["terms"],
            self._column_descriptions(),
            self.tables,
        )
        template = self._templates["measurement_definitions_template"]
        page = f"{self._external_refs_include()}{template}\n{measurements.sections()}"
        return {pathlib.Path("measurement_definitions.rst"): page}

    def _write(self, pages: dict[pathlib.Path, str]) -> None:
        """Replace the output folder with the pages."""
        if self.output_path.exists():
            shutil.rmtree(self.output_path)
        for path, text in pages.items():
            page = self.output_path.joinpath(path)
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(text, encoding="utf-8")

    def build_schema(self) -> None:
        """Build all schema pages, from the databases of the astrodb when there is one."""
        if self.astrodb is not None:
            self._write_database_columns()
        self._read_definitions()
        database_tables = self._sort_tables()
        pages = self._table_pages(database_tables)
        pages |= self._global_page()
        pages |= self._description_defs()
        pages |= self._measurement_definitions()
        self._write(pages)
