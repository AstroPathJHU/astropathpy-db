"""
Basic database utilities for setting a wsi access point
"""

from ...scitools.sciserverutils import SciBase
from ...dbutils.utils import ClassUtils


class WsiMirrorBase(SciBase):  # pylint: disable=too-few-public-methods
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    mirror_name = None

    def __init__(self, *args, **kwargs):
        #
        super().__init__(*args, **kwargs)
        self.__mirror_clutils = ClassUtils(cl=self, classname=self.mirror_name)
        self.__mirror_clutils._init_set_attr()
        #

    def _database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super()._database_setter(value)
        self.__mirror_clutils.clear_class_attr()

    def get_sql_table(self, table_name):
        """
        Selects a specified table from a database, optionally selecting
        only the topn rows or a specified set of columns

        Args:
            table_name: the name of the table to pull
            top_n: number of top lines to gather
            col_names: optional comma separated list of columns to include
        """
        #
        return self.query(f"SELECT * FROM {table_name}")

    def _tbl_attr_getter(self, table_name):
        """
        special method to get a table attribute

        Args:
            table_name: the name of the table/property
        """
        self._init_table(table_name)
        return getattr(self, self.__mirror_clutils.get_attrname(table_name))

    def _init_table(self, table_name):
        """
        initialize a table property if
        it does not exist

        Args:
            table_name: the name of the table/property
        """
        if self.__mirror_clutils.attr_isnone(table_name):
            self._tbl_attr_setter(table_name, self.get_sql_table(table_name))

    def _tbl_attr_setter(self, table_name, value):
        """
        set a table property to the

        Args:
            table_name: the name of the table/property
                value the value to set the tbl attr to
        """
        self.__mirror_clutils.setattr_byname(table_name, value)


def _sql_tbl_property(table_name):
    """
    create an sql table property for the database mirroring

    Args:
        table_name: the name of the table to mirror
    """

    @property
    def tbl(self):
        return self._tbl_attr_getter(table_name)  # pylint: disable=W0212

    @tbl.setter
    def tbl(self, value):
        self._tbl_attr_setter(table_name, value)  # pylint: disable=W0212

    return tbl
