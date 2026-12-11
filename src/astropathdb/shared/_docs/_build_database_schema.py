"""This module was designed to build the csv and rst files for the database schema."""

import itertools
import pathlib
import shutil
from collections.abc import Iterable
from dataclasses import dataclass

import yaml as yml

from astropathdb.db_io._orm import SchemaColumnNames
from astropathdb.db_io.dbconnect import AstroDB
from astropathdb.logging.astropathdb_logging import astropathdb_logger

CLINICAL_TABLES = ("clinical", "extendedclinical")
"""The tables of free-form study columns, whose names can collide with unrelated terms."""

DESCRIBED_CLINICAL_COLUMNS = ("astroid", "sampleid")
"""The columns of the clinical tables that have a general meaning and so a description.

Every other column of a clinical table shows ``NA``.
"""

SNAPSHOT_HEADER = "# Written by BuildDocsSchema(astrodb=AstroDB()), which refreshes it.\n"


@dataclass
class DocsFileType:
    """data class for a BoundingBox."""

    pathname: str
    sphinx_ext: str = None
    filename: tuple = None
    data: dict = None
    defs: tuple = None


@dataclass
class DocsYAMLFileType:
    """data class for a BoundingBox."""

    filename: tuple
    pathname: str = pathlib.Path.joinpath(pathlib.Path("defs"), "yml")
    sphinx_ext: str = ".yml"
    data: dict = None
    defs: tuple = None


@dataclass
class DocsTemplateRSTFileType:
    """data class for a BoundingBox."""

    filename: str
    pathname: str = pathlib.Path.joinpath(pathlib.Path("defs"), "rst")
    sphinx_ext: str = ".txt"
    data: dict = None
    defs: tuple = None


class BuildDocsSphinxUtils:
    """methods for helping to create sphinx related syntax things when building the docs."""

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
        """Format a sphinx link to a schema reference.

        The link will be in the format f"\\:ref:`{term.capitalize()}<{term} schema>`".

        Args:
            term: the term for the naming and reference
        """
        return f":ref:`{term.capitalize()}<{term}_schema>`"

    @staticmethod
    def format_sphinx_insert(term: str) -> str:
        """Format a sphinx substitution.

        Args:
            term: the term to substitute
        """
        return rf"\ |{term}|"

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


