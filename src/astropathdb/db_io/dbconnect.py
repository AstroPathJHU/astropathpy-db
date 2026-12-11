"""Connect to the AstroPath databases with :class:`~.AstroDB`."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from sqlalchemy.orm.decl_api import DeclarativeBase

from astropathdb.db_io._mirrors import WsiMirror
from astropathdb.db_io._orm import LoadDBSession
from astropathdb.db_io._sql import SQL
from astropathdb.logging.exceptions import DatabaseNotValidError, InvalidPhenotypeFilterError
from astropathdb.shared._constants import APDBREF, APDBWSICONST


class AstroDB(WsiMirror, SQL):
    """This is the base class for connecting to the AstroPath databases.

    The class builds unique connections to the database in a few ways.
    First, we use the ``credentials`` arguments defined in :class:`.AstroDB`
    to login into the ``SciServer``. Next,
    :ref:`sqlalchemy<sqlalchemy:index_toplevel>` is used to create an
    Object Relational Mapping (ORM), storing the ORMs as attributes in the
    class instance. Finally smaller utility tables and views are defined
    as properties within the class for easy referencing downstream and
    *context* specific caching.

    As described in :ref:`database_organization_doc`, each project in *AstroPath* is typically
    contained in a separate database *context*. The ORMs for each database *context* accessed
    (or loaded) are added as attributes to the class instance, with the same name as the
    *context*. For example, for the 'apmifwsi001_DR2' and 'apmifwsi002_DR3' *contexts* the ORM
    can be accessed with ``AstroDB.apmifwsi001_DR2`` and ``AstroDB.apmifwsi002_DR3``,
    respectively. The databases are named ``<dataset>_<release>``. A database can be given in
    any letter case, the *context* and the attribute are named by its registered spelling.
    Setting :attr:`~.AstroDB.database` to an unregistered name raises
    :class:`~.DatabaseNotValidError` and leaves the database unchanged. Importantly, the only
    *context* attribute filled on class initialization is the one for the input
    :attr:`~.AstroDB.database` value. Other ORM attributes can be filled by changing the
    :attr:`~.AstroDB.database` to a new *context* or by using :meth:`~.AstroDB.load_db_session`
    (which will keep the current :attr:`~.AstroDB.database` value). Using the *context*
    specific attributes we can access multiple databases at once after the mappings have been
    generated to query across projects.

    The *context* specific properties noted above, populate with data from
    the current :attr:`~.AstroDB.database` when called and clear out when
    the :attr:`~.AstroDB.database` is changed. This allows us to cache some
    data from the current active database in memory for things like a list
    of the tables in the database or the markers targeted by a panel. See the
    properties :attr:`~.AstroDB.cellmeta`, :attr:`~.AstroDB.metadata`, and
    :attr:`~.AstroDB.schema` below for details on what is stored in the
    properties.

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

    Raises:
        DatabaseNotValidError: ``database`` is not a registered database.

    .. seealso::

        :ref:`connecting_with_astrodb_example`,
        :ref:`query_with_raw_sql_example`,
        :ref:`query_with_sqlalchemy_example`
    """

    wsi_dbs_metadata: dict = APDBWSICONST.WSI_DATABASES
    """
    A dictionary with primary keys denoting the available astropath databases.

    The databases are named ``<dataset>_<release>``. Each database contains a subsequent
    mapping for related metadata.

    :attr:`~.AstroDB.wsi_dbs_metadata` keys:
      - tissue: The cancer tissue type.
      - cohort: A unique number denoting a set of patients.
      - machine: The microscope that was used to image the slides.
      - method: The method for staining, denoted as 'Manual' or 'Automated'.
      - panel: A descriptive string denoting the antibody-fluor pairings,
        each panel is given a unique string.
      - stainconfig: A number denoting a combination of machine, method, and
        panel.
      - xlevel: The numeric cut level from the block that was used for each
        slide.
    """

    def __init__(  # pylint: disable=keyword-arg-before-vararg
        self, database: str = APDBREF.DEFAULT_DATABASE, *args, **kwargs
    ) -> None:
        #
        # the name is checked before the login and before any session is built
        #
        super().__init__(self._canonical_database_name(database), *args, **kwargs)
        #
        self.load_db_session(db=self.database)

    @property
    def _db_sessions(self) -> dict[str, LoadDBSession]:
        """The loaded ORM sessions by registered database name."""
        return {
            name: session
            for name, session in vars(self).items()
            if name in APDBWSICONST.CONTEXTS.values()
        }

    @staticmethod
    def _canonical_database_name(database: str) -> str:
        """Resolve a database name in any letter case to its registered spelling.

        The registered spelling names the ``CasJobs`` context and the ORM attribute of the
        database.
        """
        try:
            return APDBWSICONST.CONTEXTS[database.lower()]
        except (AttributeError, KeyError) as err:
            raise DatabaseNotValidError(database) from err

    def _database_setter(self, value: str) -> None:
        """Switch to a new database, attribute set for the database name."""
        super()._database_setter(self._canonical_database_name(value))
        self.load_db_session(db=self.database)

    def _get_context(
        self, context: str | DeclarativeBase | None = None
    ) -> str | DeclarativeBase | None:
        """Get the database context, with a name given as text in any letter case."""
        if isinstance(context, str):
            context = self._canonical_database_name(context)
        return super()._get_context(context)

    def load_db_session(
        self, db: str | None = None, *, reload: bool = False, **kwargs
    ) -> None:
        """Create an ORM mapping of ``db`` and store as a named attribute.

        The ORM attribute will be named by the ``db`` specified.

        Only generates the ORM attribute if it did not previously
        exist. Will default to the active :attr:`~.AstroDB.database`
        if no ``db`` is provided.

        Args:
            db: The database to load a new session for (Defaults to the
                :attr:`~.AstroDB.database` attribute value).
            reload: Reload the ORM, useful if the database changes
                during analysis.
            **kwargs: Additional keyword arguments to pass to the database
                connection.
        """
        db = self.database if db is None else self._canonical_database_name(db)
        if not hasattr(self, db) or reload:
            session = LoadDBSession(db=db, db_connection=self._casjobs_urllib3_pool, **kwargs)
            setattr(self, db, session)

    def update_ptype_filter(self, ptype: Mapping[str, Any] = MappingProxyType({})) -> dict:
        """Updates the ``ptype_filter`` to allow for ``phenotype`` key.

        Args:
            ptype: A mapping for a filter generated by
                :func:`~._create_dynamic_filter` which will be applied
                by :meth:`~.AstroDB.add_sql_filters`. Values to filter
                can either be supplied to the 'ptype' or 'phenotype' key,
                do not add both. The code will perform the appropriate 'ptype'
                lookup if a 'phenotype' is supplied.

        .. seealso::
            :ref:`phenotype_schema`:
                - A description of the 'ptype' and 'phenotype' keys.
            :func:`~._create_dynamic_filter`:
                - For a description of the filters.
            :meth:`~.AstroDB.add_sql_filters`
                - For a description of how the filters are added to the
                  :meth:`~.AstroDB.select` statements when using a
                  mappings.
        """
        if isinstance(ptype, (MappingProxyType, dict)):
            ptype = dict(ptype)
        elif isinstance(ptype, str) or (isinstance(ptype, list) and isinstance(ptype[0], str)):
            ptype = {"phenotype": ptype}
        else:
            ptype = {"val": ptype}
        #
        if "phenotype" in ptype:
            if "val" in ptype or "ptype" in ptype:
                raise InvalidPhenotypeFilterError(ptype, database=self.database)
            #
            ptype["val"] = self.cellmeta.get_ptype(ptype["phenotype"])
            #
        #
        if "ptype" not in ptype:
            ptype.setdefault("val", "*")
        #
        return ptype

    def update_exprphenotype_filter(
        self, exprphenotype: Mapping[str, Any] = MappingProxyType({})
    ) -> dict:
        """Updates the ``ptype_filter`` to allow for ``phenotype`` key.

        Args:
            exprphenotype: A mapping for a filter generated by
                :func:`~._create_dynamic_filter` which will be applied
                by :meth:`~.AstroDB.add_sql_filters`. Values to filter
                can either be supplied to the 'exprphenotype' or
                'phenotype' key, do not add both. The code will
                perform the appropriate 'exprphenotype' bit value
                lookup if a 'phenotype' is supplied.

        .. seealso::
            :ref:`exprmarkers_schema`:
                - A description of the 'exprphenotype' and 'phenotype' keys.
            :func:`~._create_dynamic_filter`:
                - For a description of the filters.
            :meth:`~.AstroDB.add_sql_filters`
                - For a description of how the filters are added to the
                  :meth:`~.AstroDB.select` statements when using a
                  mappings.
        """
        if isinstance(exprphenotype, (MappingProxyType, dict)):
            exprphenotype = dict(exprphenotype)
        elif isinstance(exprphenotype, str) or (
            isinstance(exprphenotype, list) and isinstance(exprphenotype[0], str)
        ):
            exprphenotype = {"phenotype": exprphenotype}
        else:
            exprphenotype = {"val": exprphenotype}
        #
        if "phenotype" in exprphenotype:
            if "val" in exprphenotype or "ptype" in exprphenotype:
                raise InvalidPhenotypeFilterError(exprphenotype, database=self.database)
            #
            exprphenotype["val"] = int(
                self.cellmeta.get_exprphenotype(exprphenotype["phenotype"])
            )
            #
        #
        if "exprphenotype" not in exprphenotype:
            exprphenotype.setdefault("val", "*")
        #
        return exprphenotype

    def update_filter_dict(self, **filters) -> Any:
        """Group update on some defaults on specific filters.

        .. seealso::
            :meth:`~.AstroDB.update_exprphenotype_filter` and
            :meth:`~.AstroDB.update_ptype_filter`
        """
        if filters.get("ptype"):
            filters["ptype"] = self.update_ptype_filter(filters["ptype"])
        #
        if filters.get("exprphenotype"):
            filters["exprphenotype"] = self.update_exprphenotype_filter(
                filters["exprphenotype"]
            )
        for filter_key, filter_values in filters.items():
            if "dist" in filter_key:
                filters[filter_key] = self._default_between(filter_key, filter_values)
        return filters
