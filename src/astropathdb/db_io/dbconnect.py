# pylint: disable=redefined-builtin

"""
Basic database utilities for setting up and launching queries.

Also contains an extension for the ``SciScript-Python`` interface
with ``CasJobs``.

This module was NOT designed to be used directly by users or as a replacement
for ``SciScript-Python``. This module is used internally by :class:`.AstroDB`
to optimize queries. It is highly recommended that you use that class for
accessing the databases. For queries not related to ``AstroPath`` data please
use the ``SciScript-Python``.
"""

from collections.abc import Iterable
from concurrent import futures
from typing import Optional, Union
import pathlib
from time import time, sleep
from random import uniform
import warnings

import orjson
from pandas import DataFrame, concat
from geopandas import GeoDataFrame
from SciServer import Authentication
import SciServer.CasJobs as cj
from SciServer.Config import isSciServerComputeEnvironment, CasJobsRESTUri
from shapely import from_wkb, from_wkt
from sidus.logging._log_constants import LOGDEFS
from sidus.shared._constants import DCONST as SIDUSDCONST
from sqlalchemy import create_engine, MetaData
from sqlalchemy.dialects.mssql import dialect
from sqlalchemy.sql.expression import ClauseElement
import urllib3

from ..shared._constants import (
    APDBREF,
    FCONST,
    SQLINCONST,
    SQLQCONST,
    CASJOBSDCONST,
)
from ..logging.astropathdb_logging import astropathdb_logger
from ..logging.exceptions import (
    CredFileNotFoundError,
    InvalidCredsInputError,
    CasJobsLoginError,
    CasJobsIllegalFormatError,
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    InvalidSQLFormatError,
    CasJobsFuturesConnectionError,
)
from ..logging._log_constants import WARN


