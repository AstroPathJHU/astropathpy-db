"""
creates subclasses of sqlalchemy selectable constructs
so that we can create our own default methods.
"""

from typing import Union, Optional

import sqlalchemy

from .sciserver import SciBase

AP_FILTER_SPEC = "_filter"
AP_FILTERS = {
    "sampleid": "Filter on the sampleid column.",
    "ptype": "Filter on the ptype column.",
    "exprphenotype": "Filter on exprphenotype column.",
    "px": "Filter on px column.",
    "py": "Filter on py column.",
    "btype": "Filter on btype column (0: Nuclei and 1:EntireCell).",
    "lname": "Filter on the annotation layer names.",
}


def _create_dynamic_filter(name: str) -> None:
    """
    Create a dynamic filter that can be used as an sqlalchemy generic filter.

    The custom filters essentially wrap a 'where' clause and provide logic to
    generate the clause from simplified input values. For example, instead of
    ``select(obj.wsi01.celltag).where(obj.wsi01.sampleid == 1)`` we can write
    ``obj.select(obj.wsi01.celltag).sampleid_filter(1)``. Moreover, we can also
    pass a list or tuple to filter a list of samples as
    ``obj.select(obj.wsi01.celltag).sampleid_filter((1,2))`` and if we want all
    samples except those samples we can write
    ``obj.select(obj.wsi01.celltag).sampleid_filter((1,2), include=False)``.
    This is primarily helpful to avoid repeating logic that checks for these
    conditions across the API.  Values to filter can either be supplied to the
    'val' arg or to a filter name arg (e.g. for the sampleid filter add
    sampleid = 1 or val = 1, do not add both).

    See :func:`._create_dynamic_filters` for a list of existing filters.

    ``func_filter`` args:
        - val: A list or string indicating the values for the filter. Passing
          "*" will skip adding any filter.
        - table_name (Optional(str)): The table name to query the column from.
          This can be applied when querying from multiple tables.
        - context (Optional(str)): The database context to query the column
          from. Can be used to generate cross database queries.
        - include (Optional(bool)): Should we include or exclude the values
          supplied in the val argument (default: ``True``).

    Args:
        name: The name of the filter to apply. The filter will be named
            ``name`` _filter.
    """

    #
    def func_filter(
        sql,
        val: Union[
            str, int, tuple[Union[str, int]], list[Union[str, int]]
        ] = None,
        table_name: Optional[str] = None,
        context: Optional[str] = None,
        include: Optional[bool] = True,
        between: Optional[bool] = False,
        **kwargs,
    ) -> sqlalchemy.sql.selectable.Select:

        fname = name
        #
        if fname in kwargs and val is not None:
            raise ValueError(
                f"Only one of 'val' or '{fname}' should be passed not both"
            )
        #
        val = kwargs.get(fname, val)
        #
        if val == "*" or val is None:
            return sql
        #
        if table_name is not None:
            fname = f"{table_name}.{fname}"
            if context is not None:
                fname = f"{context}.{fname}"
        #
        if isinstance(val, tuple):
            val = list(val)
        #
        if isinstance(val, list):
            if between:
                if len(val) == 2:
                    return sql.where(
                        sqlalchemy.column(fname, is_literal=True).between(
                            val[0], val[1]
                        )
                    )
                raise ValueError(
                    "between specified, input should be a list of 2.", val
                )
            if include:
                return sql.where(
                    sqlalchemy.column(fname, is_literal=True).in_(val)
                )
            return sql.where(
                sqlalchemy.column(fname, is_literal=True).not_in(val)
            )
        #
        if include:
            return sql.where(sqlalchemy.column(fname, is_literal=True) == val)

        return sql.where(sqlalchemy.column(fname, is_literal=True) != val)

    setattr(sqlalchemy.Selectable, f"{name}{AP_FILTER_SPEC}", func_filter)


def _create_dynamic_filters(filters: dict) -> None:
    """
    Create the list of dynamic filters for the list of names in AP_FILTERS.

    Current filters exist for the:
        - sampleid_filter
        - exprphenotype_filter
        - ptype_filter

    See the documentation in :func:`._create_dynamic_filter` for details on
    how to use the filters.

    Todo:
        Figure out how to automatically generate the documentation for the
        dynamic filters list.

    Args:
        filters: List of filter names to generate. Names should indicate columns
            in the database to apply the filters to. The filters will be
            appended with '_filter'. (Ex: 'ptype' will generate the filter
            'ptype_filter()').
    """
    for key in filters:
        _create_dynamic_filter(key)