class BuildDocsFileUtils(BuildDocsSphinxUtils):
    """helpful methods for interacting with the file system when creating the docs schema."""

    def __init__(self, schema_path: pathlib.Path | None = None) -> None:
        """Build the schema docs."""
        # paths
        if schema_path is None:
            here = pathlib.Path(__file__).parent
            schema_path = here / "../../../../docs/database_schema"
        self.schema_path = pathlib.Path(schema_path)
        self.output_path = self.schema_path / "_generated"
        #
        self.terms = DocsYAMLFileType("terms")
        self.data_types = DocsYAMLFileType("data_types")
        self.table_definitions = DocsYAMLFileType("table_definitions")
        self.database_columns = DocsYAMLFileType("database_columns")
        self.measurement_categories = DocsYAMLFileType("measurement_categories")
        #
        self.schema_template = DocsTemplateRSTFileType(
            "schema_template", defs="short_description"
        )
        self.schema_template_long = DocsTemplateRSTFileType(
            "schema_template_long", defs="long_description"
        )
        self.schema_template_table = DocsTemplateRSTFileType("schema_template_table", defs="")
        self.schema_template_global = DocsTemplateRSTFileType(
            "schema_template_global", defs=""
        )
        self.schema_template_global_table = DocsTemplateRSTFileType(
            "schema_template_global_table", defs=""
        )
        self.measurement_definitions_template = DocsTemplateRSTFileType(
            "measurement_definitions_template", defs=""
        )
        #
        self.rst = DocsFileType(pathname="rst", sphinx_ext=" schema.rst")
        self.csv = DocsFileType(pathname="csv", sphinx_ext=" schema.csv")
        #
        self.table_vars = ["name", "type", "length", "description"]
        #
        self.defs_pathname = "defs"
        self.sphinx_input_ext = ".txt"
        #
        self.global_schema = {
            "filename": "database_schema.csv",
            "header": "Table Name, Description \n",
        }
        self.template = {"lower": "template", "upper": "TEMPLATE"}
        self.database_template = {"lower": "database", "upper": "DATABASE"}

    def _prepare_docs_filepath(
        self, filename: str, ext: str | None = None, prepend_path: str | None = None
    ) -> pathlib.Path:
        """Get the path of a file of the output folder.

        Args:
            filename: the filename
            ext: optional value to use as the file extension when writing the
                file
            prepend_path: optional value to use to prepend the path between
                the output folder and the file
        """
        #
        filename = (
            pathlib.Path(filename) if ext is None else pathlib.Path(filename).with_suffix(ext)
        )
        if prepend_path is not None:
            filename = pathlib.Path.joinpath(pathlib.Path(prepend_path), filename)
        return self.output_path / filename

    def create_file(
        self,
        filename: str,
        data: str | None = None,
        ext: str | None = None,
        prepend_path: str | None = None,
    ) -> None:
        """Create a file with or without content.

        Args:
            filename: the name of the file to append
            data: the data to add
            ext: optional value to use as the file extension when writing the
                file
            prepend_path: optional value to use to prepend the path between
                the output folder and the file

        """
        #
        filename = self._prepare_docs_filepath(filename, ext, prepend_path)
        #
        if data is None:
            with pathlib.Path.open(filename, mode="w", encoding="utf-8") as f:
                pass
            return
        #
        with pathlib.Path.open(filename, mode="w", encoding="utf-8") as f:
            f.write(data)

    def append_file(
        self, filename: str, data: str, ext: str | None = None, prepend_path: str | None = None
    ) -> None:
        """Append a file.

        Args:
            filename: the name of the file to append
            data: the data to add
            ext: optional value to use as the file extension when writing the
                file
            prepend_path: optional value to use to prepend the path between
                the output folder and the file
        """
        filename = self._prepare_docs_filepath(filename, ext, prepend_path)
        #
        with pathlib.Path.open(filename, mode="a", encoding="utf-8") as f:
            f.write(data)

    def append_description_files(
        self, table_name: str, table_data: dict, desc_type: str
    ) -> None:
        """Create the replace string for the description and append the description file.

        Args:
            table_name: the current term to handle
            table_data: the values for the current term from the table_defintions.yml
            desc_type: which description file to append to (short or long)
        """
        data = self.format_sphinx_replace(f"{table_name}_{desc_type}", table_data[desc_type])
        #
        self.append_file(
            desc_type, data, ext=self.sphinx_input_ext, prepend_path=self.defs_pathname
        )

    def get_table_schema_output_path(
        self, table_name: str, file_type: str = "rst"
    ) -> tuple[str, str]:
        """Get the path prepend and the fullfile name for the output file.

        Args:
            table_name: the current term to handle
            file_type: the output file type: 'rst' or 'csv'
        """
        file_type = getattr(self, file_type)
        #
        return file_type.pathname, f"{table_name}{file_type.sphinx_ext}"

    def create_rst_file(self, table_name: str, template: str) -> bool:
        """Write the rst schema files for each table.

        Will use either the short or long description templates.
        """
        #
        file_parts = self.get_table_schema_output_path(table_name)
        #
        if pathlib.Path.is_file(
            self._prepare_docs_filepath(file_parts[1], prepend_path=file_parts[0])
        ):
            return False
        #
        # build and write the rst files
        #
        for value in self.template.values():
            template = template.replace(value, table_name)
            table_name = table_name.capitalize()
        #
        self.create_file(file_parts[1], template, prepend_path=file_parts[0])
        return True

    def append_table_to_rst_file(self, table_name: str, template: str, database: str) -> None:
        """Write the rst schema files for each table.

        Will use either the short or long description templates.
        """
        file_parts = self.get_table_schema_output_path(table_name)
        #
        # add the table to the rst files
        #
        for value in self.template.values():
            template = template.replace(value, table_name)
            table_name = table_name.capitalize()
        #
        for value in self.database_template.values():
            template = template.replace(value, database)
        #
        self.append_file(file_parts[1], f"\n\n{template}", prepend_path=file_parts[0])

    def create_table_line(self, term: str) -> str:
        """Create a new line for the csv tables with the input term.

        Args:
            term: the term to create the new line for
        """
        new_line = ""
        for key in self.table_vars:
            new_line += self.format_sphinx_insert(f"{term}_{key}") + ","
        #
        return new_line.rstrip(new_line[-1])