class CasJobsTask:
    """
    Builds various ``CasJobs`` header formats and handles responses.

    Most logic is simplified and reused from the ``SciScript-Python``.
    This is NOT a user facing class, use :class:`.CasJobsUrllib3Client`
    to submit low level requests with this API. Preferably, please use
    :class:`.AstroDB` to create a database connection.
    """

    def __init__(self):
        self._headers: dict = {
            CASJOBSDCONST.CONTENT_TYPE: CASJOBSDCONST.CONTENT_JSON,
            "Content-Encoding": "gzip",
        }
        """
        Headers for the ``CasJobs`` request.

        Per documentation ``Content_Type`` is always specified as
        'application/json'. The accept format is updated before each request
        and the token is set  when logging in with the
        :meth:`~.SciBase.sci_login` method in :class:`~.SciBase`.
        """

    @property
    def _token(self) -> str:
        """
        Gets the token and validates that it is not empty.

        We ignore the token not defined warning because we want to
        repass as an error if the token is not defined. Note that
        we always require a token... for some reason ``CasJobs``
        will still pass the query and lets the server kick back
        an error in the ``executeQuery`` function.

        Returns:
            The authentication token from Authentication.getToken
        """
        with warnings.catch_warnings():
            warnings.filterwarnings(LOGDEFS.IGNORE, message=WARN.CASJOBS_TOKEN)
            token = Authentication.getToken()
        if token is None or token == "":
            raise CasJobsLoginError()
        return token

    @staticmethod
    def get_taskname(task_id: str) -> str:
        """
        Get the task name for either python or compute node.

        Args:
            task_id: The corresponding task id (ex: 'ExecuteQuery')

        Returns:
            if in a SciServer computer enivornment returns
            "SciScript-Python.CasJobs. ``task_id`` " otherwise
            returns "SciScript-Python. ``task_id`` "
        """
        if isSciServerComputeEnvironment():
            return f"{CASJOBSDCONST.SCISCRIPT_PYTHON_COMPUTE}{task_id}"
        return f"{CASJOBSDCONST.SCISCRIPT_PYTHON}{task_id}"

    @staticmethod
    def __format_to_accept_header(accept_format: str) -> str:
        """
        Looks up the appropriate return header for an input ``accept_format``.

        Simplified look up ``SciScript-Python`` logic, minimal changes.

        The 'Accept' headers accepts "application/json+array",
        "text/plain", "application/fits". The "text/plain" and
        "application/fits" options are not implemented here and will
        attempted to be returned as unformatted response options if
        provided, using these formats may throw an invalid response option.
        See the ``SciScript-Python`` documentation for more details.

        Options for "application/json+array":
            - "pandas": For a single with output, formats as a dataframe.
              If multiple queries with output are passed (joined by ';') will
              output a list of dataframes.
            - "json": outputs a json dictionary.
            - "dict": same as "json"
            - "list": A list of two where the first dim is the columns and
              the second is the data for the output queries. To use this
              all queries must have the same output columns.
            - "pandas_concat": If multiple queries without put are passed
              (joined by ';'), this will concatenate the final dataframes.
              To use this all queries must have the same output columns.

        Args:
            accept_format: An accept format to use for the header. Options
                noted above and in the ``SciScript-Python`` documentation.

        Returns:
            Returns the appropriate accept header string.
        """

        if accept_format in CASJOBSDCONST.ACCEPT_AS_JSON_ARRAY:
            return "application/json+array"
        if accept_format in CASJOBSDCONST.ACCEPT_AS_TEXT:
            return "text/plain"
        if accept_format in CASJOBSDCONST.ACCEPT_AS_FITS:
            return "application/fits"
        raise CasJobsIllegalFormatError(accept_format)

    def set_headers(self, accept_format: Optional[str] = None) -> None:
        """
        Updates the :attr:`~.CasJobsTask._headers` for next http requests.

        This adds keys 'X-Auth-Token' (value= ``token``) and if an
        ``accept_format`` is passed, will parse that format with
        :meth:`~.CasJobsTask.__format_to_accept_header` and add to
        an 'Accept' key.

        Args:
            accept_format: An accept format to use for the header. This
                specifies the output type. See
                :meth:`~.CasJobsTask.__format_to_accept_header` for valid
                output formats.
        """
        self._headers[CASJOBSDCONST.X_AUTH_TOKEN] = self._token
        self._headers[CASJOBSDCONST.ACCEPT] = self.__format_to_accept_header(
            accept_format
        )

    @staticmethod
    def format_data(sql: str, task_id: str):
        """
        Formats the input ``sql`` and ``taskname`` to json for a request.

        Args:
            sql: the sql query to pass
            task_id: the task id for the query

        Returns:
            A json like bytes object to pass to requests.
        """
        return orjson.dumps(
            {
                CASJOBSDCONST.QUERY: sql,
                CASJOBSDCONST.TASKNAME: task_id,
            }
        )

    @staticmethod
    def _format_response(responses, accept_format):
        """
        Custom output formatting, based loosely on ``SciScript-Python`` logic.

        Args:
            accept_format: An accept format to use for the header. This
                specifies the output type. See
                :meth:`~.CasJobsTask.__format_to_accept_header` for valid
                output formats.
        """
        if accept_format in (
            CASJOBSDCONST.ACCEPT_JSON,
            CASJOBSDCONST.ACCEPT_DICT,
        ):
            return responses
        if accept_format == CASJOBSDCONST.ACCEPT_LIST:
            columns = responses[0][CASJOBSDCONST.COLUMNS]
            dd = [d1 for d in responses for d1 in d[CASJOBSDCONST.DATA]]
            return columns, dd
        if accept_format in (
            CASJOBSDCONST.ACCEPT_PANDAS,
            CASJOBSDCONST.ACCEPT_PANDAS_CONCAT,
        ):
            dfs = [
                DataFrame(
                    d[CASJOBSDCONST.DATA],
                    columns=d[CASJOBSDCONST.COLUMNS],
                )
                for d in responses
            ]
            if len(dfs) == 1:
                return dfs[0]
            dfs = [df for df in dfs if not df.empty]
            if accept_format == CASJOBSDCONST.ACCEPT_PANDAS_CONCAT:
                return concat(dfs, ignore_index=True)
            return dfs
        return responses


