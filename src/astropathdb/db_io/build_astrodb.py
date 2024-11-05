"""
Builds an AstroDB object.

Mirroring some of the objects from the database.
"""

from typing import Optional

from .build_astrodb_utils.builddbsession import LoadDBSession
from ..logging.exceptions import DatabaseNotValidError
from ..shared._constants import APDBWSICONST
from .build_astrodb_utils.sql import SQL
from .build_astrodb_utils.wsimirror import WsiMirror
from ..shared._docs import _docstring


@_docstring.interpd
class AstroDB(WsiMirror, SQL):
    """
    This is the base class for connecting to the AstroPath databases.

    The class builds unique connections to the database in a few ways.
    First, we use the ``credentials`` arguments defined in :class:`.AstroDB`
    to login into the ``SciServer``. Next,
    :ref:`sqlalchemy<sqlalchemy:index_toplevel>` is used to create an
    Object Relational Mapping (ORM), storing the ORMs as attributes in the
    class instance. Finally smaller utility tables and views are defined
    as properties within the class for easy referencing downstream and
    *context* specific caching.

    As described in the :ref:`introduction_doc`, each project in *AstroPath*
    is typicaly contained in a separate database *context*. The ORMs for
    each database *context* accessed (or loaded) are added as
    attributes to the class instance, with the same name as the *context*.
    For example, for the 'wsi01' and 'wsi02' *contexts* the ORM can be
    accessed with ``AstroDB.wsi01`` and ``AstroDB.wsi02``, respecitively.
    Importantly, the only *context* attribute filled on class initialization
    is the one for the input :attr:`~.AstroDB.database` value. Other ORM
    attributes can be filled by changing the :attr:`~.AstroDB.database` to a
    new *context* or by using :meth:`~.AstroDB.load_db_session` (which will
    keep the current :attr:`~.AstroDB.database` value). Using the *context*
    specific attributes we can access multiple databases at once
    after the mappings have been generated to query across projects.

    The *context* specific properties noted above, populate with data from
    the current :attr:`~.AstroDB.database` when called and clear out when
    the :attr:`~.AstroDB.database` is changed. This allows us to cache some
    data from the current active database in memory for things like a list
    of the tables in the database or the markers targeted by a panel. See the
    properties :attr:`~.AstroDB.cellmeta`, :attr:`~.AstroDB.metadata`, and
    :attr:`~.AstroDB.schema` below for details on what is stored in the
    properties.

    Args:
        %(WsiMirror:args)s
        **kwargs: Keyword arguments for :class:`.SciBase`.

    .. seealso::

        :ref:`connecting_with_astrodb_example`,
        :ref:`query_with_raw_sql_example`,
        :ref:`query_with_sqlalchemy_example`
    """

    wsi_dbs_metadata: dict = APDBWSICONST.WSI_DATABASES
    """
    A dictionary with primary keys denoting the available astropath databases.

    Each database contains a subsequent mappping for related metadata.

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

    def __init__(self, *args, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        if "db_connection" not in kwargs:
            self._create_db_attr(*args, **kwargs)

    def _database_setter(self, value):
        """
        Switch to a new database, attribute set for ``wsiXX``
        """
        super()._database_setter(value)
        self.load_db_session(db=self.database)

    def load_db_session(
        self, db: Optional[str] = None, reload: Optional[bool] = False, **kwargs
    ) -> None:
        """
        Create an ORM mapping of ``db`` and store as a named attribute.

        The ORM attribute will be named by the ``db`` specified.

        Only generates the ORM attribute if it did not previously
        exist. Will default to the active :attr:`~.AstroDB.database`
        if no ``db`` is provided.

        Args:
            db: The database to load a new session for (Defaults to the
                :attr:`~.AstroDB.database` attribute value).
            reload: Reload the ORM, useful if the database changes
                during analysis.
        """
        if not hasattr(self, f"{db}") or reload:
            self._create_db_attr(db=db, **kwargs)

    def _create_db_attr(self, *args, db: Optional[str] = None, **kwargs):
        """
        Private method for an ORM mapping of ``db``, accepting positional args.

        The ORM attribute will be named by the ``db`` specified.

        Only generates the ORM attribute if it did not previously
        exist. Will default to the active :attr:`~.AstroDB.database`
        if no ``db`` is provided.

        Args:
            db: The database to load a new session for (Defaults to the
                :attr:`~.AstroDB.database` attribute value).
        """
        if db is None:
            db = self.database
        #
        self._check_valid_database(db)
        #
        setattr(
            self,
            f"{db}",
            LoadDBSession(
                *args, db=db, db_connection=self._casjobs_urllib3_pool, **kwargs
            ),
        )

    @staticmethod
    def _check_valid_database(database: str) -> None:
        """
        Check if the database *context* has been defined for the package.

        Args:
            database: the database to check
        """
        #
        if database not in APDBWSICONST.WSI_DATABASES:
            raise DatabaseNotValidError(database)
