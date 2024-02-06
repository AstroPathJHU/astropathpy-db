"""
basic utilities classes
"""
import re
import geopandas
from sqlalchemy import create_engine, MetaData


class DBUtils:
    """
    create a direct connection to the database. specifically
    helpful when we need to write a table to the database.
    More advanced permissions are needed for this.
    """

    def __init__(self):
        self.dbengine = None
        self.dbmeta = None
        self.creds = dict.fromkeys({"username", "password", "IP", "port"})

    def open_connection(self, database="test"):
        """
        create a direct database connection and return
        the engine as well as the meta data object
        for that database.

        Args:
            creds: a dictionary with username, password,
                IP and port for the connection.
            database: database to connect to
        """
        #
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
            if_exists: how to handle the write if the table
                already exists
            index: whether or not to create an index on the table
        """
        if self.dbengine is None:
            self.open_connection()
        #
        if isinstance(data, geopandas.GeoDataFrame):
            data = geopandas.GeoDataFrame.to_wkt(data)
        #
        data.to_sql(
            name=table_name, con=self.dbengine, if_exists=if_exists, index=index
        )


class ClassUtils:
    """
    useful functions to help manage classes
    """

    @staticmethod
    def get_classname(cl):
        """
        get the name of a class as a string.

        Args:
            cl: the class to get the name of
        """
        return cl.__name__

    def get_attrname(self, cl, attr):
        """
        get the name of a hidden attribute as a string
        (i.e. "_cl__attr")

        Args:
            cl: the class the attribute belongs to
            attr: the attribute name itself
        """
        return f"_{self.get_classname(cl)}__{attr}"

    def attr_isnone(self, cl, attr):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return getattr(self, self.get_attrname(cl, attr)) is None

    def attr_isnotnone(self, cl, attr):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return getattr(self, self.get_attrname(cl, attr)) is not None

    def setattr_byname(self, cl, attr, value):
        """
        set an attribute using its full name

        Args:
            cl: the class for the attribute
            attr: the attribute
            value: value to set the attribute to
        """
        setattr(self, self.get_attrname(cl, attr), value)

    def clear_class_attr(self, cl):
        """
        clear all attributes associated with a
        particular class (set to None)

        Args:
            cl: the class to clear attributes from
        """
        #
        for key, value in vars(cl).items():
            if re.search("^<property object at .*>$", str(value)):
                if self.attr_isnotnone(cl, key):
                    self.setattr_byname(cl, key, None)
            # delattr(self, match)
