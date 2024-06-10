"""
basic sample class
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any
from typing import Optional
from typing import Union

import numpy
import pandas
import sqlalchemy

from ...shared._constants import APDBQCONST
from ...shared._constants import APDBTCONST
from ...shared._constants import APDBREF
from ...shared._constants import DCONST
from ...astrodb.astrodbutils import AstroDB


def _default_mixing_matrix() -> pandas.DataFrame:
    """
    The mixing matrix that was used for the foundational AstroPath paper.

    This was the publication in Science, 2021. Set the
    ``input_mixing_matrix`` to 'default' to use this mixing matrix.
    """
    mixing_data = APDBREF.DEFAULT_MIXING_MATRIX
    return pandas.DataFrame(
        mixing_data, columns=(APDBTCONST.LAYER, APDBTCONST.COLOR)
    )


class SampleBase(AstroDB):
    """
    Class that holds sample level information.

    Args:
        mixing_matrix: use an inputted mixing_matrix (a pandas df:
            (layer #, hexcolor)).
    """

    CLINICAL_TABLE_NAME = "dbo.ExtendedClinical"

    def __init__(
        self,
        *args,
        sampleid=1,
        mixing_matrix: Optional[Union[str, pandas.DataFrame]] = None,
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        #
        self.__mixing_matrix = None
        #
        if (
            isinstance(mixing_matrix, str)
            and mixing_matrix == DCONST.DEFAULT_ID
        ):
            self.mixing_matrix = _default_mixing_matrix()
        elif mixing_matrix is not None:
            self.mixing_matrix = mixing_matrix
        #
        self.__sampleid = sampleid
        self.__sample_clinical = None
        #

    def _database_setter(self, value):
        super()._database_setter(value)
        self.sampleid = 0

    @property
    def sampleid(self) -> str:
        """
        the sampleid to work with
        """
        return self.__sampleid

    @sampleid.setter
    def sampleid(self, value):
        self._sampleid_setter(value)

    def _sampleid_setter(self, value):
        """
        sets the sampleid; uses a separate method to allow for child overrides
        and super()
        """
        self.__sampleid = value
        if self.__sample_clinical is not None:
            self.sample_clinical = None

    @property
    def sample_clinical(self):
        """
        the sample level clincial information, from the dbo.ExtendedClinical
        table
        """
        if self.__sample_clinical is None:
            self.sample_clinical = self.__sampleid
        #
        return self.__sample_clinical

    @sample_clinical.setter
    def sample_clinical(self, value):
        #
        self.__sample_clinical = None
        #
        if value is None:
            return
        #
        d = self.query(
            f"""
            SELECT *
            FROM {self.CLINICAL_TABLE_NAME}
            WHERE sampleid = {value}
            """
        )
        #
        if not d.empty:
            self.__sample_clinical = d.to_dict(orient="records")[0]

    @property
    def _db_mixing_matrix(self) -> pandas.DataFrame:
        """
        the mixing matrix in the database as a pandas df
        """
        return self.query(APDBQCONST.SELECT_MIXING_MATRIX)

    @property
    def mixing_matrix(self):
        """
        A ``mxnx3`` matrix for converting images to rgb.

        Setter takes a dataframe with two columns, ``layer`` and ``color``.
        It converts hex values from the ``color`` column to colors and
        organizes them into a mixing matrix to apply to an image.

        If mixing matrix is not set, it is defined based on the inputs at
        initialization. If input ``mixing_matrix`` is set to 'default',
        it will use the mixing matrix for the foundational AstroPath
        paper published in Science, 2021. If a dataframe for a matrix was
        supplied to input ``mixing_matrix`` that dataframe is transformed
        into an appropriate numpy array.

        If input ``mixing_matrix`` was not set, then the mixing matrix
        is grabbed from the :attr:`~.SciBase.database` using the default
        values in the :ref:`mergeconfig_schema`.

        Note:
            The mixing matrix will not change if the :attr:`~.SciBase.database`
            is changed. This behavior is divergent from most of the other
            properties in the objects and is done on purpose as we cannot
            be sure if the user has manually set the matrix. If this behavior
            is not desired set the mixing matrix to ``None`` after changing the
            :attr:`~.SciBase.database`.
        """
        #
        if self.__mixing_matrix is None:
            self.mixing_matrix = self._db_mixing_matrix
        #
        return self.__mixing_matrix

    @mixing_matrix.setter
    def mixing_matrix(self, value):
        if value is None:
            self.__mixing_matrix = value
        else:
            self.__mixing_matrix = self._mixing_matrix_from_pandas(value)

    def _mixing_matrix_from_pandas(self, hexcolors_df: pandas.DataFrame):
        """
        Convert a dataframe to a mixing matrix.

        The dataframe should have two columns,
        ``layer`` and ``color``. The dataframe should have the
        same number of rows as the current :attr:`~.SciBase.database`
        image layers.

        Args:
            hexcolors_df: the pandas dataframe to convert to a numpy
                array in the form of a mixing matrix.
        """
        #
        m = numpy.zeros((len(hexcolors_df), 3))
        #
        for n in numpy.arange(len(hexcolors_df)):
            c1 = hexcolors_df[APDBTCONST.COLOR].iloc[n][1:]
            for a in range(3):
                idx = 2 * a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        m = m / 256
        return m

    def _add_sampleid_filter(
        self,
        construct: sqlalchemy.sql.selectable.Select,
        sampleid: Optional[Mapping[str, Any]] = MappingProxyType({}),
        **_,
    ):
        """
        Adds a sampleid filter to a sql construct.

        Args:
            construct: The sqlalchemy contruct to add the filter to. Must have
                been derived from :meth:`.SQL.select`.
            sampleid: A mapping for a filter generated by
                :func:`~.SQL._create_dynamic_filter`. If empty, this will
                filter on the current :attr:`~.SampleBase.sampleid`.

        SeeAlso:
            :func:`~.SQL._create_dynamic_filter` and
            :func:`~.SQL._create_dynamic_filters`.
        """
        sampleid = dict(sampleid)
        if len(sampleid) == 0:
            return construct.sampleid_filter(val=self.sampleid)
        return construct.sampleid_filter(**sampleid)

    def get_hpf_count(self):
        """
        get hpf count for a sample
        """
        df = self.query(
            f"""
            SELECT count(*) c
            FROM dbo.hpf
            WHERE sampleid = {self.sampleid}
            """
        )
        #
        return df.c[0]

    def get_cell_count(self):
        """
        get cell count for a sample
        """
        df = self.query(
            f"""
            SELECT count(*) c
            FROM dbo.celltag
            WHERE sampleid = {self.sampleid}
            """
        )
        #
        return df.c[0]

    def get_ptype_count(self):
        """
        get cell counts for a sample of each phenotypes
        """
        df = self.query(
            f"""
            SELECT p.phenotype, count(*) c
            FROM dbo.celltag t, dbo.phenotype p
            WHERE sampleid = {self.sampleid}
            AND p.ptype = t.ptype
            GROUP BY t.ptype, p.phenotype, p.ptype
            """
        )
        return df
