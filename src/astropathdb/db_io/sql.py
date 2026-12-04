"""Creates subclasses of :ref:`sqlalchemy<sqlalchemy:index_toplevel>` constructs.

We do this so that we can use textual expressions in Object Relational
Mapping (ORM) clauses vs always having to use explicit expressions as well
as applying our own default custom filters functions based on the unique
*AstroPath* database schema. See :class:`.SQL` and
:func:`._create_dynamic_filter` for information on these respectively.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from sqlalchemy import Selectable, column, select, text
from sqlalchemy.orm.decl_api import DeclarativeBase
from sqlalchemy.sql.expression import Select as ExpressionSelect
from sqlalchemy.sql.selectable import Select

from astropathdb.logging.exceptions import DatabaseNotValidError
from astropathdb.shared._constants import APDBWSICONST
from astropathdb.shared._docs import _docstring

from .dbconnect import SciBase

AP_FILTER_SPEC = "_filter"

# the registered database names by lower case name, for ``canonical_database_name``
_DATABASES_BY_LOWER_NAME = {
    name.lower(): name
    for name in (*APDBWSICONST.PUBLIC_DATABASES, *APDBWSICONST.WSI_DATABASES)
}


def canonical_database_name(database: str) -> str:
    """Resolve a database name to the spelling it is registered under.

    The names are compared without regard to letter case, so ``'APMIFWSI001_dr2'`` is
    ``'apmifwsi001_DR2'`` and ``'WSI01'`` is ``'wsi01'``. The registered spelling is the
    name of the ``CasJobs`` context and of the ORM attribute of the database.

    Args:
        database: A public database (see :attr:`~.APDBWSICONST.PUBLIC_DATABASES`) or a
            private ``wsiXX`` database (see :attr:`~.APDBWSICONST.WSI_DATABASES`).

    Returns:
        The registered name of the database.

    Raises:
        DatabaseNotValidError: ``database`` is in neither registry.
    """
    try:
        return _DATABASES_BY_LOWER_NAME[database.lower()]
    except (AttributeError, KeyError) as err:
        raise DatabaseNotValidError(database) from err


def _parse_dynamic_filter_as_bitwise(
    sql: ExpressionSelect, val: list[str | int], fname: str, *, include: bool
) -> ExpressionSelect:
    """Write better docstrings for docstrings sake."""
    if include:
        return sql.where(column(fname, is_literal=True).op("&")(val) == (val))
    return sql.where(column(fname, is_literal=True).op("&")(val) == (0))


def _parse_dynamic_filter_as_list(
    sql: ExpressionSelect,
    val: list[str | int],
    fname: str,
    *,
    include: bool,
    between: bool,
    bitwise: bool,
) -> ExpressionSelect:
    """Write better docstrings for docstrings sake."""
    if bitwise:
        val = sum(val)
        return _parse_dynamic_filter_as_bitwise(sql, val, fname, include=include)
    if between:
        if len(val) == 2:  # noqa: PLR2004
            return sql.where(column(fname, is_literal=True).between(val[0], val[1]))
        msg = "between specified, input should be a list of 2."
        raise ValueError(msg, val)
    if include:
        return sql.where(column(fname, is_literal=True).in_(val))
    return sql.where(column(fname, is_literal=True).not_in(val))


@_docstring.interpd
def _create_dynamic_filter(name: str) -> None:
    """
    Create a dynamic ORM :meth:`~sqlalchemy.sql.expression.Select.filter`.

    To create the default custom filters, we run the function over a list of
    filters defined in the ``__slots__`` of :class:`.APFilters` during import.
    This function adds these custom filters as methods to
    :class:`sqlalchemy.sql.selectable.Select`.

    Thus we can then filter on those columns using
    ``select('*').<func_name>_filter('*')``
    (e.g.``select("*").sampleid_filter(1)``\\). A list of the filters can be
    found in the documentation for :class:`.APFilters`. The arguments for
    the filters are displayed below.

    %{filter_args_note}s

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
        val: str | int | tuple[str | int] | list[str | int] | None = None,
        table_name: str | None = None,
        context: str | None = None,
        *,
        include: bool = True,
        between: bool | None = False,
        bitwise: bool | None = False,
        operator: str | None = None,
        **kwargs,
    ) -> Select:

        fname = name
        #
        if fname in kwargs and val is not None:
            msg = f"Only one of 'val' or '{fname}' should be passed not both"
            raise ValueError(msg)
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
                sql, val, fname, include=include, between=between, bitwise=bitwise
            )
        #
        if bitwise:
            return _parse_dynamic_filter_as_bitwise(sql, val, fname, include=include)
        #
        if operator is not None:
            return sql.where(column(fname, is_literal=True).op(operator)(val))
        #
        if include:
            return sql.where(column(fname, is_literal=True) == val)

        return sql.where(column(fname, is_literal=True) != val)

    setattr(Selectable, f"{name}{AP_FILTER_SPEC}", func_filter)


@_docstring.interpd
@dataclass
class APFilters:
    """The custom :ref:`sqlalchemy<sqlalchemy:index_toplevel>` filters we apply.

    We apply :func:`._create_dynamic_filter` over the list of filters defined
    in the ``__slots__`` of this class. This way columns that we typically
    subset on can be called as "<filter name>_filter()" vs having to write
    extended explicit clauses every time. This is really done to simplify the
    code base rather than designed for external use.

    They are added to a class so that we can better document them vs using a
    constant ``list``.

    %{allowed_filters_note}s

    .. seealso::

        :func:`._create_dynamic_filter` for details on the filter arguments.

    """

    __slots__ = (
        "btype",
        "exprphenotype",
        "lname",
        "ptype",
        "px",
        "py",
        "rdist",
        "rdist2",
        "sampleid",
        "tdist",
        "tdist2",
    )


