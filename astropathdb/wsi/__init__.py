"""
builds a WSI object, mirroring some of the objects 
from the database and 
"""

from .wsimirror import WsiMirror
from .dbsession import LoadDBSession


#
def _check_valid_database(database):
    """
    check if the database has been defined in
    the list of valid databases

    Args:
        database: the database to check
    """
    #
    databases = [
        "wsi01",
        "wsi02",
        "wsi03",
        "wsi04",
        "wsi05",
        "wsi06",
        "wsi07",
        "wsi08",
        "wsi09",
    ]
    #
    if database not in databases:
        raise ValueError(
            f"database {database} not defined" f"cannot load db sesssion"
        )


#
class WSI(WsiMirror):
    """This is the base class for connecting to the databases.

    This class creates instance objects for multiple databases. It builds
    connections to the database in two ways, via an sqlalchemy mapping by
    `DBLoadSession` and by inherting properties for smaller tables from the
    `WSIMirror`.

    The sqlalchemy mappings are added as properties with the same name as the
    database (`self.wsi01`, `self.wsi02`, etc) and are built when the database
    name is changed or by `load_db_session(db=databse)`. Since the database
    mappings are held in a `self.[context]` variable we can access multiple
    databases at once (`self.[context1]`, `self.[context2]`) one the mappings
    have been generated.

    The `WSIMirror` properties, when called, populate with data from the table
    of the same name in the current `self.database`. This allows us to cache
    some tables from the current active database.

    Args:
        autobuild: logical value on whether or not to autobuild the sqlalchemy
            mappings
    """

    def __init__(self, *args, autobuild=True, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        self.load_db_session(*args, autobuild=autobuild, **kwargs)

    def database_setter(self, value):
        """
        Switch to a new database, attribute set for `wsi##`
        """
        super().database_setter(value)
        #
        self.load_db_session()

    def load_db_session(self, *args, db=None, **kwargs):
        """
        Set the database sqlalchemy mapping instance if it did not
        previously exist. Will default to the active `self.database`
        if no db is provided.

        Args:
            db: the database to load a new session for.
                we use db to allow for multiple database stores
        """
        #
        # _check_valid_database(db)
        #
        if not hasattr(self, f"{db}"):
            self.create_db_attr(*args, db=db, **kwargs)
        #
        # if change_primary_db:
        #    self.wsi = getattr(self, f"{db}")

    def reload_db_session(self, *args, **kwargs):
        """
        Reset the database sqlalchemy mapping instance. This is an alias
        for `create_db_attr` and will accept the `db` argument. Will
        default to the active `self.database` if no db is provided.

        This is useful when `autobuild` was set to false on first
        initialization of the mapping instance.
        """
        #
        self.create_db_attr(*args, **kwargs)

    def create_db_attr(self, *args, db=None, **kwargs):
        """
        Create the database sqlalchemy mapping instance adding it as an
        attribute to the class. Will default to the active `self.database`
        if no db is provided.

        Args:
            db: the database to load a new session for (we use a different
                name here to allow for multiple database stores).
        """
        # _check_valid_database(db)
        if db is None:
            db = self.database
        setattr(self, f"{db}", LoadDBSession(*args, database=db, **kwargs))
