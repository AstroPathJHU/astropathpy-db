# pylint: disable=redefined-builtin
"""
An extension for the ``SciScript-Python`` interface with ``CasJobs``.

This module was NOT designed to be used directly by users or as a replacement
for ``SciScript-Python``. This module is used internally by :class:`.SciBase`
to optimize queries. It is highly recommended that you use that class or its
child classes for querying the databases. For queries not related to
``AstroPath`` data please use the ``SciScript-Python``.
"""

import asyncio
from collections.abc import Iterable
from concurrent import futures
import sys
from typing import Union, Optional

import aiohttp
from IPython import get_ipython
import nest_asyncio
import orjson
import pandas
import urllib3

from SciServer import Authentication
from SciServer import Config


def _join_str(*args, sep: str = " ") -> str:
    """
    Join a lists of strings

    Args:
        args: Strings to join.
        sep: What to use to separate the strings.

    Returns:
        A joined string.
    """
    return sep.join(args)


class CASJOBSDCONST:  # pylint: disable=too-few-public-methods
    """
    General data constants for submitting requests to ``CasJobs``
    """

    JOB_ID = "<job_id>"
    TABLENAME_ID = "<tablename>"
    HTTP_CODE_ID = "<code>"
    CONTEXT_ID = "<context>"
    TASKNAME_ID = "<taskname>"
    #
    DEFAULT_THREADS = 25
    DEFAULT_DATABASE = "MyDB"
    #
    # custom and default accept output formats
    #
    # for "application/json+array"
    #
    ACCEPT_PANDAS = "pandas"
    ACCEPT_JSON = "json"
    ACCEPT_DICT = "dict"
    ACCEPT_LIST = "list"
    ACCEPT_PANDAS_CONCAT = "pandas_concat"
    #
    ACCEPT_AS_JSON_ARRAY = (
        ACCEPT_PANDAS,
        ACCEPT_JSON,
        ACCEPT_DICT,
        ACCEPT_LIST,
        ACCEPT_PANDAS_CONCAT,
        "application/json+array",
    )
    #
    # for "text/plain"
    #
    ACCEPT_CSV = "csv"
    ACCEPT_READABLE = "readable"
    ACCEPT_STRINGIO = "StringIO"
    ACCEPT_AS_TEXT = (ACCEPT_CSV, ACCEPT_READABLE, ACCEPT_STRINGIO)
    #
    # for "application/fits
    #
    ACCEPT_FITS = "fits"
    ACCEPT_BYTESIO = "BytesIO"
    ACCEPT_AS_FITS = (
        ACCEPT_FITS,
        ACCEPT_BYTESIO,
    )
    #
    DEFAULT_RETURNTYPE = ACCEPT_PANDAS
    #
    # For CasJobs input variables and fields
    #
    SCISCRIPT_PYTHON = "SciScript-Python.CasJobs."
    SCISCRIPT_PYTHON_COMPUTE = f"Compute.{SCISCRIPT_PYTHON}"
    TASKNAME = "TaskName"
    QUERY = "Query"
    #
    # CasJobs header contents
    #
    X_AUTH_TOKEN = "X-Auth-Token"
    CONTENT_TYPE = "Content-Type"
    CONTENT_JSON = "application/json"
    ACCEPT = "Accept"
    #
    # CasJobs return fields
    #
    RESULT = "Result"
    COLUMNS = "Columns"
    DATA = "Data"
    #


class CASJOBSEXCEPT:  # pylint: disable=too-few-public-methods
    """
    Exception strings from ``SciScript-Python``
    """

    LOGIN_ERROR = "User token is not defined. First log into SciServer."
    ILLEGAL_FORMAT_ERROR = _join_str(
        "Error when executing query. Illegal format parameter specification: "
    )
    EXECUTE_QUERY_ERROR = "Error when executing query."
    HTTP_ERROR = _join_str(
        "Http Response from CasJobs API",
        f"returned status code {CASJOBSDCONST.HTTP_CODE_ID}:\n",
    )
    SESSION_NOT_CLOSED = "Http session from CasJobs API did not close"
    ILLEGAL_SQL_ERROR = _join_str(
        "Error when executing query. Illegal sql format specification",
        "Format must be a string or Iterable.",
    )
    STALE_TOKEN_ERROR = _join_str(
        "\nResponse indicates a stale authentication token.",
        "The token has been reset, please try to login again.",
        "\nEither using CasJobs.Authentication or by building a",
        "new astropathdb class object with appropriate credentials input.",
    )


