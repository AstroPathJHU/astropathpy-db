"""
This module was designed to build the csv and rst files for the database
schema documentation
"""

from dataclasses import dataclass
import os
import yaml as yml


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
        return f":ref:`{term.capitalize()}<{term} schema>`"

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

    def __init__(self, schema_path="./docs/source/database_schema"):
        """
        build the schema docs
        """
        # paths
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
            "filename": "schema.csv",
            "header": "Table Name, Description \n",
        }
        self.template = {"lower": "template", "upper": "TEMPLATE"}

    def prepare_filepath(self, filename, ext=None, prepend_path=None):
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

    def read_files(self, filename, ext=None, prepend_path=None):
        """
        read a regular file from the defs path

        Args:
            filename: the file to read
        """
        filename = self.prepare_filepath(
            filename, prepend_path=prepend_path, ext=ext
        )
        #
        with open(filename, "r", encoding="utf-8") as stream:
            if ext == DocsYAMLFileType.sphinx_ext:
                data = yml.safe_load(stream)
            else:
                data = stream.read()
        #
        return data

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
        filename = self.prepare_filepath(filename, ext, prepend_path)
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
        filename = self.prepare_filepath(filename, ext, prepend_path)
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
        build and write the rst schema files and append the long/short
        description definition text files for the documentation.
        """
        #
        file_parts = self.get_table_schema_output_path(table_name)
        #
        # build and write the rst files
        #
        for _, value in self.template.items():
            template = template.replace(value, table_name)
            table_name = table_name.capitalize()
        #
        self.create_file(file_parts[1], template, prepend_path=file_parts[0])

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
    """

    def __init__(self, *args, dont_run=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not dont_run:
            self.build_schema()

    def build_schema(self):
        """
        build all schema tables
        """
        self.get_files()
        self.create_new_global_schema_files()
        self.create_terms_file()
        self.loop_through_tables()

    def read_files_docs_file(self, file_type):
        """
        read the files provided by the input file type

        Args:
            file_type: a file type defined by BuildDocs
        """
        return self.read_files(
            file_type.filename,
            ext=file_type.sphinx_ext,
            prepend_path=file_type.pathname,
        )

    def get_files(self):
        """
        get the schema yml files
        """
        self.terms.data = self.read_files_docs_file(self.terms)
        self.table_definitions.data = self.read_files_docs_file(
            self.table_definitions
        )
        self.data_types.data = self.read_files_docs_file(self.data_types)
        self.schema_template.data = self.read_files_docs_file(
            self.schema_template
        )
        self.schema_template_long.data = self.read_files_docs_file(
            self.schema_template_long
        )

    def create_new_global_schema_files(self):
        """
        clear out and create new schema short and long description files, same
        with the schema.csv
        """
        self.create_new_subs_file(self.schema_template.defs)
        self.create_new_subs_file(self.schema_template_long.defs)
        self.create_file(
            self.global_schema["filename"], self.global_schema["header"]
        )
        #

    def create_terms_file(self):
        """
        create the terms.txt file for the substitutions
        """
        terms_data = ""
        #
        for term in self.terms.data:
            terms_data += self.create_term_lines(term)
        #
        self.create_new_subs_file(self.terms.filename, terms_data)

    def parse_yml_term(self, term):
        """
        parse a yml term from the dictionary and return it as an array

        Args:
            term: the term to parse
        """
        name = self.terms.data[term]["name"]
        description = self.terms.data[term]["description"]
        #
        dtype = self.terms.data[term]["dtype"]
        #
        ttype = self.data_types.data[dtype]["type"]
        length = self.data_types.data[dtype]["length"]
        #
        return name, description, ttype, length

    def create_term_lines(self, term):
        """
        parse a yml term from the dictionary and return it as an array

        Args:
            term: the term to parse
        """
        name, description, ttype, length = self.parse_yml_term(term)
        #
        new_lines = (
            self.format_sphinx_replace(f"{term}_name", name)
            + self.format_sphinx_replace(f"{term}_type", ttype)
            + self.format_sphinx_replace(f"{term}_length", length)
            + self.format_sphinx_replace(f"{term}_description", description)
            + "\n"
        )
        #
        return new_lines

    def loop_through_tables(self):
        """
        for each table in the table definitions, update the schema description
        files, update the schema.csv, build the rst files and build the csv
        files.
        """
        for table in self.table_definitions.data:
            table_data = self.table_definitions.data[table]
            self.handle_schema_desc_file(table, table_data)
            self.append_global_schema_file(table)
            self.create_table_schema_file(table, table_data)

    def handle_schema_desc_file(self, table_name, table_data):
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
            self.create_rst_file(table_name, self.schema_template_long.data)
            #
            self.append_description_files(
                table_name, table_data, self.schema_template_long.defs
            )
            #
        else:
            self.create_rst_file(table_name, self.schema_template.data)
        #
        self.append_description_files(
            table_name, table_data, self.schema_template.defs
        )

    def append_global_schema_file(self, table_name):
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
        self.append_file(self.global_schema["filename"], new_line)

    def create_table_schema_file(self, table_name, table_data):
        """
        create the table schema files

        Args:
            table_name: the current term to handle
            table_data: the values for the current term from the
                table_defintions.yml
        """
        file_data = f"{self.create_table_line('table')}\n"
        #
        for column in table_data["columns"]:
            file_data += f"{self.create_table_line(column)}\n"
        #
        file_parts = self.get_table_schema_output_path(
            table_name, file_type="csv"
        )
        #
        self.create_file(file_parts[1], file_data, prepend_path=file_parts[0])
