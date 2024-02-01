"""
Basic database utilities for setting a wsi access point
"""
from ..dbutils.scitools import SciBase
from ..dbutils.querytools import APQueryUtils
from ..dbutils.utils import ClassUtils


class WsiMirrorBase(SciBase, APQueryUtils, ClassUtils):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def get_sql_table(self, table_name, *args, **kwargs):
        """
        Selects a specified table from a database, optionally selecting
        only the topn rows or a specified set of columns

        Args:
            table_name: the name of the table to pull
            top_n: number of top lines to gather
            col_names: optional comma separated list of columns to include
        """
        #
        return self.query(self.construct_query(table_name, *args, **kwargs))

    def init_table(self, cl, table):
        """
        initialize a table property if
        it does not exist

        Args:
            table: the name of the table/property
        """
        if self.attr_isnone(cl, table):
            self.set_table(cl, table)

    def set_table(self, cl, table):
        """
        set a table property

        Args:
            table: the name of the table/property
        """
        self.setattr_byname(cl, table, self.get_sql_table(table))
        #

    def subset_table(self, cl, table, *args, **kwargs):
        """
        subset a table property with provided args

        Args:
            table: the name of the table/property
            *args: the filter criteria added without clauses
            **kwargs: the key word args for get_sql_table
        """
        self.setattr_byname(
            cl, table, self.get_sql_table(table, *args, **kwargs)
        )
