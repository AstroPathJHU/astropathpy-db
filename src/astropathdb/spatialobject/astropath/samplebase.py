"""
basic sample class
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Optional, Union

import numpy
import pandas
from sqlalchemy.orm.decl_api import DeclarativeBase
from sqlalchemy.sql.selectable import Select

from ...astrodb.astrodbutils import AstroDB
from ...logging.astropathdb_logging import astropathdb_logger
from ...logging._log_constants import WARN
from ...shared._constants import APDBQCONST, APDBTCONST, APDBREF, DCONST


def _default_mixing_matrix() -> pandas.DataFrame:
    """
    The mixing matrix that was used for the foundational AstroPath paper.

    This was the publication in Science, 2021. Set the
    ``input_mixing_matrix`` to 'default' to use this mixing matrix.
    """
    mixing_data = APDBREF.MIXING_MATRIX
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

    # CLINICAL_TABLE_NAME = "dbo.ExtendedClinical"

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
        # self.__sample_clinical = None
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
        if not self._is_sampleid_in_database():
            astropathdb_logger.warning(
                WARN.SAMPLEID_NOT_IN_DATABASE, value, self.database
            )
        self.__sampleid = value
        # if self.__sample_clinical is not None:
        #    self.sample_clinical = None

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
        construct: Select,
        sampleid: Optional[Mapping[str, Any]] = MappingProxyType({}),
        **_,
    ):
        """
        Adds a sampleid filter to a sql construct.

        Args:
            construct: The sqlalchemy contruct to add the filter to. Must have
                been derived from :meth:`.SQL.select`.
            sampleid: A mapping for a filter generated by
                :func:`~._create_dynamic_filter`. If empty, this will
                filter on the current :attr:`~.SampleBase.sampleid`.

        SeeAlso:
            :func:`~._create_dynamic_filter` and
            :func:`~._create_dynamic_filters`.
        """
        sampleid = dict(sampleid)
        if len(sampleid) == 0:
            return construct.sampleid_filter(val=self.sampleid)
        return construct.sampleid_filter(**sampleid)

    def _is_sampleid_in_database(self):
        """check if the :attr:`~.SampleBase.sampleid` is in the database"""
        if len(
            self.metadata.samples[
                self.metadata.samples["sampleid"] == self.sampleid
            ]
        ):
            return True
        return False

    def _load_query_init(
        self,
        *columns,
        table_name: Optional[Union[str, DeclarativeBase]] = None,
        top_n: Optional[int] = None,
        where: Optional[Any] = None,
        sql: Optional[Union[str, Select]] = None,
        **kwargs,
    ):
        """
        The basic initialization for load_<element>_queries.

        If ``sql`` is not empty, will run the query against the database
        and return it. Otherwise it will append the 'sampleid' to the
        list of columns to query, add the sampleid filter, and add the
        ``where``/``top_n`` clauses if specified.

        Args:
            columns: A list of columns to select from. All positional
                arguments will be processed as columns, by default the
                'sampleid' column is always added.
            table_name: The table name to query, either passed as a string
                or as the attribute itself. If the string is passed
                it will lookup the attribute. (ex. 'celltag').
            where: Provide a custom 'where' clause to filter the cells, the
                'select' and 'from' clauses will be applied.
            top_n: If applied will only return the top n rows.
            sql: Provide a custom sql query for the cells instead of using the
                default filters options, supersedes and skips all other
                arguments.

        Returns:
            If ``sql`` is not empty, will return a dataframe, otherwise it will
            return the update sqlalchemy construct.
        """
        if sql is not None:
            return self.query(sql)
        #
        if "sampleid" not in columns:
            columns += ("sampleid",)
        #
        q = self.select(*columns, table_name=table_name)
        #
        if where is not None:
            q = q.where(where)
        #
        if top_n is not None:
            q = q.limit(top_n)
        #
        return self._add_sampleid_filter(q, **kwargs)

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