for key in APFilters.__slots__:
    _create_dynamic_filter(key)


@_docstring.interpd
class SQL(SciBase):
    """An SQL base class that wraps :func:`~sqlalchemy.sql.expression.select`.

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
        %{SciBase:args}s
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
        table_name: str | DeclarativeBase | None = None,
        context: str | DeclarativeBase | None = None,
    ) -> ExpressionSelect:
        """Custom wrapper for :func:`~sqlalchemy.sql.expression.select`.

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
        ``obj.select(obj.apmifwsi001_DR2.celltag.sampleid,
        obj.apmifwsi001_DR2.celltag.cellid)``.

        Warning:
            If the attribute for the ``context`` does not exist
            this will return an attribute not found error.

        Args:
            *columns: Positional arguments are interpretted list of columns to
                be selected in the database (e.g. ``'sampleid', 'ptype'``) or a
                declarative base object for a table (e.g.
                ``obj.apmifwsi001_DR2.celltag.sampleid,
                obj.apmifwsi001_DR2.celltag.cellid``).
            table_name: The table name to query as either the mapping object
                (e.g. ``table_name=obj.apmifwsi001_DR2.celltag``) or as text
                (e.g. ``table_name='celltag'``).
            context: The database context to query as either the mapping object
                (e.g. ``context=obj.apmifwsi001_DR2``) or as text
                (e.g. ``context='apmifwsi001_DR2'``) (defaults to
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
                msg = "Either args or table_name must be provided"
                raise ValueError(msg)
            return select(this_table)
        #
        this_columns = self._get_columns(*columns, this_table=this_table)
        if this_table is not None:
            return select(*this_columns).select_from(this_table)
        return select(*this_columns)

    def _get_context(
        self, context: str | DeclarativeBase | None = None
    ) -> str | DeclarativeBase | None:
        """Get the database context to create the query.

        Args:
            context: The database context to query as either the mapping object
                (e.g. ``context=obj.apmifwsi001_DR2``) or as text
                (e.g. ``context='apmifwsi001_DR2'``) (defaults to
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
            return getattr(self, canonical_database_name(context))
        return context

    def get_table(
        self,
        context: str | DeclarativeBase | None = None,
        table_name: str | DeclarativeBase | None = None,
    ) -> DeclarativeBase:
        """If a table name is passed this will get that ORM attribute.

        Will include the context using :meth:`~.SQL._get_context` for
        a lookup. If the context is not provided we use the
        :attr:`~.SciBase.database` attribute of the object.

        Args:
            table_name: The table name to query as either the mapping object
                (e.g. ``table_name=obj.apmifwsi001_DR2.celltag``) or as text
                (e.g. ``table_name='celltag'``). If a string is passed the
                ORM object is looked up in the class.
            context: The database context to query as either the mapping object
                (e.g. ``context=obj.apmifwsi001_DR2``) or as text
                (e.g. ``context='apmifwsi001_DR2'``). If a string is passed the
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
        this_table: str | DeclarativeBase | None = None,
    ) -> list:
        """Get the database columns from string inputs to create the query.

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
        """For some queries the default should be a between.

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
    def add_sql_filters(construct: Select, **filter_mappings) -> Select:
        """Using mappings add our custom filters to a ``Select`` construct.

        We extend the :class:`~sqlalchemy.sql.expression.Select` adding
        keyword arguments as filter mappings, where the argument name is one
        of the filters in :class:`.APFilters` and the value is a mapping of
        argument\\:value pairs for the filter.

        For example, to filter on the current ``sampleid`` we
        can add ``sampleid = self.sampleid``. By default this is
        already done for us in some methods, to remove the filter we can pass
        the keyword argument ``sampleid = '*'``, where '*' is a
        special value we use to specify all values. Optionally, filters

        .. note::
            When default filters are denoted by query and loading methods
            they typically implement those defaults with this method.

        Args:
            construct: The sqlalchemy contruct to add the filter to. Must have
                been derived from :meth:`.SQL.select`.
            **filter_mappings: The argument name is the name of a filter
                in the :class:`.APFilters` and the value is a mapping of
                argument\\:value pairs.

        .. seealso::

            :meth:`~.SQL.load_query_init`
                - Additional details on implementation
            :class:`.APFilters`:
                - For a list of the available filter mappings
            :func:`._create_dynamic_filter`:
                - Additional internal details on the mapping arguments and logic
        """
        for filter_id, filter_args in filter_mappings.items():
            if filter_args is None:
                continue
            in_args = filter_args if isinstance(filter_args, dict) else {"val": filter_args}
            construct = getattr(construct, f"{filter_id}{AP_FILTER_SPEC}")(**in_args)
        #
        return construct

    def load_query_init(
        self,
        *columns,
        table_name: str | DeclarativeBase | None = None,
        top_n: int | None = None,
        where: Any | None = None,
        sql: str | Select | None = None,
        **kwargs,
    ) -> str | Select:
        """The basic initialization for load_<element>_queries.

        If ``sql`` is not empty, will return the query. Otherwise it will use
        our custom :meth:`.SQL.select` to generate a
        :class:`~sqlalchemy.sql.expression.Select` construct using the
        positional arguments as ``columns`` and applying the ``table_name``,
        ``where``, and ``top_n`` arguments when applicable. We always add the
        `sampleid` to the list of columns to query.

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
                declarative base object for a table (e.g. obj.apmifwsi001_DR2.celltag).
                The latter would return all columns in the provided table.
                By default the "sampleid" column is always added.
            table_name: The table name to query as either the mapping object
                (e.g. ``table_name=obj.apmifwsi001_DR2.celltag``) or as text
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
                - :meth:`~.AstroSample.load_astrosample`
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