class CasJobsUrllib3Client(CasJobsTask):
    """
    Execute queries against CasJobs RESTAPI using ``urllib3``.

    We optimize request to allow for use with ``urllib3`` and allow
    submission of a list of queries to be passed in parallel. This
    class will keep the connection pool open so that requests can
    be sent without setting up a new connection.

    .. danger::

        As noted throughout this module, this was not designed as a
        user facing module or as a replacement for the ``SciScript-Python``.
    """

    http = urllib3.PoolManager(
        maxsize=50,
        block=True,
        retries=urllib3.Retry(
            total=5,
            backoff_factor=0.1,
            # status_forcelist=[503],
            allowed_methods=["POST"],
            backoff_max=5,
        ),
    )
    """
    Creates a connection pool to allow storing the connection.

    Uses the urllib3.PoolManager with a ``maxsize`` of 50 and ``block``
    set to ``True``. Also applies default headers.
    """

    def _validate_response(self, response) -> None:
        """
        Validates that the response code for a request is 200.

        Will throw an error if response code is not valid.
        """
        astropathdb_logger.debug(response.status)
        if response.status == 200:
            return
        data = response.read(decode_content=True)
        astropathdb_logger.debug("Response data type: %s", type(data))
        if isinstance(data, bytes):
            try:
                data = orjson.loads(data)
            except orjson.JSONDecodeError:
                astropathdb_logger.warning(
                    "Failed to decode JSON %s", type(data)
                )
        if response.status == 503:
            raise CasJobsConnectionError(response.status, data)
        if response.status == 401 and not isSciServerComputeEnvironment():
            raise CasJobsConnectionRefusedError(response.status, data)
        raise CasJobsConnectionError(response.status, data)

    def execute_query_single(
        self,
        sql: str,
        context: Optional[str] = CASJOBSDCONST.DEFAULT_DATABASE,
        format: Optional[str] = CASJOBSDCONST.DEFAULT_RETURNTYPE,
        _futures: Optional[bool] = False,
        **_,
    ):
        """
        Executes synchronous SQL query in a CasJobs database context w/urllib3.

        Will return output with the specified ``format``. May benefit from
        removing the ?TaskName=self.get_taskname("executeQuery") at the end
        of the url, but it is in CasJobs and is unclear if it is needed.

        Args:
            sql: sql query
            context: database context
            format: The output return type. This is to used to define the accept
                header for the ``CasJobs`` request and to parse the output data.
                See :meth:`~.CasJobsTask.__format_to_accept_header` for valid
                output formats.
            _futures: Internal variable defining whether or not the request was
                submitted as a ``future`` . Setting this to ``True`` will not
                format the output data.

        Examples:
            >>> table = CasJobs.executeQuery(sql="select 1 as foo, 2 as bar",
                format="pandas", context="MyDB")

        .. seealso::

            CasJobs.submitJob, CasJobs.getTables, SkyServer.sqlSearch,
            :meth:`~.CasJobsUrllib3Client.execute_query_futures`
        """
        if not _futures:
            self.set_headers(accept_format=format)
        else:
            sleep(uniform(0, 0.25))  # jitter to avoid collisions
        try:
            tname = self.get_taskname("executeQuery")
            response = self.http.urlopen(
                "POST",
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
        except (
            urllib3.exceptions.HTTPError,
            CasJobsConnectionError,
            CasJobsConnectionRefusedError,
        ) as e:
            raise e
        finally:
            try:
                response.release_conn()
            except UnboundLocalError:
                pass

        #
        if _futures:
            return orjson.loads(data)[CASJOBSDCONST.RESULT][0]
        #
        return self._format_response(
            list(orjson.loads(data)[CASJOBSDCONST.RESULT]), format
        )

    def execute_query_futures(
        self,
        sql: list[str],
        context: Optional[str] = CASJOBSDCONST.DEFAULT_DATABASE,
        format: Optional[str] = CASJOBSDCONST.DEFAULT_RETURNTYPE,
        nthreads: Optional[int] = CASJOBSDCONST.DEFAULT_THREADS,
    ):
        """
        Executes a list of SQL queries in a CasJobs database context w/urllib3.

        Will return output with the specified ``format``. Will run the list of
        queries in parallel.

        Args:
            sql: sql query
            context: database context
            format: The output return type. This is to used to define the accept
                header for the ``CasJobs`` request and to parse the output data.
                See :meth:`~.CasJobsTask.__format_to_accept_header` for valid
                output formats.
            nthreads: Number of threads to use to run in parallel.

        Examples:
            >>> table = CasJobs.executeQuery(sql="select 1 as foo, 2 as bar",
                format="pandas", context="MyDB")

        .. seealso::

            CasJobs.submitJob, CasJobs.getTables, SkyServer.sqlSearch,
            :meth:`~.CasJobsUrllib3Client.execute_query_single`
        """
        self.set_headers(accept_format=format)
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
                    urllib3.exceptions.HTTPError,
                    CasJobsConnectionError,
                    CasJobsConnectionRefusedError,
                ) as e:
                    errors.append(e)
        #
        # Handle errors
        #
        if errors:
            raise CasJobsFuturesConnectionError(errors)
        return self._format_response(response_list, format)

    def execute_query(self, sql: Union[str, Iterable[str]], *args, **kwargs):
        """
        Executes SQL query in a CasJobs database context w/urllib3.

        Will return output with the specified ``format``. If a list is
        passed will run queries in parallel.

        Args:
            sql: sql query
            args: positional arguments for
                :meth:`~.CasJobsUrllib3Client.execute_query_single` or
                :meth:`~.CasJobsUrllib3Client.execute_query_futures`
            kwargs: keyword arguments for
                :meth:`~.CasJobsUrllib3Client.execute_query_single` or
                :meth:`~.CasJobsUrllib3Client.execute_query_futures`

        Examples:
            >>> table = CasJobs.executeQuery(sql="select 1 as foo, 2 as bar",
                format="pandas", context="MyDB")

        .. seealso::

            CasJobs.submitJob, CasJobs.getTables, SkyServer.sqlSearch,
            :meth:`~.CasJobsUrllib3Client.execute_query_futures`,
            :meth:`~.CasJobsUrllib3Client.execute_query_single`
        """
        if isinstance(sql, str):
            return self.execute_query_single(sql, *args, **kwargs)
        if not isinstance(sql, Iterable):
            raise InvalidSQLFormatError(sql)
        return self.execute_query_futures(sql, *args, **kwargs)


