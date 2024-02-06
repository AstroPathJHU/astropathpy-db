"""
tools for building the database mirror
"""
from .wsimirror import WsiMirror
from .dbsession import LoadDBSession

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
class WSI(WsiMirror):
    """
    create instance objects for each database
    """

    def __init__(self, *args, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        self.create_db_session(*args, change_primary_db=True, **kwargs)

    def database_setter(self, value):
        """
        switch to a new database, attribute set
        for wsi and for wsi##
        """
        super().database_setter(value)
        #
        self.create_db_session(change_primary_db=True)

    def create_db_session(
        self, *args, db=None, change_primary_db=False, **kwargs
    ):
        """
        set the database sqlalchemy instance up

        Args:
            db: the database to load a new session for.
                we use db to allow for multiple database stores
            change_primary_db: change the primary database when loading
                a new session
        """
        if db is None:
            db = self.database
        #
        setattr(
            self,
            f"{db}",
            LoadDBSession(*args, database=db, **kwargs),
        )
        #
        if change_primary_db:
            self.wsi = getattr(self, f"{db}")
