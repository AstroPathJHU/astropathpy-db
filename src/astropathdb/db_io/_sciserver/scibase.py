"""The base class that authenticates to SciServer and queries the AstroPath databases."""

from collections.abc import Iterable, Sequence
from pathlib import Path
from time import time

import pandas as pd
from geopandas import GeoDataFrame
from SciServer import CasJobs
from shapely import from_wkb, from_wkt
from sqlalchemy.dialects.mssql import dialect
from sqlalchemy.sql.expression import ClauseElement

from astropathdb.db_io._sciserver.casjobs import CasJobsUrllib3Client
from astropathdb.db_io._sciserver.credentials import CredentialManager
from astropathdb.logging.astropathdb_logging import astropathdb_logger
from astropathdb.logging.warnings import deprecated_arg_name
from astropathdb.shared._constants import (
    APDBREF,
    CASJOBSDCONST,
    SQLINCONST,
    SQLQCONST,
)


class SciBase:
    """Authenticate to SciServer and query the AstroPath databases.

    Opens a :class:`~.CasJobsUrllib3Client` using the process-wide identity selected
    by :meth:`~.SciBase.sci_login`. Multiple instances share that identity. Supplying
    an existing connection bypasses authentication.

    Args:
        database: The database to query by default.
        username: The SciServer account. With ``password``, it takes priority over every other
            source. Alone, it ranks below ``token``, and a missing password may be completed
            from this account's keyring.
        password: The selected account's password, preserved exactly when supplied directly.
        token: A SciServer token, or a local .env, JSON, or two-line text credential file, used
            unless ``username`` and ``password`` are both given. A :class:`~pathlib.Path`, or a
            string ending in ``.env``, ``.json``, or ``.txt``, is read as a file; any other
            string is registered as the token. Relative paths use the current directory;
            home-directory paths may start with ``~``.
        store: The credential store of the login. ``"file"`` reads ``token`` as a credential
            file whatever its form; ``"env"`` exports the active token to ``ASTROPATHDB_TOKEN``
            after a successful login; ``"keyring"`` saves the resolved username and password to
            the ``astropathdb`` keyring service after a successful login, replacing that
            account's stored password. ``None`` stores nothing.
        db_connection: ``True`` to authenticate and open a client, or an existing
            :class:`~.CasJobsUrllib3Client` to reuse its connection pool.
    """

    @deprecated_arg_name({"credential_filename": "token"})
    def __init__(
        self,
        database: str = APDBREF.DEFAULT_DATABASE,
        username: str | None = None,
        password: str | None = None,
        token: str | Path | None = None,
        *,
        store: str | None = None,
        db_connection: bool | CasJobsUrllib3Client = True,
    ) -> None:
        self.__database = database
        #
        if db_connection in [None, True]:
            self.sci_login(username, password, token=token, store=store)
            self._casjobs_urllib3_pool = CasJobsUrllib3Client()
        else:
            self._casjobs_urllib3_pool = db_connection
        #
        self.__sql = APDBREF.SQL_QUERY
        self._sql_alchemy_contruct = None

    @property
    def sql(self) -> str | ClauseElement | Sequence[str | ClauseElement]:
        """The last query sent to the database.

        Holds the SQL string, or list of strings, most recently sent by
        :meth:`~.SciBase.query`. Set it to a SQL string, a SQLAlchemy construct, or a
        sequence of either, then call :meth:`~.SciBase.query` with no ``sql`` to run it;
        the attribute then holds the SQL that was sent.
        """
        return self.__sql

    @sql.setter
    def sql(self, value: str | ClauseElement | Sequence[str | ClauseElement]) -> None:
        self.__sql = value

    @property
    def database(self) -> str:
        """The database queried when no ``db`` is given.

        Setting it calls :meth:`~.SciBase._database_setter`, which subclasses override.
        """
        return self.__database

    @database.setter
    def database(self, value: str) -> None:
        self._database_setter(value)

    def _database_setter(self, value: str) -> None:
        """Set the default database.

        Kept separate from the property setter so subclasses can override it and still
        call ``super()._database_setter(value)``.

        Args:
            value: The new default database.
        """
        self.__database = value

    @deprecated_arg_name({"credential_filename": "token"})
    def sci_login(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        token: str | Path | None = None,
        store: str | None = None,
    ) -> None:
        """Authenticate or reuse the process-wide SciServer session.

        Automatic local discovery selects an environment token, the existing session,
        a configured file, environment credentials, then ``scicreds/sciserver_creds.txt``
        in a source checkout. Supply explicit credentials or a token to reauthenticate
        after a rejected query; a bare call may reuse the rejected session. Reused tokens
        are not validated against the server. Compute uses its managed session only.

        Args:
            username: The SciServer account. With ``password``, it takes priority over every
                other source. Alone, it ranks below ``token``, and a missing password may be
                completed from this account's keyring.
            password: The selected account's password, preserved exactly when supplied
                directly.
            token: A SciServer token, or a local .env, JSON, or two-line text credential file,
                used unless ``username`` and ``password`` are both given. A
                :class:`~pathlib.Path`, or a string ending in ``.env``, ``.json``, or ``.txt``,
                is read as a file; any other string is registered as the token. Relative paths
                use the current directory; home-directory paths may start with ``~``.
            store: The credential store of the login. ``"file"`` reads ``token`` as a
                credential file whatever its form; ``"env"`` exports the active token to
                ``ASTROPATHDB_TOKEN`` after a successful login; ``"keyring"`` saves the
                resolved username and password to the ``astropathdb`` keyring service after a
                successful login, replacing that account's stored password. ``None`` stores
                nothing.

        Raises:
            AstroPathAuthenticationInputError: Inputs are invalid.
            AstroPathCredentialsError: No complete credentials or token are available.
            FileNotFoundError: A selected credential file does not exist.
            AstroPathCredentialStorageError: The keyring store could not be used.
            AstroPathAuthenticationError: SciServer authentication failed.
            CasJobsLoginError: No active token was obtained.

        Examples:
            .. code-block:: python

                db.sci_login(username="account", password=password)
        """
        CredentialManager(store).login(username, password, token=token)

    @staticmethod
    def __sql_compile(sql: ClauseElement) -> str:
        """Compile a SQLAlchemy construct to an MSSQL string with literal values.

        Args:
            sql: The SQLAlchemy construct.
        """
        return str(
            sql.compile(dialect=dialect(), compile_kwargs={SQLINCONST.LITERAL_BINDS: True})
        )

    def __handle_sql(
        self, sql: str | ClauseElement | Sequence[str | ClauseElement] | None = None
    ) -> str | list[str]:
        """Resolve the ``sql`` argument of :meth:`~.SciBase.query` to SQL strings.

        Falls back to :attr:`~.SciBase.sql` when ``sql`` is ``None``. A single
        SQLAlchemy construct is kept in ``_sql_alchemy_contruct`` for
        :meth:`~.SciBase.print_sql` and compiled; each item of a sequence is resolved
        recursively.

        Args:
            sql: A SQL string, a SQLAlchemy construct, or a sequence of either.
        """
        if sql is None:
            sql = self.sql
        #
        if not isinstance(sql, Iterable):
            self._sql_alchemy_contruct = sql
            return self.__sql_compile(sql)
        if isinstance(sql, str):
            self._sql_alchemy_contruct = None
            return sql
        #
        self._sql_alchemy_contruct = None
        list_of_sql_constructs = sql
        sql = []
        for sql_construct in list_of_sql_constructs:
            sql.append(self.__handle_sql(sql_construct))
        return sql

    @staticmethod
    def _merge_queries(sql: list[str]) -> str:
        """Merge a list of queries with ";" as the separator."""
        return ";".join(sql)

    def query(
        self,
        sql: str | ClauseElement | Sequence[str | ClauseElement] | None = None,
        *,
        long: bool = False,
        db: str | None = None,
        output_format: str = CASJOBSDCONST.DEFAULT_RETURNTYPE,
        nthreads: int = CASJOBSDCONST.DEFAULT_THREADS,
        _force_sciscript: bool = False,
    ) -> dict | list[dict] | tuple[list, list] | pd.DataFrame | list[pd.DataFrame]:
        """Query a database with a SQL statement.

        ``sql`` is a SQL string, a SQLAlchemy construct, or a sequence of either.
        Constructs are compiled to SQL strings. A sequence is run as separate queries
        in parallel, and the results are returned in completion order, not input
        order. Splitting a large query into a sequence, or joining several queries
        with ';', usually returns data faster.

        Output formats:
            - "pandas": A dataframe for a single result set, otherwise a list of the
              non-empty dataframes.
            - "pandas_concat": The non-empty result sets concatenated into one
              dataframe. All result sets must have the same columns.
            - "json" or "dict": The raw result set dictionaries.
            - "list": A ``(columns, rows)`` tuple with the rows of every result set.
              All result sets must have the same columns.
            - "csv", "readable", "StringIO", "fits", and "BytesIO": Supported only
              with ``_force_sciscript``; see the ``SciScript-Python`` documentation.

        Args:
            sql: The query or queries to run. Defaults to :attr:`~.SciBase.sql`.
            long: Submit ``sql`` as a long-running ``CasJobs`` job and wait for it.
                Use for queries that exceed the synchronous time limit; the query must
                write its results to a table in 'MyDB', and the job status is
                returned instead of data.
            db: The database context. Defaults to :attr:`~.SciBase.database`.
            output_format: The output format; see above.
            nthreads: Number of threads used to run a sequence of queries.
            _force_sciscript: Run the query through ``SciScript-Python`` instead of the
                package's parallel client.

        Returns:
            The query results in the ``output_format`` output format.

        Examples:
            Query a table, then run two queries in parallel and join their results:

            .. code-block:: python

                from astropathdb import AstroDB

                astrodb = AstroDB(database="apmifwsi001_DR2")
                samples = astrodb.query("SELECT sampleid, astroid FROM Samples")
                df = astrodb.query(
                    [
                        "SELECT sampleid, astroid FROM Samples WHERE sampleid < 10",
                        "SELECT sampleid, astroid FROM Samples WHERE sampleid >= 10",
                    ],
                    output_format="pandas_concat",
                )
        """
        #
        sql = self.__handle_sql(sql)
        self.sql = sql
        #
        start = time()
        if isinstance(sql, str):
            astropathdb_logger.debug("start sql: %s", sql)
        else:
            astropathdb_logger.debug("start sql: %s", ";".join(sql))
        #
        if db is None:
            db = self.__database
        #
        if long:
            job_id = CasJobs.submitJob(sql, context=db)
            df = CasJobs.waitForJob(job_id, verbose=False)
        elif _force_sciscript:
            df = CasJobs.executeQuery(sql, context=db, format=output_format)
        else:
            df = self._casjobs_urllib3_pool.execute_query(
                sql, context=db, _format=output_format, nthreads=nthreads
            )
        end = time()
        astropathdb_logger.debug("finish sql: %s", round(end - start, 2))
        return df

    def print_sql(
        self,
        sql: str | ClauseElement | Sequence[str] | None = None,
        *,
        construct: bool = False,
        as_string: bool = False,
    ) -> str | ClauseElement | Sequence[str] | None:
        """Print, or return, a SQL statement as the SQL sent to the database.

        Defaults to the last SQLAlchemy construct passed to :meth:`~.SciBase.query`,
        then to :attr:`~.SciBase.sql`.

        Args:
            sql: A SQL string, a SQLAlchemy construct, or a sequence of SQL strings.
            construct: Keep a SQLAlchemy construct as is instead of compiling it to
                SQL.
            as_string: Return the statement instead of printing it.

        Returns:
            The statement if ``as_string`` is ``True``, otherwise ``None``.
        """
        if sql is None:
            if self._sql_alchemy_contruct is not None:
                sql = self._sql_alchemy_contruct
            else:
                sql = self.sql
        if not construct and not isinstance(sql, Sequence):
            sql = self.__sql_compile(sql)
        #
        if as_string:
            return sql
        #
        print(str(sql))  # noqa: T201
        return None
        #

    @staticmethod
    def dbstring(sql_str: str) -> str:
        """Wrap a string in single quotes for use as a SQL string literal.

        Args:
            sql_str: The string to quote.

        Returns:
            ``sql_str`` wrapped in single quotes.
        """
        return f"'{sql_str}'"

    @staticmethod
    def convert_to_geom(
        df: pd.DataFrame | list[pd.DataFrame], geometry_id: str
    ) -> GeoDataFrame:
        """Convert :class:`~pandas.DataFrame` to :class:`~geopandas.GeoDataFrame`.

        The database returns ``geometry`` values as well-known text (MSSQL
        ``.STAsText()``) or as hex-encoded well-known binary (``.STAsBinary()``). The
        ``geometry_id`` column is parsed as WKB when its values start with '0x',
        otherwise as WKT, and replaced by a 'geometry' column. Rows with empty
        geometries are removed.

        Args:
            df: The query result. A list of dataframes is concatenated first.
            geometry_id: The column holding the geometry values. Cannot be
                'geometry'.

        Returns:
            The query result with a 'geometry' column in place of ``geometry_id``.

        Raises:
            ValueError: ``geometry_id`` is 'geometry'.

        .. seealso::

            :meth:`~.SciBase.gquery` to query and convert in one call.
        """
        astropathdb_logger.debug("start annotation conversion")
        #
        if geometry_id == "geometry":
            msg = "geometry_id cannot equal geometry"
            raise ValueError(msg)
        #
        if isinstance(df, list):
            df = pd.concat(df, ignore_index=True)
        #
        if df[geometry_id].iloc[0][0:2] == "0x":
            geometries = from_wkb([bytes.fromhex(x[2:]) for x in df[geometry_id]])
            gdf = GeoDataFrame(df.drop(columns=geometry_id), geometry=geometries)
        #
        else:
            gdf = GeoDataFrame(
                df.drop(columns=geometry_id), geometry=from_wkt(df[geometry_id])
            )
        #
        astropathdb_logger.debug("converted")
        #
        return gdf[~gdf.is_empty]

    def gquery(
        self, *args, geometry_id: str | None = APDBREF.GEOM_WKT_NAME, **kwargs
    ) -> pd.DataFrame | GeoDataFrame:
        """Run :meth:`~.SciBase.query` and convert a geometry column.

        The ``geometry_id`` column of the result becomes the 'geometry' column of a
        :class:`~geopandas.GeoDataFrame`; see :meth:`~.SciBase.convert_to_geom`.

        Args:
            *args: Positional arguments for :meth:`~.SciBase.query`.
            geometry_id: The column holding the geometry values. If ``None``, the
                query result is returned unconverted.
            **kwargs: Keyword arguments for :meth:`~.SciBase.query`.

        Returns:
            The query result, converted when ``geometry_id`` is given.

        .. seealso::

            :meth:`~.SciBase.query` for query inputs and output formats, and
            :meth:`~.SciBase.convert_to_geom` for the geometry conversion.
        """
        if geometry_id is None:
            return self.query(*args, **kwargs)
        return self.convert_to_geom(self.query(*args, **kwargs), geometry_id)

    def _get_sql_table(self, table_name: str) -> pd.DataFrame:
        """Select a whole table from the default database, with lowercase column names.

        Args:
            table_name: The name of the table to select.
        """
        df = self.query(f"{SQLQCONST.SELECT_STAR_FROM}{table_name}")
        df.columns = map(str.lower, df.columns)
        return df