class SciBase:
    """Base class for working with the db.

    Class to create a login link to the database and other
    lowing lying interactions with CasJobs/database utilities.

    On initialization, gets the sciserver authentication key for a user.
    If no input is added the script checks for a
    '_/src/astropathdb/creds/sciserver_creds.txt'
    and expects the file to have two lines: username, and password.
    Optionally, one can input a ``username`` and ``password`` for the
    SciServer or a ``credentials_filename``.

    Args:
        database: the database to link to (default: ``'wsi01'``)
        username: the username for sciserver (default: ``None``)
        password: the password for sciserver (default: ``None``)
        credential_filename: the full path to a .txt file with the
            username and password on two lines of the file.
        db_connection: whether or not to build a database connection
    """

    def __init__(
        self,
        database: str = APDBREF.WSI01,
        username: Optional[str] = None,
        password: Optional[str] = None,
        credential_filename: Optional[Union[str, pathlib.Path]] = None,
        db_connection: Optional[Union[bool, CasJobsUrllib3Client]] = True,
    ):
        if db_connection in [None, True]:
            self.sci_login(username, password, credential_filename)
            self._casjobs_urllib3_pool = CasJobsUrllib3Client()
        else:
            self._casjobs_urllib3_pool = db_connection
        #
        self.__database = database
        self.__sql = APDBREF.SQL_QUERY
        self._sql_alchemy_contruct = None

    @property
    def sql(self) -> str:
        """
        This attribute stores the last run query.

        The attribute will store the string that was directly passed to the
        database. We can also set this attribute directly, with either a sql
        query as a string or an sqlalchemy construct, then run
        :meth:`~.SciBase.query`, without an ``sql`` argument, to pass the query
        to the database. In either case the attribute will revert to the string
        that was directly passed to the database.
        """
        return self.__sql

    @sql.setter
    def sql(self, value: str):
        self.__sql = value

    @property
    def database(self) -> str:
        """
        This stores the database to interact with.

        This is always used to stored the primary database. The property
        is set using a wrapper method :meth:`~.SciBase._database_setter`.
        See that method documentation for further details.
        """
        return self.__database

    @database.setter
    def database(self, value: str):
        self._database_setter(value)

    def _database_setter(self, value: str) -> None:
        """
        Sets the current active database for use.

        A separate setter method was used so that the setter can be overriden
        by child classes but we can still access the previous using
        ``super().database_setter(value)``.

        An alternative approach was to use @SciBase.database.setter in child
        classes to replace the setter, then access the intermediate parent
        setters using ``[parentclassname].database.fset(self, value)``. This had
        three draw backs: first, this creates a new property in the child
        class vs. modifying the existing parent property; second,
        we have to import SciBase and the intermediate parent (where
        the setter was last redefined); finally, pylint couldn't
        find the member and threw a warning. We use this logic
        for other properties as well and refer here for rationale.

        Args:
            value: the new database to link to
        """
        self.__database = value

    def sci_login(
        self,
        username: Optional[str] = None,
        password: Optional[str] = None,
        credential_filename: Optional[Union[str, pathlib.Path]] = None,
    ) -> None:
        """
        Method to login to the SciServer, can be used to reset the connection.

        If not in a SciServer compute environment, looks in order
        for username / password, creds file from input, creds file at default
        location ('_/src/astropathdb/creds/sciserver_creds.txt'), and if the
        connection was previously set. Returns an error if it fails.

        Args:
            username: the username for sciserver (default: None)
            password: the password for sciserver (default: None)
            credential_filename: the full path to a txt file with the
                username and password on two lines of the file.
        """
        if isSciServerComputeEnvironment():
            return
        #
        # if username & password was provided use it to login.
        #
        if username is not None and password is not None:
            Authentication.login(username, password)
            return
        #
        # if credential_filename was provided use that.
        #
        if credential_filename is not None:
            if isinstance(credential_filename, str):
                credential_filename = pathlib.Path(credential_filename)
            if not credential_filename.is_file():
                raise CredFileNotFoundError(credential_filename)
        else:  # or look in the default location for the file.
            here = pathlib.Path(__file__).parent
            credential_filename = here / APDBREF.CREDS_FILEPATH
        #
        # if creds file exists use it otherwise pass an error.
        #
        if credential_filename.is_file():
            with open(
                credential_filename, FCONST.READ_ONLY, encoding=FCONST.UTF_8
            ) as f:
                username = f.readline()
                password = f.readline()
            #
            Authentication.login(
                username.replace(
                    FCONST.NEWLINE_CHAR, SIDUSDCONST.EMPTY_STRING
                ).strip(),
                password.replace(
                    FCONST.NEWLINE_CHAR, SIDUSDCONST.EMPTY_STRING
                ).strip(),
            )
        #
        # finally check if we have already authenticated otherwise
        # raise an error, could use _getToken() but this makes it
        # easier to test.
        #
        if Authentication.token.value in (None, ""):
            raise InvalidCredsInputError()

    @staticmethod
    def __sql_compile(sql: ClauseElement) -> str:
        """
        Run the sqlalchemy compile method on an sql input and return it.

        Args:
            sql: The sqlalchemy construct.
        """
        return str(
            sql.compile(
                dialect=dialect(),
                compile_kwargs={SQLINCONST.LITERAL_BINDS: True},
            )
        )

    def __handle_sql(
        self,
        sql: Optional[Union[str, Iterable[str], ClauseElement]] = None,
    ) -> None:
        """
        Handle the sql argument for :meth:`~.SciBase.query`.

        Will get the sql statement from :attr:`~.SciBase.sql` if no statment
        is supplied. If the statement is not a string or iterable, we assume
        that it is an SQLAlchemy construct, we extract the string and store it
        in :attr:`~.SciBase.sql`.

        Args:
            sql: The sql statement as a string, list, or sqlalchemy construct.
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
    def _merge_queries(sql: list):
        """Merge a list of queries with ";" as the separator."""
        return ";".join(sql)

    def query(
        self,
        sql: Optional[Union[str, ClauseElement, Iterable[str]]] = None,
        long: Optional[bool] = False,
        db: Optional[str] = None,
        output_format: Optional[str] = CASJOBSDCONST.DEFAULT_RETURNTYPE,
        nthreads: Optional[int] = CASJOBSDCONST.DEFAULT_THREADS,
        _force_sciscript: Optional[bool] = False,
    ):
        """
        Queries a specified database with an input sql statement.

        The input ``sql`` can be a string, iterable (like a list or tuple),
        or an sqlalchemy construct. If ``sql`` is a string it is passed
        to ``CasJobs`` directly. If``sql`` is passed as an iterable, we
        assume these are a list of separate queries and queries are passed
        in parallel to ``CasJobs``. If ``sql`` is an sqlalchemy contruct it
        is converted to a string and passed to ``CasJobs``.

        Note:
            Passing queries as a list or by passing multiple queries separated
            by a ';' that all have output will improve the return speed of
            the query. However, the return speed will always be dependent on
            the client's internet speed.

        Once queries the data is parsed based on the ``output_format``
        argument. By default, the data is parsed into a pandas dataframe.
        If more that one query returns output, the data is parsed into a list
        of dataframes. See below for other format options.

        Valid ``output_format`` inputs:
            - "pandas": For a single with output, formats as a dataframe.
              If multiple queries with output are passed (joined by ';') will
              output a list of dataframes.
            - "json": outputs a json dictionary.
            - "dict": same as "json"
            - "list": A list of two where the first dim is the columns and
              the second is the data for the output queries. To use this
              all queries must have the same output columns.
            - "pandas_concat": If multiple queries without put are passed
              (joined by ';'), this will concatenate the final dataframes.
              To use this all queries must have the same output columns.
            - "csv": See the ``SciScript-Python`` for more details. This option
              is not supported by this package and may lead to unexpected
              results. Please use the ``_force_sciscript`` option.
            - "readable": See the ``SciScript-Python`` for more details. This
              option is not supported by this package and may lead to
              unexpected results. Please use the ``_force_sciscript`` option.
            - "StringIO": See the ``SciScript-Python`` for more details. This
              option is not supported by this package and may lead to
              unexpected results. Please use the ``_force_sciscript`` option.
            - "fits": See the ``SciScript-Python`` for more details. This
              option is not supported by this package and may lead to
              unexpected results. Please use the ``_force_sciscript`` option.
            - "BytesIO": See the ``SciScript-Python`` for more details. This
              option is not supported by this package and may lead to
              unexpected results. Please use the ``_force_sciscript`` option.

        Note:
            We allow for an option to use a 'long' ``CasJobs`` query. The 'long'
            query through ``CasJobs`` has some subtle intricacies. 'long'
            queries should be used when the computation time of the query is
            longer than normal. Results must be stored in a table in 'MyDB' and
            retrieved by a later query. See the ``CasJobs`` documentation for
            more details on how to run long queries, check on/wait for queries,
            and cancel long queries.

        Note:
            An implementation of ``SciScript-Python`` has been recreated with
            some performance improvements in this package and to allow parallel
            running of queries for retrieval of larger data chuncks faster. This
            implementation is still experimental and may lead to errors. To use
            the ``SciScript-Python`` set ``_force_sciscript`` to ``True``.

        Args:
            sql: The sql statement to use.
            long: Logical to use a long cas jobs query or not
                (default = ``FALSE`` )
            db: Database context (example: "MyDB").
            output_format: The output format for the data, valid
                entries are 'pandas', 'list', 'json' as well as the other
                formats accepted by the ``Cas.Jobs`` python script.
            nthreads: Number of threads to use when running parallel queries
                to the database by passing a list of queries.
            _force_sciscript: Force using the ``SciScript-Python`` API to run
                the query vs the internal methods. Will be removed.

        Returns:
            The output query results in the specified formatting.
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
            job_id = cj.submitJob(sql, context=db)
            df = cj.waitForJob(job_id, verbose=False)
        elif _force_sciscript:
            df = cj.executeQuery(sql, context=db, format=output_format)
        else:
            df = self._casjobs_urllib3_pool.execute_query(
                sql,
                context=db,
                format=output_format,
                nthreads=nthreads,
            )
        end = time()
        astropathdb_logger.debug("finish sql: %s", round(end - start, 2))
        return df

    def print_sql(
        self,
        sql: Optional[Union[str, ClauseElement, Iterable[str]]] = None,
        construct: Optional[bool] = False,
        as_string: Optional[bool] = False,
    ) -> None:
        """
        Print the sql statement to the console.

        Will get the sql statement from :attr:`~.SciBase.sql` if no
        statment is applied.

        Args:
            sql: The sql statement to use as a string or sqlalchemy
                construct.
            construct: If the sql statement is an sqlalchemy construct
                should it be parsed or printed as is.
            as_string: Should the sql be returned as a string or printed
                directly to std out.
        """
        if sql is None:
            if self._sql_alchemy_contruct is not None:
                sql = self._sql_alchemy_contruct
            else:
                sql = self.sql
        if not construct and not isinstance(sql, Iterable):
            sql = self.__sql_compile(sql)
        #
        if as_string:
            return sql
        #
        print(str(sql))
        return None
        #

    @staticmethod
    def dbstring(sql_str: str) -> str:
        """
        A helper function that wraps quotes to a string.

        This can be used for passing strings into the sql statement.

        Args:
            sql_str: A string to add quotes to.
        """
        return f"'{sql_str}'"

    @staticmethod
    def convert_to_geom(df, geometry_id: str) -> GeoDataFrame:
        """
        Convert :class:`~pandas.DataFrame` to :class:`~geopandas.GeoDataFrame`.

        ``geometry`` data types can only be returned from the database as
        either a ``string`` or as ``binary``, using the ``mssql`` methods
        ``.STAsText()`` or ``.STAsBinary()`` to convert respectively.

        :meth:`~.SciBase.convert_to_geom` then detects if the ``geometry_id``
        column from the query result is a ``string`` or a ``string`` returned
        in ``binary`` formatting. Next, it appropriately converts the data
        type to a :class:`~geopandas.GeoSeries` using ``shapely.wkb.loads``
        or ``shapely.wkt.loads`` and appends the rest of the queries columns
        to return a :class:`~geopandas.GeoDataFrame`.

        Note:
            Empty geometries will be removed before returning.

        Args:
            df: The input data frame.
            geometry_id: The column name with the geoseries data, will be
                converted to column named 'geometry' and removed. Name
                cannot be 'geometry'

        .. seealso::

            :meth:`~.SciBase.gquery`:
                - For implementation
        """
        astropathdb_logger.debug("start annotation conversion")
        #
        if geometry_id == "geometry":
            raise ValueError("geometry_id cannot equal geometry")
        #
        if isinstance(df, list):
            df = concat(df, ignore_index=True)
        #
        if df[geometry_id].iloc[0][0:2] == "0x":
            geometries = from_wkb(
                [bytes.fromhex(x[2:]) for x in df[geometry_id]]
            )
            gdf = GeoDataFrame(
                df.drop(columns=geometry_id), geometry=geometries
            )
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
        self,
        *args,
        geometry_id: Optional[str] = APDBREF.GEOM_WKT_NAME,
        **kwargs,
    ) -> Union[DataFrame, GeoDataFrame]:
        """
        Run :meth:`~.SciBase.query` and convert the id to a geometry type.

        Passes the resultant query output to :meth:`~.SciBase.convert_to_geom`,
        which converts the output query to a :class:`~geopandas.GeoDataFrame`
        using the ``geometry_id`` to specify the name of the ``geometry`` key.

        Note:
            ``geometry`` data types can only be returned from the database
            as either a ``string`` or as ``binary``.
            :meth:`~.SciBase.convert_to_geom` then converts the data type
            to a :class:`~geopandas.GeoSeries`.

        Note:
            Empty geometries will be removed before returning.

        Args:
            *args: Positional arguments for :meth:`~.SciBase.query`.
            geometry_id: Argument to specify the name of the geometry column
                (Defaults to 'wkt'). If ``None`` query will be returned normal.
            **kwargs: keyword arguments for :meth:`~.SciBase.query`

        .. seealso::

            :meth:`~.SciBase.query`:
                - For details on the query implementation.
            :meth:`~.SciBase.convert_to_geom`:
                - For details on converting the resultant query to
                  a :class:`~geopandas.GeoDataFrame`.
        """
        if geometry_id is None:
            return self.query(*args, **kwargs)
        return self.convert_to_geom(self.query(*args, **kwargs), geometry_id)

    def _get_sql_table(self, table_name: str) -> DataFrame:
        """
        Selects a specified table from a database.

        Converts all column names to lowercase.

        Args:
            table_name: the name of the table to pull
        """
        df = self.query(f"{SQLQCONST.SELECT_STAR_FROM}{table_name}")
        df.columns = map(str.lower, df.columns)
        return df