_create_dynamic_filters(AP_FILTERS)


class SQL(SciBase):
    """
    An SQL base class for creating select statements.

    The class is designed to agument the sqlalchmey package so that we can
    pass our own database filters to it. This class is inherited by
    :class:`~.AstroDB` and needs to be built from that class so that
    internal functionality will proper. If it is not built from that
    class all inputs to the methods must be literal sqlalchemy constructs.
    """

    def select(
        self,
        *args,
        table_name: Optional[
            Union[str, sqlalchemy.orm.decl_api.DeclarativeBase]
        ] = None,
        context: Optional[
            Union[str, sqlalchemy.orm.decl_api.DeclarativeBase]
        ] = None,
    ):
        """
        Wrapper for sqlalchemy select. Used so that we can add our own filters.

        Eventually we will expand this to include other sqlalchemy
        functionality. If sqlalchmeny constructs are passed as the initial
        arguments, it just runs sqlalchemy.select as normal. Optionally,
        you can provide a list of strings and a table_name, and context as
        strings or as sql alchemy constructs.

        Args:
            args: A list of columns to be selected in the database
                (ex: ('sampleid', 'ptype')) or a declarative base
                object for a table (ex: obj.wsi01.celltag). The
                latter will return all columns in the provided table.
            table_name: The table name to query
        """
        this_table = self._get_table(context=context, table_name=table_name)
        #
        if len(args) == 0:
            if this_table is None:
                raise ValueError("Either args or table_name must be provided")
            return sqlalchemy.select(this_table)
        #
        if isinstance(args[0], str):
            this_columns = self._get_columns(*args, this_table=this_table)
            return sqlalchemy.select(*this_columns)
        #
        return sqlalchemy.select(*args)

    def _get_context(
        self,
        context: Optional[
            Union[str, sqlalchemy.orm.decl_api.DeclarativeBase]
        ] = None,
    ):
        """
        Get the database context to create the query.

        Args:
            context: The database context to query, either passed as a
                string or as the attribute itself. If the string is
                passed it will lookup the attribute. (ex: 'wsi01')

        Returns:
            Returns the context attribute itself.
        """
        if context is None:
            return getattr(self, self.database)
        if isinstance(context, str):
            return getattr(self, context)
        return context

    def _get_table(
        self,
        context: Optional[
            Union[str, sqlalchemy.orm.decl_api.DeclarativeBase]
        ] = None,
        table_name: Optional[
            Union[str, sqlalchemy.orm.decl_api.DeclarativeBase]
        ] = None,
    ):
        """
        If a table name is passed this will get that attribute.

        Args:
            context: The database context to query, either passed as a
                string or as the attribute itself. If the string is
                passed it will lookup the attribute. (ex: 'wsi01')
            table_name: The table name to query, either passed as a string
                or as the attribute itself. If the string is passed
                it will lookup the attribute. (ex. 'celltag')

        Returns:
            Returns the table attribute itself.
        """
        if table_name is None:
            return None
        if isinstance(table_name, str):
            this_context = self._get_context(context)
            return getattr(this_context, table_name)
        return table_name

    @staticmethod
    def _get_columns(
        *args,
        this_table: Optional[
            Union[str, sqlalchemy.orm.decl_api.DeclarativeBase]
        ] = None,
    ):
        """
        Get the database columns from a string inputs to create the query
        """
        column_collection = []
        if this_table is not None:
            for column in args:
                column_collection.append(getattr(this_table, column))
            return column_collection
        for column in args:
            column_collection.append(sqlalchemy.text(column))
        return column_collection

    @staticmethod
    def _default_between(filter_name, func_filter):
        """
        For some queries the default should be a between.
        """
        if "between" in func_filter:
            return func_filter
        if filter_name in func_filter and isinstance(
            func_filter[filter_name], (list, tuple)
        ):
            func_filter["between"] = True
        if "val" in func_filter and isinstance(
            func_filter["val"], (list, tuple)
        ):
            func_filter["between"] = True
        return func_filter
