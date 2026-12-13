"""Client for the ``CasJobs`` REST API, its request headers, and its responses."""

import contextlib
import ssl
from collections.abc import Iterable, Sequence
from concurrent import futures
from http import HTTPStatus
from random import uniform
from time import sleep

import certifi
import orjson
import pandas as pd
import truststore
import urllib3
from SciServer.Config import CasJobsRESTUri, isSciServerComputeEnvironment
from urllib3.response import BaseHTTPResponse

from astropathdb.db_io._sciserver.credentials import active_token
from astropathdb.logging.astropathdb_logging import astropathdb_logger
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    CasJobsFuturesConnectionError,
    CasJobsInvalidFormatError,
    CasJobsLoginError,
    CasJobsRequestError,
    InvalidSQLFormatError,
)
from astropathdb.shared._constants import CASJOBSDCONST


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

    def _validate_response(self, response: BaseHTTPResponse) -> None:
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