class DirectDBConnection:
    """
    create a direct connection to the database.

    Specifically helpful when we need to write a table to the database.
    More advanced permissions are needed for this.
    """

    def __init__(self):
        self.dbengine = None
        self.dbmeta = None
        self.creds = dict.fromkeys({"username", "password", "IP", "port"})

    def open_connection(self, database="test"):
        """
        create a direct database connection and return the engine as well as
        the meta data object for that database.

        Args:
            creds: a dictionary with username, password, IP and port
            database: database to connect to
        """
        self.dbengine = create_engine(
            f"""mssql+pymssql://{self.creds['username']}:{
                self.creds['password']}@{self.creds['IP']}:{
                self.creds['port']}/{database}""",
        )
        self.dbmeta = MetaData()
        self.dbmeta.reflect(bind=self.dbengine)

    def write_to_database(
        self, data, table_name, if_exists="append", index=False
    ):
        """
        write data to the database

        Args:
            data: the data to write
            table_name: the table name to write to
            if_exists: how to handle the write if the table already exists
            index: whether or not to create an index on the table
        """
        if self.dbengine is None:
            self.open_connection()
        #
        if isinstance(data, GeoDataFrame):
            data = GeoDataFrame.to_wkt(data)
        #
        data.to_sql(
            name=table_name, con=self.dbengine, if_exists=if_exists, index=index
        )
