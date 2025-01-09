"""contains neccessary methods for mssql dialect in geoalchemy2"""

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
