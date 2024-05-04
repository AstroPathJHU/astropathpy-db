"""
basic utilities classes
"""

import re
import geopandas
from sqlalchemy import create_engine
from sqlalchemy import MetaData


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

    def __init__(self, cl=None, classname=None):
        #
        self.cl = cl
        #
        if classname is not None:
            self.classname = classname
        else:
            self.classname = self.get_classname()

    def get_classname(self):
        """
        get the name of a class as a string.

        Args:
            cl: the class to get the name of
        """
        return self.cl.__name__

    def get_attrname(self, attr, hidden=True):
        """
        get the name of a hidden attribute as a string
        (i.e. "_cl__attr")

        Args:
            cl: the class the attribute belongs to
            attr: the attribute name itself
        """
        if not hidden:
            return f"{attr}"

        return f"_{self.classname}__{attr}"

    def attr_isnone(self, attr, hidden=True):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return getattr(self.cl, self.get_attrname(attr, hidden=hidden)) is None

    def attr_isnotnone(self, attr, hidden=True):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return (
            getattr(self.cl, self.get_attrname(attr, hidden=hidden)) is not None
        )

    def setattr_byname(self, attr, value, hidden=True):
        """
        set an attribute using its full name

        Args:
            cl: the class for the attribute
            attr: the attribute
            value: value to set the attribute to
        """
        setattr(self.cl, self.get_attrname(attr, hidden=hidden), value)

    def clear_class_attr(self, hidden=True):
        """
        clear all attributes associated with a
        particular class (set to None)

        Args:
            cl: the class to clear attributes from
        """
        #
        for key, value in vars(self.cl).items():
            if re.search("^<property object at .*>$", str(value)):
                if self.attr_isnotnone(key, hidden=hidden):
                    self.setattr_byname(key, None, hidden=hidden)
            # delattr(self, match)

    def _init_set_attr(self, hidden=True):
        """
        set all class attributes associated with a
        particular class (set to None) at init

        Args:
            cl: the class to clear attributes from
        """
        #
        if self.cl.mirrored_tables is None:
            return
        for key in self.cl.mirrored_tables:
            self.setattr_byname(key, None, hidden=hidden)