class CasJobsTask:
    """
    Builds various ``CasJobs`` header formats and handles responses.

    Most logic is simplified and reused from the ``SciScript-Python``.
    This is NOT a user facing class, use :class:`.CasJobsAsync` and
    :class:`.CasJobsUrllib3` to submit low level requests with this API.
    Preferably, please use :class:`.SciBase` or the higher level classes.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._headers: dict = {
            CASJOBSDCONST.CONTENT_TYPE: CASJOBSDCONST.CONTENT_JSON
        }
        """
        Headers for the ``CasJobs`` request.

        Per documentation ``Content_Type`` is always specified as
        'application/json'. Other fields are updated by
        :meth:`~.CasJobsTask.set_headers` before each request.
        """

    @staticmethod
    def get_token() -> str:
        """
        Gets the token and validates that it is not empty.

        Returns:
            The authentication token from Authentication.getToken
        """
        token = Authentication.getToken()
        if token is None or token == "":
            raise ValueError(CASJOBSEXCEPT.LOGIN_ERROR)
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
        if Config.isSciServerComputeEnvironment():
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
        raise ValueError(
            CASJOBSEXCEPT.ILLEGAL_FORMAT_ERROR + str(accept_format)
        )

    def set_headers(
        self, token: str, accept_format: Optional[str] = None
    ) -> None:
        """
        Updates the :attr:`~.CasJobsTask._headers` for next http requests.

        This adds keys 'X-Auth-Token' (value= ``token``) and if an
        ``accept_format`` is passed, will parse that format
        with :meth:`~.CasJobsTask.__format_to_accept_header` and add to
        an 'Accept' key.

        Args:
            token: Authentication.login token
            accept_format: An accept format to use for the header. This
                specifies the output type. See
                :meth:`~.CasJobsTask.__format_to_accept_header` for valid
                output formats.
        """
        self._headers[CASJOBSDCONST.X_AUTH_TOKEN] = token
        self._headers["Content-Encoding"] = "gzip"
        #
        if accept_format is not None:
            self._headers[CASJOBSDCONST.ACCEPT] = (
                self.__format_to_accept_header(accept_format)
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
                pandas.DataFrame(
                    d[CASJOBSDCONST.DATA],
                    columns=d[CASJOBSDCONST.COLUMNS],
                )
                for d in responses
            ]
            if len(dfs) == 1:
                return dfs[0]
            if accept_format == CASJOBSDCONST.ACCEPT_PANDAS_CONCAT:
                return pandas.concat(dfs, ignore_index=True)
            return dfs
        return responses


class CasJobsAsync(CasJobsTask):
    """
    Execute list of queries against CasJobs RESTAPI using async.

    Danger:
        These methods are experimental and may be changed or removed in the
        future and documentation may not be up to date.

    Note:
        The primary issue with running queries this way was that
        ``asyncio`` is not designed to be run nested inside non ``asyncio``
        code. Since we do not need very much ``async`` code it is impractical
        to covert everything to ``async``. To make ``asyncio`` code run this
        way, the ``nest_asyncio`` library was applied. However, the trouble
        with this was if the queries were very large or took a long time to run
        they would still return without having finished. The issue is described
        on stack overflow here https://stackoverflow.com/a/64449908.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.establish_pool()

    def establish_pool(self):
        """
        Creates a connection pool to allow storing the connection.
        """
        self.set_headers(self.get_token(), accept_format="json")
        #
        self.http = {
            "base_url": Config.SkyServerWSurl,
            "headers": self._headers,
            "connector": None,
            "json_serialize": orjson.loads,
        }
        #

    def _establish_connector(self):
        """
        Check if connector pool has been established
        """
        if self.http["connector"] is None:
            self.http["connector"] = aiohttp.TCPConnector(
                limit=500, use_dns_cache=True
            )

    @staticmethod
    async def __async_validate_response_status(response):
        if response.status != 200:
            raise ValueError(
                _join_str(
                    CASJOBSEXCEPT.EXECUTE_QUERY_ERROR,
                    CASJOBSEXCEPT.HTTP_ERROR.replace(
                        CASJOBSDCONST.HTTP_CODE_ID,
                        str(response.status),
                    ),
                    await response.text(),
                )
            )

    async def __async_post_request(self, session, url, data, task_name):
        async with session.post(
            url, data=self.format_data(data, task_name)
        ) as resp:
            await self.__async_validate_response_status(resp)
            response_json = await resp.json()
            return response_json[CASJOBSDCONST.RESULT][0]

    async def __async_post_requests(self, url, datas, task_name):
        #
        async with aiohttp.ClientSession(
            base_url=self.http["base_url"],
            headers=self.http["headers"],
            connector=self.http["connector"],
            json_serialize=self.http["json_serialize"],
            connector_owner=False,
        ) as session:
            tasks = [
                self.__async_post_request(
                    session,
                    url,
                    data,
                    task_name,
                )
                for data in datas
            ]
            responses = await asyncio.gather(*tasks)
        #
        if not session.closed:
            raise ValueError(CASJOBSEXCEPT.SESSION_NOT_CLOSED)
        #
        return responses

    def __prepare_for_async(self):
        #
        # if platform.system() == "Windows":
        #
        #    if not isinstance(
        #        asyncio.get_event_loop_policy(),
        #        asyncio.WindowsSelectorEventLoopPolicy,
        #    ):
        #        asyncio.set_event_loop_policy(
        #            asyncio.WindowsSelectorEventLoopPolicy()
        #        )
        #
        if get_ipython() and hasattr(get_ipython(), "kernel"):
            nest_asyncio.apply()
        #
        self._establish_connector()
        #

    def execute_query(
        self,
        sql: Union[str, list[str]],
        context: Optional[str] = CASJOBSDCONST.DEFAULT_DATABASE,
        format: Optional[str] = CASJOBSDCONST.DEFAULT_RETURNTYPE,
    ):
        """
        Executes asynchronous SQL queries in a CasJobs database context.

        The list of queries should have the same output column headers.
        To get tables with different columns, concatenate the list with
        ';' separating them and pass to ``SciScript-Python`` methods.

        Will return the output with the specified ``format``.

        Args:
            sql: sql query
            context: database context
            format: The format to used to define the accept header for the
                ``CasJobs`` request and to parse the output data. Essentially,
                specifies the output type. See
                :meth:`~.CasJobsTask.__format_to_accept_header` for valid
                output formats.

        Examples:
            >>> table = CasJobs.executeQuery(sql="select 1 as foo, 2 as bar",
                format="pandas", context="MyDB")

        SeeAlso:
            CasJobs.submitJob, CasJobs.getTables, SkyServer.sqlSearch
        """
        #
        #
        if isinstance(sql, str):
            sql = [sql]
        #
        self.__prepare_for_async()
        #
        responses = asyncio.run(
            self.__async_post_requests(
                url="/CasJobs/RestApi/contexts/" + context + "/query",
                datas=sql,
                task_name=self.get_taskname("executeQuery"),
            )
        )
        #
        return self._format_response(responses, format)


