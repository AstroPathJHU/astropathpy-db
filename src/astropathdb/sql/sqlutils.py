"""
creates subclasses of sqlalchemy selectable constructs
so that we can create our own default methods.
"""

from dataclasses import dataclass
import sqlalchemy

from ..scitools.sciserverutils import SciBase

AP_FILTER_SPEC = "_filter"
AP_FILTERS = {
    "sampleid": "filter on the sampleid",
    "ptype": "filter on the ptype",
}


def _create_dynamic_filter(name):
    """
    create a dynamic filter that can be used as an sqlalchemy
    generic filter

    Args:
        name: the name of the filter to apply
    """

    #
    def func_filter(sql, val, table_name=None, context=None, include=True):
        fname = name
        if table_name is not None:
            fname = f"{table_name}.{fname}"
            if context is not None:
                fname = f"{context}.{fname}"
        if isinstance(val, tuple):
            val = list(val)
        if isinstance(val, list):
            if include:
                return sql.where(
                    sqlalchemy.column(fname, is_literal=True).in_(val)
                )
            return sql.where(
                sqlalchemy.column(fname, is_literal=True).not_in(val)
            )
        if include:
            return sql.where(sqlalchemy.column(fname, is_literal=True) == val)

        return sql.where(sqlalchemy.column(fname, is_literal=True) != val)

    setattr(sqlalchemy.Selectable, f"{name}{AP_FILTER_SPEC}", func_filter)


def _create_dynamic_filters(filters):
    """
    create a dynamic filters for the list of names
    in the AP_FILTERS

    Args:
        filters: list of filters
    """
    for key in filters:
        _create_dynamic_filter(key)


_create_dynamic_filters(AP_FILTERS)


@dataclass
class CellTypeFilter:
    """
    a cell type filter

    Args:
        val: the value to filter on
        table_name: the table name to filter on
        context: the database to filter on
        include: whether to include the defined phenotype or not
        unique: used for the expr bit filter to include only unqiue entries
    """

    val: int = None
    phenotype: str = None
    table_name: str = None
    context: str = None
    include: bool = True
    unique: bool = True


class SQL(SciBase):
    """
    An SQL base class for creating select statements
    """

    def select(self, *args, table_name=None, context=None):
        """
        wrapper for sqlalchemy select so that we can add our own
        AstroPath filters. Eventually we will expand this to include
        other sqlalchemy functionality.
        """
        if isinstance(args[0], str):
            this_table = self.get_table(context=context, table_name=table_name)
            this_columns = self.get_columns(*args, this_table=this_table)
            return sqlalchemy.select(*this_columns)

        return sqlalchemy.select(*args)

    def get_context(self, context=None):
        """
        get the database context to create the query
        """
        if context is None:
            return getattr(self, self.database)
        if isinstance(context, str):
            return getattr(self, context)
        return context

    def get_table(self, context=None, table_name=None):
        """
        get the database table from a string to create the query
        """
        if table_name is None:
            return None
        if isinstance(table_name, str):
            this_context = self.get_context(context)
            return getattr(this_context, table_name)
        return table_name

    @staticmethod
    def get_columns(*args, this_table=None):
        """
        get the database columns from a string inputs to create the query
        """
        column_collection = []
        if this_table is not None:
            for column in args:
                column_collection.append(getattr(this_table, column))
            return column_collection
        for column in args:
            column_collection.append(sqlalchemy.text(column))
        return column_collection

    def cell_type_filters(
        self,
        sql_stmt,
        ptype_filter=CellTypeFilter(),
        expr_filter=CellTypeFilter(),
        **_,
    ):
        """
        add cell type filters
        """
        if ptype_filter.val is not None:
            sql_stmt = sql_stmt.ptype_filter(
                ptype_filter.val,
                ptype_filter.table_name,
                ptype_filter.context,
                ptype_filter.include,
            )
        if expr_filter.val is not None:
            sql_stmt = sql_stmt.expr_filter(
                expr_filter.val,
                expr_filter.table_name,
                expr_filter.context,
                expr_filter.include,
                expr_filter.unique,
            )
        return sql_stmt
