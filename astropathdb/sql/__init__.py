"""
creates subclasses of sqlalchemy selectable constructs
so that we can create our own default methods. 
"""

import sqlalchemy

ap_filter_spec = "_filter"
ap_filters = {
    "sampleid": "filter on the sampleid",
    "ptype": "filter on the ptype",
}


def _create_dynamic_filter(name):
    #
    def func_filter(sql, id):
        return sql.where(sqlalchemy.column(name) == id)

    setattr(sqlalchemy.Selectable, f"{name}{ap_filter_spec}", func_filter)


def _create_dynamic_filters(ap_filters):
    #
    for key in ap_filters:
        _create_dynamic_filter(key)


_create_dynamic_filters(ap_filters)


def select(sql):
    return sqlalchemy.select(sql)
