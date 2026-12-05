"""build the database schema pages from the snapshot of the database columns."""

# pylint: skip-file

import pathlib

from sphinx.application import Sphinx

from astropathdb.shared._docs._build_database_schema import BuildDocsSchema


def build_database_schema(sphinx: Sphinx) -> None:
    """Write the schema pages into the source folder before Sphinx reads it."""
    BuildDocsSchema(pathlib.Path(sphinx.srcdir) / "database_schema")


def setup(sphinx: Sphinx):
    """Sphinx extension setup."""
    sphinx.connect("builder-inited", build_database_schema)

    return {"parallel_read_safe": True, "parallel_write_safe": True}