class CasJobsUrllib3(CasJobsTask):
    """
    Execute queries against CasJobs RESTAPI using ``urllib3``.

    We optimize request to allow for use with ``urllib3`` and allow
    submission of a list of queries to be passed in parallel. This
    class will keep the connection pool open so that requests can
    be sent without setting up a new connection.

    Danger:
        As noted throughout this module, this was not designed as a
        user facing module or as a replacement for the ``SciScript-Python``.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.establish_pool()

    def establish_pool(self, accept_format: Optional[str] = "json") -> None:
        """
        Creates a connection pool to allow storing the connection.

        Uses the urllib3.PoolManager with a ``maxsize`` of 50 and ``block``
        set to ``True``. Also applies default headers.
        """
        self.set_headers(self.get_token(), accept_format=accept_format)
        self.http = urllib3.PoolManager(
            maxsize=50, block=True, headers=self._headers
        )

    def _validate_headers(self, accept_format):
        """
        Validates that the formatting is set up correctly for the headers.

        Updates them if needed.
        """
        if accept_format not in CASJOBSDCONST.ACCEPT_AS_JSON_ARRAY:
            self.establish_pool(accept_format)
        elif self._headers[CASJOBSDCONST.ACCEPT] != "application/json+array":
            self.establish_pool(accept_format)

    @staticmethod
    def _handle_stale_token() -> None:
        """
        If 'Unauthorized' error is thrown in the response the token is stale.

        We remove the token from the sys args and set the python instance
        to ``None``.
        """
        for arg in sys.argv:
            if arg.startswith(Authentication.identArgIdentifier()):
                sys.argv.remove(arg)
        Authentication.token.value = None

    @staticmethod
    def _validate_response(response) -> None:
        """
        Validates that the response code for a request is 200.

        Will throw an error if response code is not valid.
        """
        if response.status != 200:
            #
            #  If 'Unauthorized' error is thrown in the response the token is
            # stale. We remove the token from the sys args and set the python
            # instance to ``None``, then pass an error.
            #
            isstale = ""
            if (
                response.status == 401
                and Config.isSciServerComputeEnvironment()
            ):
                for arg in sys.argv:
                    if arg.startswith(Authentication.identArgIdentifier()):
                        sys.argv.remove(arg)
                Authentication.token.value = None
                isstale = CASJOBSEXCEPT.STALE_TOKEN_ERROR
            #
            raise ValueError(
                _join_str(
                    CASJOBSEXCEPT.EXECUTE_QUERY_ERROR,
                    CASJOBSEXCEPT.HTTP_ERROR.replace(
                        CASJOBSDCONST.HTTP_CODE_ID,
                        str(response.status),
                    ),
                    response.data.decode(),
                    isstale,
                )
            )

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

        Will return output with the specified ``format``.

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

        SeeAlso:
            CasJobs.submitJob, CasJobs.getTables, SkyServer.sqlSearch,
            :meth:`~.CasJobsUrllib3.execute_query_futures`
        """
        if not _futures:
            self._validate_headers(format)

        response = self.http.urlopen(
            "POST",
            f"{Config.SkyServerWSurl}/CasJobs/RestApi/contexts/{context}/query",
            body=self.format_data(sql, self.get_taskname("executeQuery")),
        )
        #
        self._validate_response(response)
        #
        if _futures:
            return orjson.loads(response.data)[CASJOBSDCONST.RESULT][0]
        #
        return self._format_response(
            list(orjson.loads(response.data)[CASJOBSDCONST.RESULT]),
            format,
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

        SeeAlso:
            CasJobs.submitJob, CasJobs.getTables, SkyServer.sqlSearch,
            :meth:`~.CasJobsUrllib3.execute_query_single`
        """
        self._validate_headers(format)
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
            response_list = [
                response.result()
                for response in futures.as_completed(responses)
            ]
        #
        return self._format_response(response_list, format)

    def execute_query(self, sql: Union[str, Iterable[str]], *args, **kwargs):
        """
        Executes SQL query in a CasJobs database context w/urllib3.

        Will return output with the specified ``format``. If a list is
        passed will run queries in parallel.

        Args:
            sql: sql query
            args: positional arguments for
                :meth:`~.CasJobsUrllib3.execute_query_single` or
                :meth:`~.CasJobsUrllib3.execute_query_futures`
            kwargs: keyword arguments for
                :meth:`~.CasJobsUrllib3.execute_query_single` or
                :meth:`~.CasJobsUrllib3.execute_query_futures`

        Examples:
            >>> table = CasJobs.executeQuery(sql="select 1 as foo, 2 as bar",
                format="pandas", context="MyDB")

        SeeAlso:
            CasJobs.submitJob, CasJobs.getTables, SkyServer.sqlSearch,
            :meth:`~.CasJobsUrllib3.execute_query_futures`,
            :meth:`~.CasJobsUrllib3.execute_query_single`
        """
        if isinstance(sql, str):
            return self.execute_query_single(sql, *args, **kwargs)
        if not isinstance(sql, Iterable):
            raise ValueError(CASJOBSEXCEPT.ILLEGAL_SQL_ERROR)
        return self.execute_query_futures(sql, *args, **kwargs)
