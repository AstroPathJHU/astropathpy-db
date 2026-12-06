"""Basic database utilities for setting up and launching queries.

Also contains an extension for the ``SciScript-Python`` interface
with ``CasJobs``.

This module was NOT designed to be used directly by users or as a replacement
for ``SciScript-Python``. This module is used internally by :class:`.AstroDB`
to optimize queries. It is highly recommended that you use that class for
accessing the databases. For queries not related to ``AstroPath`` data please
use the ``SciScript-Python``.
"""

import contextlib
import pathlib
import ssl
from collections.abc import Iterable, Sequence
from concurrent import futures
from http import HTTPStatus
from pathlib import Path
from random import uniform
from time import sleep, time

import certifi
import orjson
import pandas as pd
import truststore
import urllib3
from geopandas import GeoDataFrame
from SciServer import CasJobs
from SciServer.Config import CasJobsRESTUri, isSciServerComputeEnvironment
from shapely import from_wkb, from_wkt
from sqlalchemy import MetaData, create_engine
from sqlalchemy.dialects.mssql import dialect
from sqlalchemy.sql.expression import ClauseElement

from astropathdb.db_io.credentials import CredentialManager, active_token
from astropathdb.logging.astropathdb_logging import astropathdb_logger
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    CasJobsFuturesConnectionError,
    CasJobsJobError,
    CasJobsLoginError,
    CasJobsRequestError,
    DatabaseNotValidError,
    InvalidSQLFormatError,
)
from astropathdb.logging.exceptions._connection import CasJobsInvalidFormatError
from astropathdb.logging.warnings import deprecated_arg_name
from astropathdb.shared._constants import (
    APDBREF,
    APDBWSICONST,
    CASJOBSDCONST,
    SQLINCONST,
    SQLQCONST,
)
from astropathdb.shared._docs import _docstring


