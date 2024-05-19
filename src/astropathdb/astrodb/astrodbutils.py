"""
Builds an AstroDB object.

Mirroring some of the objects from the database.
"""

from .dbsession.builddbsession import LoadDBSession
from .wsimirror.wsimirrorbase import WsiMirror
from ..logging import astropathdb_logger
from ..logging import EXCEPT
from ..shared._constants import APDBWSICONST
from ..shared.utils.sql import SQL


class AstroDB(WsiMirror, SQL):
    """
    This is the base class for connecting to the databases.

    The class creates instance objects for multiple databases by building
    connections to the database in two ways. First, via an sqlalchemy mapping
    using :class:`.LoadDBSession`. Second, by mirroring smaller tables in
    defined properties via it's ``Base`` :class:`.WsiMirror`.

    The sqlalchemy mappings are added as properties with the same name as the
    database (``self.wsi01``, ``self.wsi02``, etc) and are built when the
    database name is changed or by :meth:`~.AstroDB.load_db_session`. Since
    the database mappings are held in a ``self.[context]`` variable we can
    access multiple databases at once, after the mappings have been
    generated (ex: ``self.[context1]``, ``self.[context2]``).

    The :class:`.WsiMirror` properties, when called, populate with data from
    the table of the same name in the current :attr:`~.SciBase.database`. This
    allows us to cache some data from the current active database on the fly.
    These tables are grouped into three properties, shown below.

    Table groups inherited from :class:`.WsiMirror`:
        - :attr:`~.WsiMirror.cellmeta`: data related to cell types for the
          current :attr:`~.SciBase.database` context.
        - :attr:`~.WsiMirror.metadata`: cohort level, such as the clinical
          data for the current :attr:`~.SciBase.database`.
        - :attr:`~.WsiMirror.schema`: lists of available tables, procedures,
          and functions for the current :attr:`~.SciBase.database`.

    The property names above link to the :class:`.WsiMirror` References which
    lists the specific table naming/methods available in each of the
    properties. Examples of accessing these variables are at the end of the
    *astropathdb* Database Connection Example in the
    :ref:`Examples and Tutorials` section of the documentation. The
    :class:`.WsiMirror` also supplies a few other distinct properties which are
    used throughout the code and may be useful elsewhere.

    Other properties and methods inherited from :class:`.WsiMirror`:
        - :attr:`~.WsiMirror.mixing_matrix`: A ``mxnx3`` matrix for converting
          images to rgb.
        - :attr:`~.WsiMirror.ptype_i`: phenotype table from the database with
          the ptype as the index
        - :attr:`~.WsiMirror.phenotype_i`: phenotype table from the database
          with the phenotype as the index
        - :meth:`~.WsiMirror.get_phenotype`: select a phenotype string from a
          ptype
        - :meth:`~.WsiMirror.get_ptype`: select the ptype number from a
          phenotype input

    Args:
        autobuild: Whether or not to autobuild the sqlalchemy mappings.
            Applying the sqlalchemy mappings can add extra time when building
            the objects. Setting ``autoload`` to ``False`` will build the object
            much faster and may be useful if not using sqlalchemy constructs to
            query the data. This should not effect most internal functionality
            as most the queries there are written in raw SQL.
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

    def __init__(self, *args, autobuild: bool = False, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        if autobuild:
            self._create_db_attr(*args, **kwargs)

    def _database_setter(self, value):
        """
        Switch to a new database, attribute set for ``wsiXX``
        """
        super()._database_setter(value)
        self.load_db_session(db=self.database)

    def load_db_session(self, db=None, **kwargs):
        """
        Create a database sqlalchemy mapping instance.

        Only runs if it previously exist. Will default to the active
        :attr:`~.SciBase.database` if no db is provided.

        Args:
            db: the database to load a new session for.
                we use db to allow for multiple database stores
        """
        if not hasattr(self, f"{db}"):
            self._create_db_attr(db=db, **kwargs)

    def reload_db_session(self, *args, **kwargs):
        """
        Reset the database sqlalchemy mapping instance.

        Wraps :meth:`~.AstroDB._create_db_attr` and will
        accept the ``db`` argument. Will default to the active
        :attr:`~.SciBase.database` if no db is provided.

        This is useful when ``autobuild`` was set to false on first
        initialization of the mapping instance.
        """
        self._create_db_attr(*args, **kwargs)

    def _create_db_attr(self, *args, db: str = None, **kwargs):
        """
        Create the database sqlalchemy mapping instance adding it as an
        attribute to the class. Will default to the active
        :attr:`~.SciBase.database` if no db is provided.

        Args:
            db: the database to load a new session for (we use a different
                name here to allow for multiple database stores).
        """
        if db is None:
            db = self.database
        self._check_valid_database(db)
        setattr(self, f"{db}", LoadDBSession(*args, db=db, **kwargs))

    @staticmethod
    def _check_valid_database(database: str) -> None:
        """
        Check if the database has been defined for the package.

        Args:
            database: the database to check
        """
        #
        if database not in APDBWSICONST.WSI_DATABASES:
            astropathdb_logger.error(EXCEPT.DATABASE_NOT_INIT, database)
