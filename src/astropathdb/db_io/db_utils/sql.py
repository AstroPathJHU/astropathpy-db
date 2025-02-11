"""
Creates subclasses of :ref:`sqlalchemy<sqlalchemy:index_toplevel>` constructs.

We do this so that we can use textual expressions in Object Relational
Mapping (ORM) clauses vs always having to use explicit expressions as well
as applying our own default custom filters functions based on the unique
*AstroPath* database schema. See :class:`.SQL` and
:func:`._create_dynamic_filter` for information on these respectively.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Union, Optional, Any

from sqlalchemy import column, Selectable, text, select
from sqlalchemy.sql.expression import Select as ExpressionSelect
from sqlalchemy.orm.decl_api import DeclarativeBase
from sqlalchemy.sql.selectable import Select

from .dbconnect import SciBase
from ...shared._docs import _docstring


AP_FILTER_SPEC = "_filter"


def _parse_dynamic_filter_as_bitwise(
    sql: ExpressionSelect, val: list[Union[str, int]], fname: str, include: bool
):
    """write better docstrings for docstrings sake"""
    if include:
        return sql.where(column(fname, is_literal=True).op("&")(val) == (val))
    return sql.where(column(fname, is_literal=True).op("&")(val) == (0))


def _parse_dynamic_filter_as_list(
    sql: ExpressionSelect,
    val: list[Union[str, int]],
    fname: str,
    include: bool,
    between: bool,
    bitwise: bool,
):
    """write better docstrings for docstrings sake"""
    if bitwise:
        val = sum(val)
        return _parse_dynamic_filter_as_bitwise(sql, val, fname, include)
    if between:
        if len(val) == 2:
            return sql.where(
                column(fname, is_literal=True).between(val[0], val[1])
            )
        raise ValueError("between specified, input should be a list of 2.", val)
    if include:
        return sql.where(column(fname, is_literal=True).in_(val))
    return sql.where(column(fname, is_literal=True).not_in(val))


def _create_dynamic_filter(name: str) -> None:
    """
    Create a dynamic ORM :meth:`~sqlalchemy.sql.expression.Select.filter`.

    To create the default custom filters, we run the function over a list of
    filters defined in the ``__slots__`` of :class:`.APFilters` during import.
    This function adds these custom filters as methods to
    :class:`sqlalchemy.sql.selectable.Select`.

    Thus we can then filter on those columns using
    ``select('*').<func_name>_filter('*')``
    (e.g.``select("*").sampleid_filter(1)``). A list of the filters can be
    found in the documentation for :class:`.APFilters`. The arguments for
    the filters are displayed below.

    ``func_filter`` args:
        - val: A list or string indicating the values for the filter. Passing
          "*" will skip adding any filter.
        - table_name: *(Optional(str))* The table name to query the column
          from. This can be applied when querying from multiple tables and
          must be a string not the ORM object.
        - context: *(Optional(str))* The database context to query the column
          from. Can be used to generate cross database queries and must
          be a string not the ORM object.
        - include: *(Optional(bool))* Should we include or exclude the values
          supplied in the val argument (default: ``True``).
        - between: *Optional(bool))* Should we use a "between" clause or "in"
          clause when passing a list to ``val`` (default: ``False``). Overrides
          ``include``.
        - bitwise: *Optional(Union(bool, str)))* For bitwise operations pass
          a boolean argument for default '&' operations (uses ``include``).
        - kwargs: Sometimes the function can be a used as a dictionary when
          wrapped in other methods (e.g. :meth:`.SQL.add_sql_filters`),
          in this case it is possible to pass the ``val`` argument for the
          filter naming the function name vs 'val' (e.g. ``{'ptype': '1'}``).

    .. warning::

        We only do this for columns in the database we frequently subset on
        so that we don't have to write the explicit clause everytime, which
        simplifies the codebase. Specifically this functionailty is not
        designed for external use, is completely tested at this time
        and is not recommended by :ref:`sqlalchemy<sqlalchemy:index_toplevel>` .

    Args:
        name: The name of the filter to apply. The filter should be a column
            name from a table in the database and will be named
            ``name``\\ _filter.

    .. seealso::

        :class:`.AstroDB`:
            - Implementation of the ORM design itself
        :class:`.AstroSample`:
            - Used in the loading methods
        :meth:`.SQL.add_sql_filters`:
            - Implementation of filters as a dictionary
        :ref:`query_with_sqlalchemy_example`
            - Example use cases.
        :class:`.SQL` & :meth:`.SQL.select`:
            - The custom ``select`` functionality
        :class:`.APFilters`:
            - A list of the filters themselves
    """

    def func_filter(
        sql: ExpressionSelect,
        val: Union[
            str, int, tuple[Union[str, int]], list[Union[str, int]]
        ] = None,
        table_name: Optional[str] = None,
        context: Optional[str] = None,
        include: Optional[bool] = True,
        between: Optional[bool] = False,
        bitwise: Optional[bool] = False,
        operator: Optional[str] = None,
        **kwargs,
    ) -> Select:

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
            return _parse_dynamic_filter_as_list(
                sql, val, fname, include, between, bitwise
            )
        #
        if bitwise:
            return _parse_dynamic_filter_as_bitwise(sql, val, fname, include)
        #
        if operator is not None:
            return sql.where(column(fname, is_literal=True).op(operator)(val))
        #
        if include:
            return sql.where(column(fname, is_literal=True) == val)

        return sql.where(column(fname, is_literal=True) != val)

    setattr(Selectable, f"{name}{AP_FILTER_SPEC}", func_filter)


@dataclass
class APFilters:
    """
    The custom :ref:`sqlalchemy<sqlalchemy:index_toplevel>` filters we apply.

    We apply :func:`._create_dynamic_filter` over the list of filters defined
    in the ``__slots__`` of this class. This way columns that we typically
    subset on can be called as "<filter name>_filter()" vs having to write
    extended explicit clauses every time. This is really done to simplify the
    code base rather than designed for external use.

    They are added to a class so that we can better document them vs using a
    constant ``list``.

    Attributes:
        sampleid: Filter on the sampleid column.
        ptype: Filter on the ptype column.
        exprphenotype: Filter on exprphenotype column.
        px: Filter on px column.
        py: Filter on py column.
        btype: Filter on btype column (0: Nuclei and 1:EntireCell).
        lname: Filter on the annotation layer names.
        tdist: Filter on tumor distance.

    .. seealso::

        :func:`._create_dynamic_filter` for details on the filter arguments.

    """

    __slots__ = (
        "sampleid",
        "ptype",
        "exprphenotype",
        "px",
        "py",
        "btype",
        "lname",
        "tdist",
        "rdist",
        "tdist2",
        "rdist2",
    )


for key in APFilters.__slots__:
    _create_dynamic_filter(key)


@_docstring.interpd
class SQL(SciBase):
    """
    An SQL base class that wraps :func:`~sqlalchemy.sql.expression.select`.

    We do this so that we can use textual expressions in Object Relational
    Mapping (ORM) clauses vs always having to use explicit expressions as well
    as applying our own default custom filters functions based on the unique
    *AstroPath* database schema.

    To allow for the textual ORM clauses the :class:`.AstroDB` inherits from
    the :class:`.SQL`, which wraps :func:`~sqlalchemy.sql.expression.select`
    to lookup the ORM attributes in the respective objects. Thus when writing
    a ``select`` statement using ORM you can use
    ``obj.select(*columns, table_name=table_name, context=context)``.

    See :func:`~sqlalchemy.sql.expression.select` for additional details on the
    function itself and :class:`.AstroDB` for more information related to the
    design of the ORM generated when an instance of the class is created.

    To create the default custom filters, we run the function
    :func:`._create_dynamic_filter` over a list of filters during import.
    See the :func:`._create_dynamic_filter` documentation for details on those
    filters and :class:`.APFilters` for a list of the filters.

    Args:
        %(SciBase:args)s
        **kwargs: Keyword arguments for :class:`.SciBase`.

    .. seealso::

        :class:`.AstroDB`:
            - Implementation of the ORM design itself.
        :ref:`query_with_sqlalchemy_example`
            - Example use cases.
        :func:`._create_dynamic_filter`:
            - The custom filter implementation provided as an extension.
        :class:`.APFilters`:
            - A list of the custom filters themselves.
    """

    def select(
        self,
        *columns,
        table_name: Optional[Union[str, DeclarativeBase]] = None,
        context: Optional[Union[str, DeclarativeBase]] = None,
    ) -> ExpressionSelect:
        """
        Custom wrapper for :func:`~sqlalchemy.sql.expression.select`.

        We do this so that we can use text expressions in Object Relational
        Mapping (ORM) clauses vs always having to use explicit expressions.

        If :ref:`sqlalchemy<sqlalchemy:index_toplevel>` constructs are passed
        as the initial arguments, it returns the
        :ref:`sqlalchemy<sqlalchemy:index_toplevel>`
        :func:`~sqlalchemy.sql.expression.select`  as normal.

        Optionally, you can provide a list of ``columns``, a ``table_name``,
        and/or a ``context`` as strings and the method will perform an
        attribute lookup on the instance of the class to find the corresponding
        ORM contructs.
        Thus when writing a :meth:`.SQL.select` statement the ORM
        :func:`~sqlalchemy.sql.expression.select` for the
        ``sampleid`` and ``cellid`` columns from the :ref:`celltag_schema`
        can be built with
        ``obj.select('sampleid', 'cellid', table_name = 'celltag')``. This
        may become simpler for longer queries than the fully qualified
        version\\:
        ``obj.select(obj.wsi01.celltag.sampleid, obj.wsi01.celltag.cellid)``.

        Warning:

            If the attribute for the ``context`` does not exist
            this will return an attribute not found error.

        Args:
            *columns: Positional arguments are interpretted list of columns to
                be selected in the database (e.g. ``'sampleid', 'ptype'``) or a
                declarative base object for a table (e.g.
                ``obj.wsi01.celltag.sampleid, obj.wsi01.celltag.cellid``).
            table_name: The table name to query as either the mapping object
                (e.g. ``table_name=obj.wsi01.celltag``) or as text
                (e.g. ``table_name='celltag'``).
            context: The database context to query as either the mapping object
                (e.g. ``context=obj.wsi01``) or as text
                (e.g. ``context='wsi01'``) (defaults to
                :attr:`~.SciBase.database` attribute of the object).

        .. seealso::

            :func:`sqlalchemy.sql.expression.select`:
                - For the :ref:`sqlalchemy<sqlalchemy:index_toplevel>`
                  ``select`` documentation.
            :meth:`~.SQL._get_context` and :meth:`~.SQL.get_table`:
                - Methods used for the lookup.
            :func:`._create_dynamic_filter`:
                - The custom filter implementation provided as an extension.
            :class:`.APFilters`:
                - A list of the custom filters themselves.
        """
        this_table = self.get_table(context=context, table_name=table_name)
        #
        if len(columns) == 0:
            if this_table is None:
                raise ValueError("Either args or table_name must be provided")
            return select(this_table)
        #
        # if isinstance(columns[0], str):
        this_columns = self._get_columns(*columns, this_table=this_table)
        if this_table is not None:
            return select(*this_columns).select_from(this_table)
        return select(*this_columns)
        #
        # if this_table is not None:
        #    return select(*this_columns).select_from(this_table)
        # return select(*columns)

    def _get_context(
        self,
        context: Optional[Union[str, DeclarativeBase]] = None,
    ):
        """
        Get the database context to create the query.

        Args:
            context: The database context to query as either the mapping object
                (e.g. ``context=obj.wsi01``) or as text
                (e.g. ``context='wsi01'``) (defaults to
                :attr:`~.SciBase.database` attribute of the object).

        Returns:
            Returns the context attribute itself.

        .. seealso:

            :meth:`~.SQL.select` and :meth:`~.SQL.get_table`:
                - Basic implementation of the lookup
        """
        if context is None:
            return getattr(self, self.database)
        if isinstance(context, str):
            return getattr(self, context)
        return context

    def get_table(
        self,
        context: Optional[Union[str, DeclarativeBase]] = None,
        table_name: Optional[Union[str, DeclarativeBase]] = None,
    ) -> DeclarativeBase:
        """
        If a table name is passed this will get that ORM attribute.

        Will include the context using :meth:`~.SQL._get_context` for
        a lookup. If the context is not provided we use the
        :attr:`~.SciBase.database` attribute of the object.

        Args:
            table_name: The table name to query as either the mapping object
                (e.g. ``table_name=obj.wsi01.celltag``) or as text
                (e.g. ``table_name='celltag'``). If a string is passed the
                ORM object is looked up in the class.
            context: The database context to query as either the mapping object
                (e.g. ``context=obj.wsi01``) or as text
                (e.g. ``context='wsi01'``). If a string is passed the
                ORM object is looked up in the class. (defaults to
                :attr:`~.SciBase.database` attribute of the object).

        Returns:
            Returns the table attribute itself with the context.

        .. seealso:

            :meth:`~.SQL.select` and :meth:`~.SQL._get_context`:
                - Basic implementation of the lookup
        """
        if table_name is None:
            return None
        if isinstance(table_name, str):
            this_context = self._get_context(context)
            return getattr(this_context, table_name)
        return table_name

    @staticmethod
    def _get_columns(
        *columns,
        this_table: Optional[Union[str, DeclarativeBase]] = None,
    ) -> list:
        """
        Get the database columns from string inputs to create the query.

        Args:
            *columns: The columns to query.
            this_table: The database table to query as a string
                (defaults to ``None``).

        Returns:
            A list of columns to query either as
            :class:`~sqlalchemy.sql.expression.TextClause` objects or, if the
            ``this_table`` argument is defined, as the ORM attributes.

        .. seealso:

            :meth:`~.SQL.select`:
                - Basic implementation of the lookup
        """
        column_collection = []
        for current_column in columns:
            if not isinstance(current_column, str):
                column_collection.append(current_column)
            elif "as" not in current_column and this_table is not None:
                column_collection.append(getattr(this_table, current_column))
            else:
                column_collection.append(text(current_column))
        return column_collection

    @staticmethod
    def _default_between(filter_name: str, func_filter: dict) -> dict:
        """
        For some queries the default should be a between.

        Args:
            filter_name: The name of the filter
            func_filter: The filter argument mapping

        Returns:
            dict: A modified filter, setting default 'between' to ``True``
        """
        #
        if isinstance(func_filter, (MappingProxyType, dict)):
            func_filter = dict(func_filter)
        else:
            func_filter = {"val": func_filter}
        #
        val = func_filter.get(filter_name, "val")
        #
        if isinstance(val, (list, tuple)):
            func_filter.setdefault("between", True)
        return func_filter

    @staticmethod
    def add_sql_filters(construct: Select, **filter_mappings):
        """
        Using mappings add our custom filters to a ``Select`` construct.

        We extend the :class:`~sqlalchemy.sql.expression.Select` adding
        keyword arguments as filter mappings, where the argument name is one
        of the filters in :class:`.APFilters` and the value is a mapping of
        argument\\:value pairs for the filter generated by
        :func:`._create_dynamic_filter`.

        For example, to filter on the current :attr:`~.AstroSample.sampleid` we
        can add ``sampleid = {'sampleid':self.sampleid}``. By default this is
        already done for us in some methods, to remove the filter we can pass
        the keyword argument ``sampleid = {'sampleid':'*'}``, where '*' is a
        special value we use to specify all values (as denoted in the
        :func:`._create_dynamic_filter` documentation).

        Note:
            When default filters are denoted by query and loading methods
            they typically implement those defaults with this method.

        Args:
            construct: The sqlalchemy contruct to add the filter to. Must have
                been derived from :meth:`.SQL.select`.
            **filter_mappings: The argument name is the name of a filter
                in the :class:`.APFilters` and the value is a mapping of
                argument\\:value pairs for the filter generated by
                :func:`._create_dynamic_filter`. See above for an example.

        .. seealso::

            :func:`._create_dynamic_filter`:
                - Additional details on the mapping arguments and logic
            :meth:`~.SQL.load_query_init`
                - Additional details on implementation
        """
        for filter_id, filter_args in filter_mappings.items():
            if filter_args is None:
                continue
            if not isinstance(filter_args, dict):
                filter_args = {"val": filter_args}
            # filter_args = dict(filter_args)
            construct = getattr(construct, f"{filter_id}{AP_FILTER_SPEC}")(
                **filter_args
            )
        #
        return construct

    def load_query_init(
        self,
        *columns,
        table_name: Optional[Union[str, DeclarativeBase]] = None,
        top_n: Optional[int] = None,
        where: Optional[Any] = None,
        sql: Optional[Union[str, Select]] = None,
        **kwargs,
    ) -> Union[str, Select]:
        """
        The basic initialization for load_<element>_queries.

        If ``sql`` is not empty, will return the query. Otherwise it will use
        our custom :meth:`.SQL.select` to generate a
        :class:`~sqlalchemy.sql.expression.Select` construct using the
        positional arguments as ``columns`` and applying the ``table_name``,
        ``where``, and ``top_n`` arguments when applicable. We always add the
        :attr:`~.AstroSample.sampleid` to the list of columns to query.

        We then extend the :class:`~sqlalchemy.sql.expression.Select` adding
        any other keyword arguments as filter mappings using
        :meth:`~.SQL.add_sql_filters`.

        Note:
            When default filters are denoted by query and loading methods
            they typically implement those defaults with the
            :meth:`~.SQL.add_sql_filters` method.

        Args:
            *columns: Positional arguments are interpretted list of columns to
                be selected in the database (e.g. ('sampleid', 'ptype')) or a
                declarative base object for a table (e.g. obj.wsi01.celltag).
                The latter would return all columns in the provided table.
                By default the "sampleid" column is always added.
            table_name: The table name to query as either the mapping object
                (e.g. ``table_name=obj.wsi01.celltag``) or as text
                (e.g. ``table_name='celltag'``).
            where: Provide a custom 'where' clause to filter the table. This
                is passed to :meth:`~sqlalchemy.sql.expression.Select.where`
                and should be a
                :data:`~sqlalchemy.sql.expression.ColumnExpressionArgument`.
            top_n: If applied will only return the top n rows and is applied
                using :meth:`~sqlalchemy.sql.expression.Select.limit` from
                ``sqlalchemy``.
            sql: Provide a custom sql query for the element instead of using the
                default filters options, supersedes and skips all other input
                arguments.
            **kwargs: Keyword arguments passed to
                :meth:`~.SQL.add_sql_filters`
                (Defaults to ``sampleid = {'sampleid':self.sampleid}``).

        .. seealso::

            Implementation examples:
                - :meth:`~.AstroSample.load_astrosample_data`
            :meth:`~.SQL.add_sql_filters`:
                - For the dictionary implementation of custom filters.

        Returns:
            If ``sql`` is provided will return a string, otherwise
            we return the updated :class:`~sqlalchemy.sql.expression.Select`
            contruct.
        """
        if sql is not None:
            return sql
        #
        q = self.select(*columns, table_name=table_name)
        #
        if where is not None:
            q = q.where(where)
        #
        if top_n is not None:
            q = q.limit(top_n)
        #
        return self.add_sql_filters(q, **kwargs)