class CasJobsTask:
    """Builds various ``CasJobs`` header formats and handles responses.

    Most logic is simplified and reused from the ``SciScript-Python``.
    This is NOT a user facing class, use :class:`.CasJobsUrllib3Client`
    to submit low level requests with this API. Preferably, please use
    :class:`.AstroDB` to create a database connection.
    """

    def __init__(self) -> None:
        self._headers: dict[str, str] = {
            CASJOBSDCONST.CONTENT_TYPE: CASJOBSDCONST.CONTENT_JSON,
            "Content-Encoding": "gzip",
        }
        """
        Headers for the ``CasJobs`` request.

        'Content-Type' is always 'application/json'. The 'X-Auth-Token' and 'Accept'
        headers are set by :meth:`~.CasJobsTask.set_headers` before each request.
        """

    @property
    def _token(self) -> str:
        """Gets the token and validates that it is not empty.

        Note that we always require a token... for some reason ``CasJobs``
        will still pass the query and lets the server kick back
        an error in the ``executeQuery`` function.

        Returns:
            The authentication token from ``Authentication.getToken``.

        Raises:
            CasJobsLoginError: No SciServer login token is set.
        """
        token = active_token()
        if token is None:
            raise CasJobsLoginError
        return token

    @staticmethod
    def get_taskname(task_id: str) -> str:
        """Get the ``CasJobs`` task name for a local or SciServer compute client.

        Args:
            task_id: The task id (ex: 'executeQuery').

        Returns:
            ``'Compute.SciScript-Python.CasJobs.<task_id>'`` in a SciServer compute
            environment, otherwise ``'SciScript-Python.CasJobs.<task_id>'``.
        """
        if isSciServerComputeEnvironment():
            return f"{CASJOBSDCONST.SCISCRIPT_PYTHON_COMPUTE}{task_id}"
        return f"{CASJOBSDCONST.SCISCRIPT_PYTHON}{task_id}"

    @staticmethod
    def __format_to_accept_header(accept_format: str) -> str:
        """Map an output ``accept_format`` to its 'Accept' header value.

        Simplified ``SciScript-Python`` lookup. Formats parsed by
        :meth:`~.CasJobsTask._format_response` map to "application/json+array". The
        ``SciScript-Python`` text ("csv", "readable", "StringIO") and fits ("fits",
        "BytesIO") formats map to "text/plain" and "application/fits"; their responses
        are not parsed by this client.

        Args:
            accept_format: The output format name.

        Returns:
            The 'Accept' header value.

        Raises:
            CasJobsInvalidFormatError: ``accept_format`` is not a known format.
        """
        if accept_format in CASJOBSDCONST.ACCEPT_AS_JSON_ARRAY:
            return "application/json+array"
        if accept_format in CASJOBSDCONST.ACCEPT_AS_TEXT:
            return "text/plain"
        if accept_format in CASJOBSDCONST.ACCEPT_AS_FITS:
            return "application/fits"
        raise CasJobsInvalidFormatError(accept_format)

    def set_headers(self, accept_format: str) -> None:
        """Set the token and 'Accept' in :attr:`~.CasJobsTask._headers` for next requests.

        Args:
            accept_format: The output format name. See :meth:`~.SciBase.query` for the output
                formats.
        """
        self._headers[CASJOBSDCONST.X_AUTH_TOKEN] = self._token
        self._headers[CASJOBSDCONST.ACCEPT] = self.__format_to_accept_header(accept_format)

    @staticmethod
    def format_data(sql: str, task_id: str) -> bytes:
        """Format ``sql`` and ``task_id`` as a JSON request body.

        Args:
            sql: The SQL query to pass.
            task_id: The task name for the query.

        Returns:
            The JSON-encoded request body.
        """
        return orjson.dumps({CASJOBSDCONST.QUERY: sql, CASJOBSDCONST.TASKNAME: task_id})

    @staticmethod
    def _format_response(
        responses: list[dict], accept_format: str
    ) -> list[dict] | tuple[list, list] | pd.DataFrame | list[pd.DataFrame]:
        """Parse ``CasJobs`` result sets, based loosely on ``SciScript-Python`` logic.

        See :meth:`~.SciBase.query` for the output formats. Unparsed formats return
        the result set dictionaries unchanged.

        Args:
            responses: The result set dictionaries from the response.
            accept_format: The output format name.

        Returns:
            The result sets in the ``accept_format`` output format.
        """
        if accept_format in (CASJOBSDCONST.ACCEPT_JSON, CASJOBSDCONST.ACCEPT_DICT):
            return responses
        if accept_format == CASJOBSDCONST.ACCEPT_LIST:
            columns = responses[0][CASJOBSDCONST.COLUMNS]
            dd = [d1 for d in responses for d1 in d[CASJOBSDCONST.DATA]]
            return columns, dd
        if accept_format in (CASJOBSDCONST.ACCEPT_PANDAS, CASJOBSDCONST.ACCEPT_PANDAS_CONCAT):
            dfs = [
                pd.DataFrame(d[CASJOBSDCONST.DATA], columns=d[CASJOBSDCONST.COLUMNS])
                for d in responses
            ]
            if len(dfs) == 1:
                return dfs[0]
            dfs = [df for df in dfs if not df.empty]
            if accept_format == CASJOBSDCONST.ACCEPT_PANDAS_CONCAT:
                return pd.concat(dfs, ignore_index=True)
            return dfs
        return responses


def _tls_context() -> ssl.SSLContext:
    """Build an SSL context trusting both the operating system store and ``certifi``.

    Either store alone can lag a root certificate change, so requests verify against
    the union of the two.
    """
    # The operating system store also covers roots an institution installs, such as an
    # HTTPS-inspection CA. Check whether the Hopkins campus network inspects HTTPS; if it
    # does not, the store only guards against certifi lagging a root change.
    context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(certifi.where())
    return context


