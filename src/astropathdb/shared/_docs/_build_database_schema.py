# pylint: disable=protected-access

"""
This module was designed to build the csv and rst files for the database
schema documentation
"""

from dataclasses import dataclass
import os
import pathlib
import shutil

import yaml as yml

from ...db_io.build_astrodb import AstroDB
from ...db_io.build_astrodb_utils.builddbsession import LoadDBSession


@dataclass
class DocsFileType:
    """
    data class for a BoundingBox
    """

    pathname: str
    sphinx_ext: str = None
    filename: tuple = None
    data: dict = None
    defs: tuple = None


@dataclass
class DocsYAMLFileType:
    """
    data class for a BoundingBox
    """

    filename: tuple
    pathname: str = os.path.join("defs", "yml")
    sphinx_ext: str = ".yml"
    data: dict = None
    defs: tuple = None


@dataclass
class DocsTemplateRSTFileType:
    """
    data class for a BoundingBox
    """

    filename: str
    pathname: str = os.path.join("defs", "rst")
    sphinx_ext: str = ".txt"
    data: dict = None
    defs: tuple = None


class BuildDocsSphinxUtils:
    """
    methods for helping to create specific sphinx related syntax things
    when building the docs
    """

    @staticmethod
    def filename_extension(filename, ext=None):
        """
        add file name externsions to a filename

        Args:
            filename: the filename
            ext: optional value to use as the file extension when writing the
                file
        """
        #
        if ext is not None:
            return f"{filename}{ext}"
        #
        return filename

    @staticmethod
    def filename_prepend_path(filename, prepend_path=None):
        """
        add file name externsions to a filename

        Args:
            filename: the filename
            prepend_path: optional value to use to prepend the path between
                the database_schema folder and the file
        """
        #
        if prepend_path is not None:
            return os.path.join(prepend_path, filename)
        #
        return filename

    @staticmethod
    def filename_full_path(filename, fullpath=None):
        """
        add file name externsions to a filename

        Args:
            filename: the filename
            fullpath: optional value for the full path to add to the start of
                the filename
        """
        #
        if fullpath is not None:
            return os.path.join(fullpath, filename)
        #
        return filename

    @staticmethod
    def format_sphinx_replace(term, value):
        """
        format a sphinx replace:: statement. These are the definitions

        Args:
            term: the term for the replace statement
            value: the value for the replace statement
        """
        return f".. |{term}| replace:: {value} \n"

    @staticmethod
    def format_sphinx_ref_link(term):
        """
        format a sphinx link to a schema reference. The link will
        be in the format f"\\:ref:`{term.capitalize()}<{term} schema>`"

        Args:
            term: the term for the naming and reference
        """
        return f":ref:`{term.capitalize()}<{term}_schema>`"

    @staticmethod
    def format_sphinx_insert(term):
        """
        format a sphinx substitution

        Args:
            term: the term to substitute
        """
        return rf"\ |{term}|"

    @staticmethod
    def format_sphinx_insert_with_appends(term, appen):
        """
        format a sphinx substitution with an appending variable

        Args:
            term: the term to substitute
        """
        return rf"\ |{term}_{appen}| "


