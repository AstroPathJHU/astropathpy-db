"""Create docstrings for inherited classes kwargs.

Logic is from matplotlib\\:
https://github.com/matplotlib/matplotlib/blob/main/lib/matplotlib/_docstring.py
"""

from textwrap import indent
from typing import ClassVar

from sidus.shared._docs._docstring import _KwdocLoader, _KwdocSubstitution


class _SciBaseKwdocLoader(_KwdocLoader):
    _base_class_ids: ClassVar[str] = ["astropathdb.db_io.dbconnect.SciBase"]


FILTER_ARGS_NOTE = """
``func_filter`` args:
    - val or <func_name>: A list or string indicating the values for the
      filter. Passing "*" will skip adding any filter. If passing named
      arguments, this can be passed as an argument to the filter name vs 'val'
      (e.g. ``{'ptype': '1'}``). If using a default include, arguments do not
      have to be named.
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
"""

ALLOWED_FILTERS_NOTE = """
Allowed filters:
    - sampleid: Filter on the sampleid column.
    - ptype: Filter on the ptype column.
    - exprphenotype: Filter on exprphenotype column.
    - px: Filter on px column.
    - py: Filter on py column.
    - btype: Filter on btype column (0: Nuclei and 1:EntireCell).
    - lname: Filter on the annotation layer names.
    - tdist: Filter on tumor distance.
"""


interpd = _KwdocSubstitution(default_loader=_SciBaseKwdocLoader)
interpd.params["filter_args_note"] = FILTER_ARGS_NOTE
interpd.params["allowed_filters_note"] = ALLOWED_FILTERS_NOTE

AUTHENTICATION_ARGS = """
username: The SciServer account. With ``password``, it takes priority over every other
    source. Alone, it ranks below ``token``, and a missing password may be completed
    from this account's keyring.
password: The selected account's password, preserved exactly when supplied directly.
token: A SciServer token, or a local .env, JSON, or two-line text credential file, used
    unless ``username`` and ``password`` are both given. A :class:`~pathlib.Path`, or a
    string ending in ``.env``, ``.json``, or ``.txt``, is read as a file; any other string
    is registered as the token. Relative paths use the current directory;
    home-directory paths may start with ``~``.
store: The credential store of the login. ``"file"`` reads ``token`` as a credential
    file whatever its form; ``"env"`` exports the active token to ``ASTROPATHDB_TOKEN``
    after a successful login; ``"keyring"`` saves the resolved username and password
    to the ``astropathdb`` keyring service after a successful login, replacing that
    account's stored password. ``None`` stores nothing.
"""
interpd.params["authentication_args"] = indent(AUTHENTICATION_ARGS.strip(), "    ").lstrip()

MORANS_I_ARGS = """
astrodb: The database connection.
sampleid: One sample id or a sequence of them.
marker: One marker name, a sequence of them, or ``None`` for every marker of the
    ``value`` panel. ``"positivity"`` markers are the lineage phenotypes except
    ``Other``, then the expression markers; ``"intensity"`` markers are the targets of
    the panel's expression columns.
value: ``"positivity"`` gives each cell 1 when it is positive for the marker and 0
    otherwise; ``"intensity"`` gives it ``log(1 + intensity)`` of the marker's expression
    column, and a cell with no intensity is left out of that marker.
distance: The neighbor cut-off in microns; two cells are neighbors when their centers
    are at most this far apart. ``None`` takes every stored pair, which are the pairs
    closer than 50 pixels.
"""
interpd.params["morans_i_args"] = indent(MORANS_I_ARGS.strip(), "    ").lstrip()

MORANS_I_RAISES = """
MoransIInputError: ``value`` is not ``"positivity"`` or ``"intensity"``, ``distance``
    is not above zero or reaches a sample's 50 pixel neighbor cap, or a sample or marker
    is unknown.
"""
interpd.params["morans_i_raises"] = indent(MORANS_I_RAISES.strip(), "    ").lstrip()