class CasJobsUrllib3Client(CasJobsTask):
    """Execute queries against CasJobs RESTAPI using ``urllib3``.

    We optimize request to allow for use with ``urllib3`` and allow submission
    of a list of queries to be passed in parallel. This class will keep the
    connection pool open so that requests do not need a new connection.

    .. danger::

        As noted throughout this module, this was not designed as a
        user facing module or as a replacement for the ``SciScript-Python``.
    """

    http = urllib3.PoolManager(
        maxsize=30,
        block=True,
        ssl_context=_tls_context(),
        retries=urllib3.Retry(
            total=15,
            backoff_factor=0.2,
            status_forcelist=[HTTPStatus.SERVICE_UNAVAILABLE],
            allowed_methods=[CASJOBSDCONST.POST],
            backoff_max=5,
            backoff_jitter=0.5,
        ),
    )
    """
    Shared connection pool so requests reuse open connections.

    Holds up to 30 connections and blocks when all are in use. 'Service Unavailable'
    (503) responses to POST requests are retried up to 15 times with jittered backoff.
    Verifies TLS against the operating system's trust store and the ``certifi`` bundle.
    """

    def _validate_response(self, response: urllib3.BaseHTTPResponse) -> None:
        """Raise if the response status is not 'OK' (200).

        Raises:
            CasJobsConnectionRefusedError: The token was refused (401) outside a
                SciServer compute environment.
            CasJobsConnectionError: Any other non-200 status.
        """
        astropathdb_logger.debug(response.status)
        if response.status == HTTPStatus.OK:
            return
        data = response.read(decode_content=True)
        astropathdb_logger.debug("Response data type: %s", type(data))
        if isinstance(data, bytes):
            try:
                data = orjson.loads(data)
            except orjson.JSONDecodeError:
                astropathdb_logger.warning("Failed to decode JSON %s", type(data))
        if response.status == HTTPStatus.SERVICE_UNAVAILABLE:
            raise CasJobsConnectionError(response.status, data)
        if response.status == HTTPStatus.UNAUTHORIZED and not isSciServerComputeEnvironment():
            raise CasJobsConnectionRefusedError(response.status, data)
        raise CasJobsConnectionError(response.status, data)

    def execute_query_single(
        self,
        sql: str,
        context: str = CASJOBSDCONST.DEFAULT_DATABASE,
        _format: str = CASJOBSDCONST.DEFAULT_RETURNTYPE,
        *,
        _futures: bool = False,
        **_,
    ) -> dict | list[dict] | tuple[list, list] | pd.DataFrame | list[pd.DataFrame]:
        """Execute one synchronous SQL query in a ``CasJobs`` database context.

        Extra keyword arguments, such as ``nthreads`` forwarded by
        :meth:`~.CasJobsUrllib3Client.execute_query`, are ignored.

        Args:
            sql: The SQL query.
            context: The database context.
            _format: The output format name. See :meth:`~.SciBase.query` for the output
                formats.
            _futures: Whether the request runs inside
                :meth:`~.CasJobsUrllib3Client.execute_query_futures`. If ``True``,
                reuses the headers already set and returns the first raw result set
                dictionary unformatted.

        Returns:
            The result sets in the ``_format`` output format.

        Raises:
            CasJobsRequestError: The request did not complete, for example
                because retries were exhausted or the connection dropped.
            CasJobsConnectionError: The CasJobs API returned an error status.
            CasJobsConnectionRefusedError: The CasJobs API refused the
                authentication token.

        .. seealso::

            ``SciServer.CasJobs.executeQuery`` for the ``SciScript-Python`` equivalent.
        """
        if not _futures:
            self.set_headers(accept_format=_format)
        else:
            sleep(uniform(0, 0.25))  # jitter to avoid collisions
        try:
            tname = self.get_taskname(CASJOBSDCONST.EXECUTE)
            response = self.http.urlopen(
                CASJOBSDCONST.POST,
                f"{CasJobsRESTUri}/contexts/{context}/query?TaskName={tname}",
                body=self.format_data(sql, tname),
                headers=self._headers,
                preload_content=False,
            )
            #
            astropathdb_logger.debug("connection set")
            #
            self._validate_response(response)
            data = response.read(decode_content=True)
        except urllib3.exceptions.HTTPError as e:
            raise CasJobsRequestError(e) from e
        finally:
            with contextlib.suppress(UnboundLocalError):
                response.release_conn()

        #
        if _futures:
            return orjson.loads(data)[CASJOBSDCONST.RESULT][0]
        #
        return self._format_response(list(orjson.loads(data)[CASJOBSDCONST.RESULT]), _format)

    def execute_query_futures(
        self,
        sql: Sequence[str],
        context: str = CASJOBSDCONST.DEFAULT_DATABASE,
        _format: str = CASJOBSDCONST.DEFAULT_RETURNTYPE,
        nthreads: int = CASJOBSDCONST.DEFAULT_THREADS,
    ) -> list[dict] | tuple[list, list] | pd.DataFrame | list[pd.DataFrame]:
        """Execute SQL queries in parallel in a ``CasJobs`` database context.

        Only the first result set of each query is kept. Results are gathered in
        completion order, not input order.

        Args:
            sql: The SQL queries.
            context: The database context.
            _format: The output format name. See
                :meth:`~.SciBase.query` for the output formats.
            nthreads: Number of threads used to run the queries.

        Returns:
            The result sets in the ``_format`` output format.

        Raises:
            CasJobsFuturesConnectionError: One or more queries failed; holds each
                query's error.

        .. seealso::

            :meth:`~.CasJobsUrllib3Client.execute_query_single`
        """
        self.set_headers(accept_format=_format)
        #
        with futures.ThreadPoolExecutor(nthreads) as executor:
            responses = [
                executor.submit(
                    self.execute_query_single,
                    sql=query,
                    context=context,
                    _futures=True,
                )
                for query in sql
            ]
            #
            response_list = []
            errors = []
            #
            for response in futures.as_completed(responses):
                try:
                    response_list.append(response.result())
                except (
                    CasJobsRequestError,
                    CasJobsConnectionError,
                    CasJobsConnectionRefusedError,
                ) as e:
                    errors.append(e)
        #
        # Handle errors
        #
        if errors:
            raise CasJobsFuturesConnectionError(errors)
        return self._format_response(response_list, _format)

    def execute_query(
        self, sql: str | Sequence[str], *args, **kwargs
    ) -> dict | list[dict] | tuple[list, list] | pd.DataFrame | list[pd.DataFrame]:
        """Execute one SQL query, or a sequence of queries in parallel.

        A string runs through :meth:`~.CasJobsUrllib3Client.execute_query_single`;
        any other iterable runs through
        :meth:`~.CasJobsUrllib3Client.execute_query_futures`.

        Args:
            sql: The SQL query or queries.
            args: Positional arguments for the selected method.
            kwargs: Keyword arguments for the selected method.

        Returns:
            The result sets in the requested output format.

        Raises:
            InvalidSQLFormatError: ``sql`` is neither a string nor an iterable.
        """
        if isinstance(sql, str):
            return self.execute_query_single(sql, *args, **kwargs)
        if not isinstance(sql, Iterable):
            raise InvalidSQLFormatError(sql)
        return self.execute_query_futures(sql, *args, **kwargs)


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


