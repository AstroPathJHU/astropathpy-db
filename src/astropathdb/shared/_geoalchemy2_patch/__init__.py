# pylint: skip-file
"""contains neccessary methods for mssql dialect in geoalchemy2

All of the code in this sub package is a patch to the geoalchemy2 library
to support MSSQL dialect and most of the code is copied from
geoalchemy2.admin and geoalchemy2.types modules then modified for MSSQL.
"""

from sqlalchemy.ext.compiler import compiles

import geoalchemy2
from . import types_dialect_mssql
from . import admin_dialect_mssql


def select_dialect_types(dialect_name):
    """Select the dialect from its name."""
    known_dialects = {
        "geopackage": geoalchemy2.types.dialects.geopackage,
        "mysql": geoalchemy2.types.dialects.mysql,
        "mariadb": geoalchemy2.types.dialects.mariadb,
        "postgresql": geoalchemy2.types.dialects.postgresql,
        "sqlite": geoalchemy2.types.dialects.sqlite,
        "mssql": types_dialect_mssql,
    }
    return known_dialects.get(dialect_name, geoalchemy2.types.dialects.common)


def select_dialect_admin(dialect_name):
    """Select the dialect from its name."""
    known_dialects = {
        "geopackage": geoalchemy2.admin.dialects.geopackage,
        "mysql": geoalchemy2.admin.dialects.mysql,
        "mariadb": geoalchemy2.admin.dialects.mysql,
        "postgresql": geoalchemy2.admin.dialects.postgresql,
        "sqlite": geoalchemy2.admin.dialects.sqlite,
        "mssql": admin_dialect_mssql,
    }
    return known_dialects.get(dialect_name, geoalchemy2.admin.dialects.common)


@compiles(geoalchemy2.types._GISType, "mssql")
def get_col_spec_mssql(self, compiler, *args, **kwargs):
    """
    Get the column specification for MSSQL dialect.
    """
    spec = "geometry"

    type_expression = kwargs.get("type_expression", None)
    if type_expression is None or type_expression.computed is None:
        if not self.nullable or self.spatial_index:
            spec += " NOT"
        # if self.srid > 0 and compiler.dialect.name != "mariadb":
        #    spec += " SRID %d" % self.srid
    return spec