class BuildDocsFileUtils(BuildDocsSphinxUtils):
    """
    helpful methods for interacting with the file system when creating
    the docs schema
    """

    def __init__(self, schema_path=None):
        """
        build the schema docs
        """
        # paths
        if schema_path is None:
            here = pathlib.Path(__file__).parent
            schema_path = here / "../../../../docs/database_schema"
        self.schema_path = schema_path
        #
        self.terms = DocsYAMLFileType("terms")
        self.data_types = DocsYAMLFileType("data_types")
        self.table_definitions = DocsYAMLFileType("table_definitions")
        #
        self.schema_template = DocsTemplateRSTFileType(
            "schema_template", defs="short_description"
        )
        self.schema_template_long = DocsTemplateRSTFileType(
            "schema_template_long", defs="long_description"
        )
        self.schema_template_table = DocsTemplateRSTFileType(
            "schema_template_table", defs=""
        )
        self.schema_template_global = DocsTemplateRSTFileType(
            "schema_template_global", defs=""
        )
        self.schema_template_global_table = DocsTemplateRSTFileType(
            "schema_template_global_table", defs=""
        )
        #
        self.rst = DocsFileType(pathname="rst", sphinx_ext=" schema.rst")
        self.csv = DocsFileType(pathname="csv", sphinx_ext=" schema.csv")
        #
        self.table_vars = {
            "name": "name",
            "type": "type",
            "length": "length",
            "description": "description",
        }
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

    def _prepare_docs_filepath(self, filename, ext=None, prepend_path=None):
        """
        add file name externsions to a filename

        Args:
            filename: the filename
            ext: optional value to use as the file extension when writing the
                file
            prepend_path: optional value to use to prepend the path between
                the database_schema folder and the file
            fullpath: optional value for the full path to add to the start of
                the filename
        """
        #
        filename = self.filename_extension(filename, ext)
        filename = self.filename_prepend_path(filename, prepend_path)
        filename = self.filename_full_path(filename, self.schema_path)
        #
        return filename

    def create_file(self, filename, data=None, ext=None, prepend_path=None):
        """
        create a file with or without content

        Args:
            filename: the name of the file to append
            data: the data to add
            ext: optional value to use as the file extension when writing the
                file
            prepend_path: optional value to use to prepend the path between
                the database_schema folder and the file

        """
        #
        filename = self._prepare_docs_filepath(filename, ext, prepend_path)
        #
        if data is None:
            with open(filename, mode="w", encoding="utf-8") as f:
                pass
            return
        #
        with open(filename, mode="w", encoding="utf-8") as f:
            f.write(data)

    def create_new_subs_file(self, filename, data=None):
        """
        create a new substitutions file for the sphinx documentation

        Args:
            filename: the file to create
        """
        #
        self.create_file(
            filename,
            data,
            ext=self.sphinx_input_ext,
            prepend_path=self.defs_pathname,
        )

    def append_file(self, filename, data, ext=None, prepend_path=None):
        """
        append a file

        Args:
            filename: the name of the file to append
            data: the data to add
        """
        filename = self._prepare_docs_filepath(filename, ext, prepend_path)
        #
        with open(filename, mode="a", encoding="utf-8") as f:
            f.write(data)

    def append_description_files(self, table_name, table_data, desc_type):
        """
        create the replace string for the input description and
        append the description file for that input

        Args:
            table_name: the current term to handle
            table_data: the values for the current term from the
                table_defintions.yml
            desc_type: which description file to append to (short or long)
        """
        data = self.format_sphinx_replace(
            f"{table_name}_{desc_type}", table_data[desc_type]
        )
        #
        self.append_file(
            desc_type,
            data,
            ext=self.sphinx_input_ext,
            prepend_path=self.defs_pathname,
        )

    def get_table_schema_output_path(self, table_name, file_type="rst"):
        """
        get the path prepend and the fullfile name for the output file

        Args:
            table_name: the current term to handle
            file_type: the output file type: 'rst' or 'csv'
        """
        file_type = getattr(self, file_type)
        #
        return file_type.pathname, f"{table_name}{file_type.sphinx_ext}"

    def create_rst_file(self, table_name, template):
        """
        Write the rst schema files for each table.

        Will use either the short or long description templates.
        """
        #
        file_parts = self.get_table_schema_output_path(table_name)
        #
        if os.path.isfile(
            self._prepare_docs_filepath(
                file_parts[1], prepend_path=file_parts[0]
            )
        ):
            return False
        #
        # build and write the rst files
        #
        for _, value in self.template.items():
            template = template.replace(value, table_name)
            table_name = table_name.capitalize()
        #
        self.create_file(file_parts[1], template, prepend_path=file_parts[0])
        return True

    def append_table_to_rst_file(self, table_name, template, database):
        """
        Write the rst schema files for each table.

        Will use either the short or long description templates.
        """
        file_parts = self.get_table_schema_output_path(table_name)
        #
        # add the table to the rst files
        #
        for _, value in self.template.items():
            template = template.replace(value, table_name)
            table_name = table_name.capitalize()
        #
        for _, value in self.database_template.items():
            template = template.replace(value, database)
            database = database.upper()
        #
        self.append_file(
            file_parts[1], f"\n\n{template}", prepend_path=file_parts[0]
        )

    def create_table_line(self, term):
        """
        create a new line for the csv tables with the input term

        Args:
            term: the term to create the new line for
        """
        new_line = ""
        for key in self.table_vars:
            new_line += self.format_sphinx_insert(f"{term}_{key}") + ","
        #
        return new_line.rstrip(new_line[-1])
        #