@_docstring.interpd
class SciBase:
    """Authenticate to SciServer and query the AstroPath databases.

    Opens a :class:`~.CasJobsUrllib3Client` using the process-wide identity selected
    by :meth:`~.SciBase.sci_login`. Multiple instances share that identity. Supplying
    an existing connection bypasses authentication.

    Args:
        database: The database to query by default, given in any letter case (see
            :func:`~.canonical_database_name`). Defaults to a public database.
        %{authentication_args}s
        db_connection: ``True`` to authenticate and open a client, or an existing
            :class:`~.CasJobsUrllib3Client` to reuse its connection pool.

    Examples:
        .. code-block:: python

            db = SciBase(username="account", password=password)
    """

    @deprecated_arg_name({"credential_filename": "token"})
    def __init__(
        self,
        database: str = APDBREF.DEFAULT_DATABASE,
        username: str | None = None,
        password: str | None = None,
        token: str | pathlib.Path | None = None,
        *,
        store: str | None = None,
        db_connection: bool | CasJobsUrllib3Client = True,
    ) -> None:
        self.__database = canonical_database_name(database)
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

        Always the registered spelling of the name (see
        :func:`~.canonical_database_name`). Setting it calls
        :meth:`~.SciBase._database_setter`, which subclasses override.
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
            value: The new default database, given in any letter case.

        Raises:
            DatabaseNotValidError: ``value`` is not a registered database.
        """
        self.__database = canonical_database_name(value)

    @deprecated_arg_name({"credential_filename": "token"})
    @_docstring.interpd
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
            %{authentication_args}s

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

    @staticmethod
    def _run_long_job(sql: str, db: str) -> dict:
        """Run ``sql`` as a ``CasJobs`` job in ``db`` and return its allow-listed status.

        Fields outside :attr:`~.CASJOBSDCONST.JOB_STATUS_FIELDS` are dropped unread, since
        'Params' carries a login token.
        """
        job_id = CasJobs.submitJob(sql, context=db)
        job = CasJobs.waitForJob(job_id, verbose=False)
        status = int(job[CASJOBSDCONST.JOB_STATUS])
        if status in (CASJOBSDCONST.JOB_CANCELLED, CASJOBSDCONST.JOB_FAILED):
            raise CasJobsJobError(job_id, status, job[CASJOBSDCONST.JOB_MESSAGE], database=db)
        return {key: job[key] for key in CASJOBSDCONST.JOB_STATUS_FIELDS if key in job}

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
                Use for queries that exceed the synchronous time limit. The job writes
                its results to a table in 'MyDB' and returns its status instead of
                data. Name the table with ``select ... into MyDB.<table>`` only when
                that is the single ``INTO`` of the batch; otherwise create the table
                first and fill it with ``insert into MyDB.<table>``, after which the
                status reports 'Rows' as 0.
            db: The database context. Defaults to :attr:`~.SciBase.database`.
            output_format: The output format; see above.
            nthreads: Number of threads used to run a sequence of queries.
            _force_sciscript: Run the query through ``SciScript-Python`` instead of the
                package's parallel client.

        Returns:
            The query results in the ``output_format`` output format. A long job
            returns a dictionary of its 'JobID', 'Status', 'Message', 'Rows',
            'TimeSubmit', 'TimeStart', and 'TimeEnd'.

        Raises:
            CasJobsJobError: The long job failed or was cancelled.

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
            df = self._run_long_job(sql, db)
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


class DirectDBConnection:
    """Connect directly to an AstroPath SQL Server database to write tables.

    Writing requires database write permissions. Fill in ``creds`` with the
    'username', 'password', 'IP', and 'port' of the SQL Server before connecting.

    Examples:
        Write a table to the 'test' database:

        .. code-block:: python

            from astropathdb.db_io import DirectDBConnection

            db = DirectDBConnection()
            db.creds = {
                "username": "<username>",
                "password": "<password>",
                "IP": "<server>",
                "port": 1433,
            }
            db.open_connection(database="test")
            db.write_to_database(df, table_name="my_table")
    """

    def __init__(self) -> None:
        self.dbengine = None
        self.dbmeta = None
        self.creds = dict.fromkeys({"username", "password", "IP", "port"})

    def open_connection(self, database: str = "test") -> None:
        """Connect to a database with ``creds``.

        Sets ``dbengine`` to the SQLAlchemy engine and ``dbmeta`` to the database's
        reflected table metadata.

        Args:
            database: The database to connect to.
        """
        self.dbengine = create_engine(
            f"""mssql+pymssql://{self.creds["username"]}:{self.creds["password"]}@{
                self.creds["IP"]
            }:{self.creds["port"]}/{database}""",
        )
        self.dbmeta = MetaData()
        self.dbmeta.reflect(bind=self.dbengine)

    def write_to_database(
        self,
        data: pd.DataFrame | GeoDataFrame,
        table_name: str,
        if_exists: str = "append",
        *,
        index: bool = False,
    ) -> None:
        """Write a dataframe to a database table.

        Connects to the 'test' database if no connection is open. Geometries in a
        :class:`~geopandas.GeoDataFrame` are written as well-known text.

        Args:
            data: The data to write.
            table_name: The table to write to.
            if_exists: What to do if the table exists: 'fail', 'replace', or 'append'.
            index: Write the dataframe index as a column.
        """
        if self.dbengine is None:
            self.open_connection()
        #
        if isinstance(data, GeoDataFrame):
            data = GeoDataFrame.to_wkt(data)
        #
        data.to_sql(name=table_name, con=self.dbengine, if_exists=if_exists, index=index)
