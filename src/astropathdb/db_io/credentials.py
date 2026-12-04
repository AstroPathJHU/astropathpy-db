"""Internal credential resolution, SciScript session activation, and keyring persistence."""

from __future__ import annotations

import contextlib
import json
import os
import warnings
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from typing import TYPE_CHECKING, Literal, get_args

from dotenv.parser import parse_stream
from SciServer import Authentication
from SciServer.Config import isSciServerComputeEnvironment
from sidus.io._utils import PathUtils
from sidus.logging._log_constants import LOGDEFS

from astropathdb.logging._log_constants import WARN
from astropathdb.logging.exceptions import (
    AstroPathAuthenticationError,
    AstroPathAuthenticationInputError,
    AstroPathCredentialDependencyError,
    AstroPathCredentialsError,
    AstroPathCredentialStorageError,
    CasJobsLoginError,
)
from astropathdb.shared._constants import APDBREF

if TYPE_CHECKING:
    from keyring.backend import KeyringBackend

_FIELDS = ("username", "password", "token")

CredentialStore = Literal["env", "keyring", "both"]


def active_token() -> str | None:
    """Get the token SciScript sends with requests, or ``None`` without a session.

    SciScript's missing-token warnings are ignored because a missing session is
    reported by the caller; an empty token counts as missing.

    Returns:
        The authentication token from ``Authentication.getToken``, or ``None``.
    """
    with warnings.catch_warnings():
        warnings.filterwarnings(LOGDEFS.IGNORE, message=WARN.CASJOBS_ERROR)
        token = Authentication.getToken()
    return token or None


@dataclass(frozen=True, repr=False)
class Credentials:
    """Transient authentication fields whose representation excludes secrets.

    ``reuse_token`` marks the existing SciScript session; all other token sources
    require registration even when their values match that session.
    """

    username: str | None = None
    password: str | None = None
    token: str | None = None
    reuse_token: bool = False


