"""
Basic database utilities for setting a wsi access point
"""

import SciServer.CasJobs as cj
import pathlib
import numpy as np
import pandas as pd
from .scitools import sciBase

class wsiBase(sciBase):
    """
    Class to create a login link to the database and other
    lowing lying interactions with CasJobs\ database utilities. 
    Base class for working with the db.
    Args:
        use_default_colors: use the mixing matrix from the original astropath 
            publication
        mixing_matrix: use an inputted mixing_matrix (a pandas df: (layer #, hexcolor)).
            superceded by use_default_colors
    """
    def __init__(self, *args, use_default_colors = False, input_mixing_matrix = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.__use_default_colors = use_default_colors
        self.__input_mixing_matrix = input_mixing_matrix

    @sciBase.database.setter
    def database(self, value):
        self._sciBase__database = value # note that we don't update the mixing matrix, we can't be sure of user preference
    
    @property
    def DEFAULT_MIXING_MATRIX(self):
        """
        The default colors applied in the original astropath
        publication.
        """
        mixing_data = [
            [0, '#0000FF'],
            [1, '#7BC043'],
            [2, '#F4E76F'],
            [3, '#EE4035'],
            [4, '#F37736'],
            [5, '#2CBECC'], 
            [6, '#B361B4'], 
            [7, '#000000']]
        return pd.DataFrame(mixing_data, columns = ('layer', 'Color'))

    @property
    def DB_MIXING_MATRIX(self):
        sql = """
            select layer, Color 
            from dbo.MergeConfig 
            where BatchID = (select min(BatchID) from dbo.MergeConfig)
            """
        return self.query(sql)

    @property
    def mixing_matrix(self):
        """
        Takes the hex values from the database and organizes 
        them into a mixing matrix to apply to an image,
        optionally supply a pandas dataframe with a color field and 
        color for each layer.
        """
        #
        if not hasattr(self, '_wsiBase__mixing_matrix'):
            if self.__use_default_colors:
                self.mixing_matrix = self.DEFAULT_MIXING_MATRIX
            elif self.__input_mixing_matrix is not None:
                self.mixing_matrix = self.__input_mixing_matrix
            else:
                self.mixing_matrix = self.DB_MIXING_MATRIX 
        #
        return self.__mixing_matrix

    @mixing_matrix.setter
    def mixing_matrix(self, hexcolors):
        #
        m = np.zeros((len(hexcolors), 3))
        #    
        for n in np.arange(len(hexcolors)):
            c1 = hexcolors['Color'].iloc[n][1:]
            for a in range(3):
                idx = 2*a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        self.__mixing_matrix = (m / 256)