class BuildDocsSchema(BuildDocsFileUtils):
    """
    build the documentation schema files

    To build the schema, pass an astrodb object and
    a ``schema_path`` to this class. Update the
    yml files in the docs/database_schema/defs/yml
    folder to add new columns (terms), data types
    or table definitions.

    ``schema_path`` should be the path to the
    docs/database_schema folder.

    will print out columns that don't have definitions
    in the terms.yml and will save tables that do not
    have definitions in a property named ``tables_w_no_defs``.

    will run for all databases in the astrodb ``wsi_metadata``
    property.
    """

    def __init__(
        self, *args, astrodb: AstroDB = None, dont_run=False, **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.astrodb = astrodb
        self.tables = []
        self.tables_w_no_defs = []
        if not dont_run:
            self.build_schema()

    def build_schema(self):
        """
        build all schema tables
        """
        self._get_schema_definition_files()
        self._create_new_global_schema_files()
        self.loop_through_tables()
        self.add_global_toc_tree()

    def _read_files_definitions_file(self, file_type):
        """
        read the files provided by the input file type

        Args:
            file_type: a file type defined by BuildDocs
        """
        filename = self._prepare_docs_filepath(
            file_type.filename,
            prepend_path=file_type.pathname,
            ext=file_type.sphinx_ext,
        )
        #
        with open(filename, "r", encoding="utf-8") as stream:
            if file_type.sphinx_ext == DocsYAMLFileType.sphinx_ext:
                data = yml.safe_load(stream)
            else:
                data = stream.read()
        #
        return data

    def _get_schema_definition_files(self):
        """
        get the schema yml files
        """
        self.terms.data = self._read_files_definitions_file(self.terms)
        self.table_definitions.data = self._read_files_definitions_file(
            self.table_definitions
        )
        self.data_types.data = self._read_files_definitions_file(
            self.data_types
        )
        self.schema_template.data = self._read_files_definitions_file(
            self.schema_template
        )
        self.schema_template_long.data = self._read_files_definitions_file(
            self.schema_template_long
        )
        self.schema_template_table.data = self._read_files_definitions_file(
            self.schema_template_table
        )
        self.schema_template_global.data = self._read_files_definitions_file(
            self.schema_template_global
        )
        self.schema_template_global_table.data = (
            self._read_files_definitions_file(self.schema_template_global_table)
        )

    def _database_level_summary_tables(self, database, template):
        """"""
        # create the database csv files
        self.create_file(
            self.global_schema["filename"].replace("database", f"{database}"),
            self.global_schema["header"],
        )
        #
        for _, value in self.database_template.items():
            template = template.replace(value, database)
            database = database.upper()
        #
        self.append_file(
            self.global_schema["filename"].replace(".csv", ".rst"),
            f"\n\n{template}",
        )

    def _create_new_global_schema_files(self):
        """
        clear out and create new schema definitions files

        Creates the 'short_description.txt' and 'long_description.txt'
        files. Also creates a 'schema.csv' with the header lines for
        the table.
        """
        self.create_new_subs_file(self.schema_template.defs)
        self.create_new_subs_file(self.schema_template_long.defs)
        self.create_file(
            self.global_schema["filename"].replace(".csv", ".rst"),
            self.schema_template_global.data,
        )
        #
        for database in self.astrodb.wsi_dbs_metadata:
            self._database_level_summary_tables(
                database, self.schema_template_global_table.data
            )
        #
        f = self._prepare_docs_filepath("", prepend_path=self.rst.pathname)
        if os.path.exists(f):
            shutil.rmtree(f)
        os.makedirs(f)
        #
        f = self._prepare_docs_filepath("", prepend_path=self.csv.pathname)
        if os.path.exists(f):
            shutil.rmtree(f)
        for database in self.astrodb.wsi_dbs_metadata:
            os.makedirs(f"{f}/{database}")
        #

    def loop_through_tables(self):
        """
        for each table in the table definitions, update the schema description
        files, update the schema.csv, build the rst files and build the csv
        files.
        """
        for db in self.astrodb.wsi_dbs_metadata:
            #
            dbsession = LoadDBSession(db=db)
            #
            for table in sorted(dbsession.table_names):
                if table in self.table_definitions.data:
                    table_data = self.table_definitions.data[table]
                    table_data["columns"] = dbsession._dbcolumns.loc[
                        dbsession._dbcolumns["TABLE_NAME"] == table
                    ]
                    self.handle_schema_desc_file(
                        table, table_data, dbsession.database
                    )
                    self.append_global_schema_file(table, dbsession.database)
                    self.create_table_schema_file(
                        table, table_data, dbsession.database
                    )
                else:
                    self.tables_w_no_defs.append([dbsession.database, table])

    def handle_schema_desc_file(self, table_name, table_data, database):
        """
        Append the long/short description definition text files for the
        documentation.

        Args:
            table_name: the current term to handle
            table_data: the values for the current term from the
                table_defintions.yml
        """
        if self.schema_template_long.defs in table_data.keys():
            #
            new = self.create_rst_file(
                table_name, self.schema_template_long.data
            )
            #
            if new:
                #
                self.append_description_files(
                    table_name, table_data, self.schema_template_long.defs
                )
                #
        else:
            new = self.create_rst_file(table_name, self.schema_template.data)
        #
        self.append_table_to_rst_file(
            table_name, self.schema_template_table.data, database
        )
        #
        if new:
            self.append_description_files(
                table_name, table_data, self.schema_template.defs
            )
            self.tables.append(table_name)

    def append_global_schema_file(self, table_name, database):
        """
        Append the global schema csv file for the table

        Args:
            table_name: the current term to handle
        """
        column1 = self.format_sphinx_ref_link(table_name)
        column2 = self.format_sphinx_insert_with_appends(
            table_name, self.schema_template.defs
        )
        #
        new_line = f"{column1},{column2}\n"
        #
        self.append_file(
            self.global_schema["filename"].replace("database", f"{database}"),
            new_line,
        )

    def create_table_schema_file(self, table_name, table_data, database):
        """
        create the table schema files

        Args:
            table_name: the current term to handle
            table_data: the values for the current term from the
                table_defintions.yml
        """
        file_data = "name, type, length, description\n"
        #
        for column in table_data["columns"].iterrows():
            c_name = column[1]["COLUMN_NAME"]
            d_type = column[1]["DATA_TYPE"]
            d_len = self.data_types.data[d_type]["length"]
            if table_name in ("clinical", "extendedclinical"):
                desc = "NA"
            elif c_name in self.terms.data:
                desc = self.terms.data[c_name]["description"]
                if not isinstance(desc, str):
                    if table_name in desc:
                        desc = desc[table_name]
                    else:
                        print(
                            " ".join(
                                (
                                    f"{c_name} for table",
                                    f"{table_name} not defined in terms",
                                )
                            )
                        )
                        desc = "NA"
            else:
                print(f"{c_name} for table {table_name} not defined in terms")
                desc = "NA"
            file_data += f'{c_name}, {d_type}, {d_len}, "{desc}"\n'
        #
        file_parts = self.get_table_schema_output_path(
            table_name, file_type="csv"
        )
        #
        self.create_file(
            file_parts[1],
            file_data,
            prepend_path=f"{file_parts[0]}/{database}",
        )

    def add_global_toc_tree(self):
        """add a hidden toc tree for all tables in the global rst file"""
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