class CredentialManager(PathUtils):
    """Select one credential source and complete only its own account via keyring."""

    def __init__(self, store: CredentialStore | None = None) -> None:
        if store is not None and store not in get_args(CredentialStore):
            msg = "store must be 'env', 'keyring', 'both', or None"
            raise AstroPathAuthenticationInputError(msg)
        self._store = store
        self._backend: KeyringBackend | None = None
        self._backend_error: type[Exception] = Exception

    @staticmethod
    def _environment_value(name: str) -> str | None:
        """Treat empty environment values as absent while preserving nonempty values."""
        value = os.environ.get(name)
        return value if value and value.strip() else None

    @staticmethod
    def _read_dotenv(contents: str) -> dict[str, str | None]:
        """Parse dotenv fields in one pass, rejecting a partially parsed file."""
        bindings = list(parse_stream(StringIO(contents)))
        if any(binding.error for binding in bindings):
            msg = "could not parse credential dotenv file"
            raise AstroPathAuthenticationInputError(msg)
        values = {binding.key: binding.value for binding in bindings if binding.key}
        return {name: values.get(f"ASTROPATHDB_{name.upper()}") for name in _FIELDS}

    @staticmethod
    def _read_json(contents: str) -> dict[str, str | None]:
        """Parse a JSON object whose credential fields are strings or null."""
        fields = json.loads(contents)
        if not isinstance(fields, dict):
            msg = "credentials require a JSON object"
            raise AstroPathAuthenticationInputError(msg)
        values = {name: fields.get(name) for name in _FIELDS}
        if not all(isinstance(value, str | None) for value in values.values()):
            msg = "credential fields must be strings"
            raise AstroPathAuthenticationInputError(msg)
        return values

    @staticmethod
    def _read_text(contents: str) -> dict[str, str | None]:
        """Parse the legacy username and password lines, stripping each."""
        lines = contents.splitlines()
        required_lines = 2
        if len(lines) < required_lines:
            msg = "text credentials require two lines"
            raise AstroPathAuthenticationInputError(msg)
        return {"username": lines[0].strip(), "password": lines[1].strip(), "token": None}

    @staticmethod
    def _activate(credentials: Credentials) -> str | None:
        """Register the selected credentials with SciScript, returning its active token.

        A reused token is returned without a request. Raw SciScript errors are
        replaced because they can carry the password or response body.
        """
        if credentials.reuse_token:
            return credentials.token
        if not credentials.token and not (credentials.username and credentials.password):
            raise AstroPathCredentialsError
        try:
            if credentials.token:
                Authentication.setToken(credentials.token)
                return credentials.token
            return Authentication.login(credentials.username, credentials.password)
        except Exception:  # noqa: BLE001 - SciScript raises untyped errors with secrets
            raise AstroPathAuthenticationError from None

    @property
    def stores_keyring(self) -> bool:
        """Whether a successful login saves the resolved pair to keyring."""
        return self._store in {"keyring", "both"}

    def _keyring(self, *, required: bool) -> KeyringBackend | None:
        """Select an available backend once, so a later save uses the checked backend."""
        if self._backend is None:
            try:
                # pylint: disable=import-outside-toplevel
                import keyring  # noqa: PLC0415 - optional dependency, loaded on demand
            except ImportError:
                keyring = None
            backend = keyring.get_keyring() if keyring is not None else None
            if backend is not None and backend.priority > 0:
                self._backend, self._backend_error = backend, keyring.errors.KeyringError
        if self._backend is None and required:
            msg = "install astropathdb[keyring] and configure an available keyring backend"
            raise AstroPathCredentialDependencyError(msg)
        return self._backend

    def _stored_password(self, username: str) -> str | None:
        """Return this account's keyring password; an inaccessible keyring has none."""
        backend = self._keyring(required=False)
        if backend is None:
            return None
        with contextlib.suppress(self._backend_error):
            return backend.get_password("astropathdb", username) or None
        return None

    def _credentials(
        self,
        username: str | None = None,
        password: str | None = None,
        token: str | None = None,
    ) -> Credentials:
        """Prefer the source's token, otherwise complete its own account's password."""
        if token and token.strip():
            return Credentials(token=token)
        if not (username and username.strip()):
            msg = "a nonempty username or token is required"
            raise AstroPathAuthenticationInputError(msg)
        return Credentials(
            username=username, password=password or self._stored_password(username)
        )

    def _read_file(self, path: str | Path) -> Credentials:
        """Parse an existing credential file by its suffix without logging its contents."""
        path = self._resolve_relative_path(input_path=path, validate=True)
        parsers = {
            ".env": self._read_dotenv,
            ".json": self._read_json,
            ".txt": self._read_text,
        }
        parser = parsers.get(path.suffix or path.name)
        if parser is None:
            msg = "unsupported credential file extension"
            raise AstroPathAuthenticationInputError(msg)
        fields = parser(path.read_text(encoding="utf-8"))
        if not any(fields.values()):
            raise AstroPathCredentialsError
        return self._credentials(**fields)

    def resolve(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        token: str | None = None,
        credential_filename: str | Path | None = None,
        existing_token: str | None = None,
    ) -> Credentials:
        """Resolve the first selected source; never fall through after selecting an account."""
        if username is not None and password:
            return self._credentials(username, password)
        if credential_filename is not None:
            return self._read_file(credential_filename)
        if any(value is not None for value in (username, password, token)):
            return self._credentials(username, password, token)
        #
        token = self._environment_value("ASTROPATHDB_TOKEN")
        if token:
            return Credentials(token=token)
        if existing_token:
            return Credentials(token=existing_token, reuse_token=True)
        filename = self._environment_value("ASTROPATHDB_CREDENTIALS_FILE")
        if filename:
            return self._read_file(filename)
        username = self._environment_value("ASTROPATHDB_USERNAME")
        password = self._environment_value("ASTROPATHDB_PASSWORD")
        if username or password:
            return self._credentials(username, password)
        legacy = Path(__file__).parent / APDBREF.CREDS_FILEPATH
        return self._read_file(legacy) if legacy.is_file() else Credentials()

    def check_store(self, credentials: Credentials) -> None:
        """Preflight keyring storage before authentication changes process state."""
        if not self.stores_keyring:
            return
        if not credentials.username or not credentials.password:
            msg = "store='keyring' requires a complete resolved username/password pair"
            raise AstroPathAuthenticationInputError(msg)
        self._keyring(required=True)

    def save(self, credentials: Credentials, token: str) -> None:
        """Store an authenticated session; a failed keyring write prevents token export."""
        if self.stores_keyring:
            backend = self._keyring(required=True)
            try:
                backend.set_password("astropathdb", credentials.username, credentials.password)
            except self._backend_error:
                raise AstroPathCredentialStorageError from None
        if self._store in {"env", "both"}:
            os.environ["ASTROPATHDB_TOKEN"] = token

    def login(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        token: str | None = None,
        credential_filename: str | Path | None = None,
    ) -> str:
        """Select, activate, and store one SciScript session, returning its token.

        Compute reuses its managed session. Elsewhere, explicit inputs are resolved
        without the existing session, which only a bare call may reuse; ``token``
        registers an explicit token without a login request. The manager's ``store``
        is checked before activation changes process state and written after it.

        Raises:
            CasJobsLoginError: No active token was obtained.
        """
        explicit = any(
            value is not None for value in (username, password, credential_filename, token)
        )
        if isSciServerComputeEnvironment():
            credentials = Credentials(token=active_token(), reuse_token=True)
        else:
            credentials = self.resolve(
                username,
                password,
                token=token,
                credential_filename=credential_filename,
                existing_token=None if explicit else active_token(),
            )
        self.check_store(credentials)
        active = self._activate(credentials)
        if not active:
            raise CasJobsLoginError
        self.save(credentials, active)
        return active