class MeasurementDefinitions:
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
            BuildDocsSphinxUtils.format_sphinx_ref_link(table)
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
        return BuildDocsSphinxUtils.format_sphinx_list_table(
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
        return BuildDocsSphinxUtils.format_sphinx_list_table(rows, "15, 60, 25")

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


class BuildDocsSchema(BuildDocsFileUtils):
    """Build the schema pages of the documentation from a snapshot of the database columns.

    The snapshot, ``defs/yml/database_columns.yml`` under ``schema_path``, holds the data type
    of each column of each table of :attr:`~.BuildDocsSchema.databases`. The other yml files
    of that folder define the columns (terms), the data types, the tables and the categories
    of the measurement definitions page. The Sphinx build writes the pages from them into
    ``_generated`` under ``schema_path``, a folder that git ignores and each build replaces.

    An ``astrodb`` refreshes the snapshot from the databases of its ``wsi_dbs_metadata``
    before the pages are built. Refresh it from a clone of the repository when a database is
    added to :attr:`~.APDBWSICONST.WSI_DATABASES`::

        from astropathdb import AstroDB
        from astropathdb.shared._docs._build_database_schema import BuildDocsSchema

        BuildDocsSchema(astrodb=AstroDB())

    A column without a definition in the terms is logged, and a table without a definition
    is kept in ``tables_w_no_defs``.

    Args:
        *args: The ``schema_path``, the docs/database_schema folder, which defaults to the
            one of the repository.
        astrodb: A connection whose databases are written to the snapshot.
        dont_run: Skip the build.
        **kwargs: Keyword arguments for :class:`~.BuildDocsFileUtils`.
    """

    def __init__(
        self, *args, astrodb: AstroDB | None = None, dont_run: bool = False, **kwargs
    ) -> None:
        super().__init__(*args, **kwargs)
        self.astrodb = astrodb
        self.tables = []
        self.tables_w_no_defs = []
        if not dont_run:
            self.build_schema()

    @property
    def databases(self) -> dict[str, dict]:
        """The databases of the snapshot, by their registered names, with their tables."""
        return self.database_columns.data

    def build_schema(self) -> None:
        """Build all schema tables, from the databases of the astrodb when there is one."""
        if self.astrodb is not None:
            self._write_database_columns()
        self._get_schema_definition_files()
        self._create_new_global_schema_files()
        self.loop_through_tables()
        self.add_global_toc_tree()
        self.write_measurement_definitions()

    def _definition_filepath(self, file_type: DocsFileType) -> pathlib.Path:
        """Get the path of a definition file, which the schema path holds."""
        filename = pathlib.Path(file_type.filename).with_suffix(file_type.sphinx_ext)
        return self.schema_path / file_type.pathname / filename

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
        self._definition_filepath(self.database_columns).write_text(
            definition, encoding="utf-8"
        )

    def _read_files_definitions_file(self, file_type: DocsFileType) -> dict:
        """Read the files provided by the input file type.

        Args:
            file_type: a file type defined by BuildDocs
        """
        filename = self._definition_filepath(file_type)
        #
        with pathlib.Path.open(filename, "r", encoding="utf-8") as stream:
            if file_type.sphinx_ext == DocsYAMLFileType.sphinx_ext:
                data = yml.safe_load(stream)
            else:
                data = stream.read()
        #
        return data

    def _get_schema_definition_files(self) -> None:
        """Get the schema yml files."""
        self.terms.data = self._read_files_definitions_file(self.terms)
        self.table_definitions.data = self._read_files_definitions_file(self.table_definitions)
        self.data_types.data = self._read_files_definitions_file(self.data_types)
        self.database_columns.data = self._read_files_definitions_file(self.database_columns)
        self.measurement_categories.data = self._read_files_definitions_file(
            self.measurement_categories
        )
        self.schema_template.data = self._read_files_definitions_file(self.schema_template)
        self.schema_template_long.data = self._read_files_definitions_file(
            self.schema_template_long
        )
        self.schema_template_table.data = self._read_files_definitions_file(
            self.schema_template_table
        )
        self.schema_template_global.data = self._read_files_definitions_file(
            self.schema_template_global
        )
        self.schema_template_global_table.data = self._read_files_definitions_file(
            self.schema_template_global_table
        )
        self.measurement_definitions_template.data = self._read_files_definitions_file(
            self.measurement_definitions_template
        )

    def _database_level_summary_tables(self, database: str, template: str) -> None:
        """Create summary tables for a specific database."""
        db_template = self.global_schema["filename"].replace("database", f"{database}")
        self.create_file(db_template, self.global_schema["header"])
        #
        for value in self.database_template.values():
            template = template.replace(value, database)
        #
        self.append_file(
            self.global_schema["filename"].replace(".csv", ".rst"), f"\n\n{template}"
        )

    def _create_new_global_schema_files(self) -> None:
        """Clear out the output folder and create new schema definitions files.

        Creates the 'short_description.txt' and 'long_description.txt'
        files. Also creates a 'schema.csv' with the header lines for
        the table.
        """
        if self.output_path.exists():
            shutil.rmtree(self.output_path)
        for pathname in (self.defs_pathname, self.rst.pathname):
            (self.output_path / pathname).mkdir(parents=True)
        for database in self.databases:
            (self.output_path / self.csv.pathname / database).mkdir(parents=True)
        #
        self.create_file(
            self.schema_template.defs,
            ext=self.sphinx_input_ext,
            prepend_path=self.defs_pathname,
        )
        self.create_file(
            self.schema_template_long.defs,
            ext=self.sphinx_input_ext,
            prepend_path=self.defs_pathname,
        )
        self.create_file(
            self.global_schema["filename"].replace(".csv", ".rst"),
            self.schema_template_global.data,
        )
        #
        for database in self.databases:
            self._database_level_summary_tables(
                database, self.schema_template_global_table.data
            )

    def loop_through_tables(self) -> None:
        """For each table in the table definitions, update the schema description files.

        Updates the files themselves, the schema.csv file, the rst files, and the csv files.
        """
        for database, tables in self.databases.items():
            for table in sorted(tables):
                if table in self.table_definitions.data:
                    table_data = self.table_definitions.data[table]
                    table_data["columns"] = tables[table]
                    self.handle_schema_desc_file(table, table_data, database)
                    self.append_global_schema_file(table, database)
                    self.create_table_schema_file(table, table_data, database)
                else:
                    self.tables_w_no_defs.append([database, table])

    def handle_schema_desc_file(
        self, table_name: str, table_data: dict, database: str
    ) -> None:
        """Append the long/short description definition text files for the documentation.

        Args:
            table_name: the current term to handle
            table_data: the values for the current term from the table_defintions.yml
            database: the database to which the table belongs

        """
        if self.schema_template_long.defs in table_data:
            new = self.create_rst_file(table_name, self.schema_template_long.data)
            if new:
                self.append_description_files(
                    table_name, table_data, self.schema_template_long.defs
                )
        else:
            new = self.create_rst_file(table_name, self.schema_template.data)
        #
        self.append_table_to_rst_file(table_name, self.schema_template_table.data, database)
        if new:
            self.append_description_files(table_name, table_data, self.schema_template.defs)
            self.tables.append(table_name)

    def append_global_schema_file(self, table_name: str, database: str) -> None:
        """Append the global schema csv file for the table.

        Args:
            table_name: the current term to handle
            database: the database to which the table belongs
        """
        column1 = self.format_sphinx_ref_link(table_name)
        column2 = self.format_sphinx_insert_with_appends(table_name, self.schema_template.defs)
        #
        new_line = f"{column1},{column2}\n"
        #
        self.append_file(
            self.global_schema["filename"].replace("database", f"{database}"), new_line
        )

    def _format_to_log(self, c_name: str, table_name: str) -> str:
        """Format a log message for a missing term."""
        return f"{c_name} for table {table_name} not defined in terms"

    def _column_description(self, term: str, table: str) -> str | None:
        """Get the description of a column in a table, or None; log a term that has none.

        A clinical table describes only its ``DESCRIBED_CLINICAL_COLUMNS``.
        """
        if table in CLINICAL_TABLES and term not in DESCRIBED_CLINICAL_COLUMNS:
            return None
        description = self.terms.data.get(term, {}).get("description")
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
            if "category" in self.terms.data.get(column, {})
        }
        column_descriptions = {}
        for column, table in sorted(columns):
            description = self._column_description(column, table)
            if description is not None:
                column_descriptions.setdefault(column, {})[table] = description
        return column_descriptions

    def create_table_schema_file(
        self, table_name: str, table_data: dict, database: str
    ) -> None:
        """Create the table schema files.

        Args:
            table_name: the current term to handle
            table_data: the values for the current term from the table_defintions.yml
            database: the database to which the table belongs
        """
        file_data = ", ".join(self.table_vars) + "\n"
        #
        for c_name, d_type in table_data["columns"].items():
            d_len = self.data_types.data[d_type]["length"]
            desc = self._column_description(c_name, table_name)
            if desc is None:
                desc = "NA"
            file_data += f'{c_name}, {d_type}, {d_len}, "{desc}"\n'
        #
        file_parts = self.get_table_schema_output_path(table_name, file_type="csv")
        #
        self.create_file(file_parts[1], file_data, prepend_path=f"{file_parts[0]}/{database}")

    def add_global_toc_tree(self) -> None:
        """Add a hidden toc tree for all tables in the global rst file."""
        #
        self.append_file(
            self.global_schema["filename"].replace(".csv", ".rst"),
            "\n\n.. toctree::\n   :hidden:\n\n",
        )
        #
        for table in sorted(self.tables):
            self.append_file(
                self.global_schema["filename"].replace(".csv", ".rst"),
                f"   rst/{table} schema\n",
            )

    def write_measurement_definitions(self) -> None:
        """Write the measurement definitions page from the categorized terms."""
        definitions = MeasurementDefinitions(
            self.measurement_categories.data,
            self.terms.data,
            self._column_descriptions(),
            self.tables,
        )
        self.create_file(
            "measurement_definitions.rst",
            f"{self.measurement_definitions_template.data}\n{definitions.sections()}",
        )
