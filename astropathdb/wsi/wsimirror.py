"""
mirrors the wsi database tables
"""
import numpy as np
import pandas as pd
from .wsitools import WsiMirrorBase


class WsiMirrorMeta(WsiMirrorBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__annotationinfo = None
        self.__boundarytype = None
        self.__clinical = None
        self.__cohort = None
        self.__constants = None
        self.__extendedclinical = None
        self.__samples = None

    @property
    def annotationinfo(self):
        """
        metadata information about annotation file names
        """
        self.init_table(WsiMirrorMeta, "annotationinfo")
        return self.__annotationinfo

    @property
    def boundarytype(self):
        """
        the boundary types for the cells (bname(str), btype (int))
        """
        self.init_table(WsiMirrorMeta, "boundarytype")
        return self.__boundarytype

    @property
    def clinical(self):
        """
        the clinical table
        """
        self.init_table(WsiMirrorMeta, "clinical")
        return self.__clinical

    @property
    def cohort(self):
        """
        the astropath cohort id for the database
        """
        self.init_table(WsiMirrorMeta, "cohort")
        return self.__cohort

    @property
    def constants(self):
        """
        table for image constants
        """
        self.init_table(WsiMirrorMeta, "constants")
        return self.__constants

    @property
    def extendedclinical(self):
        """
        clinical table with some additional info
        """
        self.init_table(WsiMirrorMeta, "extendedclinical")
        return self.__extendedclinical

    @property
    def samples(self):
        """
        sampleid and slideid translation
        """
        self.init_table(WsiMirrorMeta, "samples")
        return self.__samples


class WsiMirrorCellTypeMeta(WsiMirrorBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__batch = None
        self.__exprmarkers = None
        self.__exprphenotype = None
        self.__mergeconfig = None
        self.__phenotype = None

    @property
    def batch(self):
        """
        the batch id tables
        """
        self.init_table(WsiMirrorCellTypeMeta, "batch")
        return self.__batch

    @property
    def exprmarkers(self):
        """
        the expression markers and their bit values
        """
        self.init_table(WsiMirrorCellTypeMeta, "exprmarkers")
        return self.__exprmarkers

    @property
    def exprphenotype(self):
        """
        the expression markers and their bit values
        """
        self.init_table(WsiMirrorCellTypeMeta, "exprphenotype")
        return self.__exprphenotype

    @property
    def mergeconfig(self):
        """
        merge config data that has information on how the segmentation
        data was merged, opal to target translations, and colors for display
        """
        self.init_table(WsiMirrorCellTypeMeta, "mergeconfig")
        return self.__mergeconfig

    @property
    def phenotype(self):
        """
        the phenotype string to ptype translation
        """
        self.init_table(WsiMirrorCellTypeMeta, "phenotype")
        return self.__phenotype


class WsiMirrorCorrections(WsiMirrorBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__affine = None
        self.__align = None
        self.__calibrations = None
        self.__duplicates = None
        self.__fieldoverlaps = None

    @property
    def affine(self):
        """
        affine transformation for HPF to QPtiff
        """
        self.init_table(WsiMirrorCorrections, "affine")
        return self.__affine

    @property
    def align(self):
        """
        parameters used to align the HPFs
        """
        self.init_table(WsiMirrorCorrections, "align")
        return self.__align

    @property
    def calibrations(self):
        """
        batch correction values
        """
        self.init_table(WsiMirrorCorrections, "calibrations")
        return self.__calibrations

    @property
    def duplicates(self):
        """
        used to capture duplicated cells in the database and remove them
        """
        self.init_table(WsiMirrorCorrections, "duplicates")
        return self.__duplicates

    @property
    def fieldoverlaps(self):
        """
        used to define the primary and secondary areas of the HPFs
        """
        self.init_table(WsiMirrorCorrections, "fieldoverlaps")
        return self.__fieldoverlaps


class WsiMirrorControls(WsiMirrorBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__ctrlcores = None
        self.__ctrlfluxes = None
        self.__ctrlsamples = None

    @property
    def ctrlcores(self):
        """
        Control TMA cores
        """
        self.init_table(WsiMirrorControls, "ctrlcores")
        return self.__ctrlcores

    @property
    def ctrlfluxes(self):
        """
        control tma flux values
        """
        self.init_table(WsiMirrorControls, "ctrlfluxes")
        return self.__ctrlfluxes

    @property
    def ctrlsamples(self):
        """
        control tma samples
        """
        self.init_table(WsiMirrorControls, "ctrlsamples")
        return self.__ctrlsamples


class WsiMirrorHPFs(WsiMirrorBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__exposures = None
        self.__hpf = None
        self.__hpfall = None

    @property
    def exposures(self):
        """
        image exposures for HPF/layes
        """
        self.init_table(WsiMirrorHPFs, "exposures")
        return self.__exposures

    @property
    def hpf(self):
        """
        table with the hpfs and their locations in the good tissue area only
        """
        self.init_table(WsiMirrorHPFs, "hpf")
        return self.__hpf

    @property
    def hpfall(self):
        """
        table with the hpfs and their locations
        """
        self.init_table(WsiMirrorHPFs, "hpfall")
        return self.__hpfall


class WsiMirrorGeoms(WsiMirrorBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__annotations = None
        self.__cellgeom = None
        self.__cellpos = None
        self.__cellposwithgtdist = None
        self.__fieldgeometry = None
        self.__rtanno_b = None

    @property
    def annotations(self):
        """
        the annotations
        """
        self.init_table(WsiMirrorGeoms, "annotations")
        return self.__annotations

    @property
    def cellgeom(self):
        """
        table of cell geometeries (cellid, hpfid, tileindex)
        """
        self.init_table(WsiMirrorGeoms, "cellgeom")
        return self.__cellgeom

    @property
    def cellpos(self):
        """
        the positions of every cell
        """
        self.init_table(WsiMirrorGeoms, "cellpos")
        return self.__cellpos

    @property
    def cellposwithgtdist(self):
        """
        the positions of every cell with distances to boundaries
        """
        self.init_table(WsiMirrorGeoms, "cellposwithgtdist")
        return self.__cellposwithgtdist

    @property
    def fieldgeometry(self):
        """
        The HPF geometries
        """
        self.init_table(WsiMirrorGeoms, "fieldgeometry")
        return self.__fieldgeometry

    @property
    def rtanno_b(self):
        """
        the 'reduced' tumor annotations
        """
        self.init_table(WsiMirrorGeoms, "rtanno_b")
        return self.__rtanno_b


class WsiMirrorCellTables(WsiMirrorBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__cellall = None
        self.__celltag = None
        self.__randomcell = None
        self.__neighbors = None
        self.__neighborsdr = None
        self.__neighborsrr = None

    @property
    def cellall(self):
        """
        table of all cells in the database before batch corrections
        """
        self.init_table(WsiMirrorCellTables, "cellall")
        return self.__cellall

    @property
    def celltag(self):
        """
        the table of all cells in the database after batch corrections
        """
        self.init_table(WsiMirrorCellTables, "celltag")
        return self.__celltag

    @property
    def randomcell(self):
        """
        table of random cells
        """
        self.init_table(WsiMirrorCellTables, "randomcell")
        return self.__randomcell

    @property
    def neighbors(self):
        """
        table neighbors
        """
        self.init_table(WsiMirrorCellTables, "neighbors")
        return self.__neighbors

    @property
    def neighborsdr(self):
        """
        table of neighbors data - random
        """
        self.init_table(WsiMirrorCellTables, "neighborsdr")
        return self.__neighborsdr

    @property
    def neighborsrr(self):
        """
        table of neighbors random - random
        """
        self.init_table(WsiMirrorCellTables, "neighborsrr")
        return self.__neighborsrr

    # @property
    # def cellposzindex(self):
    #    self.init_table("cellposzindex")
    #    return self.__cellposzindex

    # @property
    # def cellzindex(self):
    #    self.init_table("cellzindex")
    #    return self.__cellzindex

    # @property
    # def densitytablecd8(self):
    #    self.init_table("densitytablecd8")
    #    return self.__densitytablecd8

    # @property
    # def hotspotcd8(self):
    #    self.init_table("hotspotcd8")
    #    return self.__hotspotcd8
    # flatflux, globalavg,gridarea,griddefinition,gridgeometry,hotspot,imstat,
    # loadfiles, loadfilesp,meanflux, normflux, overlapgeometry,overlaplayers,
    # overlaps, qptiff, rawflux, rect, sigma, slides, tumorareas, tumorgeometry
    # zindexlookup


class WsiMirrorSchema(WsiMirrorBase):
    """
    Class to change/modify things at the wsi/database
    with methods for generic database upkeep
    protocols such as checking sql function arguments
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__wsi_tables = None
        self.__wsi_procedures = None
        self.__wsi_functions = None

    @property
    def wsi_tables(self):
        """
        a dataframe of tables in the database
        """
        self.__init_wsibase_table("tables")
        return self.__wsi_tables

    @property
    def wsi_procedures(self):
        """
        a dataframe of procedures in the database
        """
        self.__init_wsibase_table("procedures")
        return self.__wsi_procedures

    @property
    def wsi_functions(self):
        """
        a dataframe of functions in the database
        """
        self.__init_wsibase_table("functions")
        return self.__wsi_functions

    def __init_wsibase_table(self, table_type):
        """
        initialize a table property if
        it is empty

        Args:
            table_type: 'table', 'procedures', or 'functions' to get the table
            for
        """
        if not self.checkattr(WsiMirrorSchema, f"wsi_{table_type}"):
            self.__set_wsibase_table(table_type)

    def __set_wsibase_table(self, table):
        """
        set a table property

        Args:
            table_type: 'table', 'procedures', or 'functions' to get the table
            for
        """
        self.setattr_byname(
            WsiMirrorSchema, f"wsi_{table}", getattr(self, f"list_{table}")()
        )

    def list_tables(self):
        """
        list all tables in the current database and return as a dataframe
        """
        sql = """
            SELECT *
            FROM information_schema.tables
            order by 3
            """
        #
        return self.query(sql)

    def list_procedures(self):
        """
        Lists the stored procedures in the current database and return as a
        dataframe
        """
        sql = """
            select SPECIFIC_NAME, ROUTINE_NAME
            from INFORMATION_SCHEMA.ROUTINES
            where ROUTINE_TYPE = 'PROCEDURE'
            """
        #
        return self.query(sql)

    def list_functions(self):
        """
        Lists the stored functions in the current database and return as a
        dataframe
        """
        sql = """
            select SPECIFIC_NAME, ROUTINE_NAME
            from INFORMATION_SCHEMA.ROUTINES
            where ROUTINE_TYPE = 'FUNCTION'
            """
        #
        return self.query(sql)

    def get_params(self, procedure):
        """
        Gets the input parameters for a stored procedure or
        function from the data base
        """
        sql = f"""
            select  
            'Parameter_name' = name,  
            'Type' = type_name(user_type_id),  
            'Length' = max_length,  
            'Prec' = case when type_name(system_type_id) = 'uniqueidentifier' 
                then precision  
                else OdbcPrec(system_type_id, max_length, precision) end,  
            'Scale' = OdbcScale(system_type_id, scale),  
            'Param_order' = parameter_id,  
            'Collation' = convert(sysname, 
                case when system_type_id in (35, 99, 167, 175, 231, 239)  
                then ServerProperty('collation') end)  
            from sys.parameters where object_id = object_id('{procedure}')
            """
        #
        return self.query(sql)


class WsiMirror(
    WsiMirrorMeta,
    WsiMirrorCellTypeMeta,
    WsiMirrorCorrections,
    WsiMirrorControls,
    WsiMirrorHPFs,
    WsiMirrorGeoms,
    WsiMirrorCellTables,
    WsiMirrorSchema,
):
    """
    Class to change/modify things at the wsi/database
    level

    Args:
        use_default_colors: use the mixing matrix from the original
            astropath publication
        mixing_matrix: use an inputted mixing_matrix (a pandas df:
            (layer #, hexcolor)). superceded by use_default_colors
    """

    def __init__(
        self,
        *args,
        use_default_colors=False,
        input_mixing_matrix=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.__use_default_colors = use_default_colors
        self.__input_mixing_matrix = input_mixing_matrix
        self.__mixing_matrix = None

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.setattr_byname(WsiMirror, "mixing_matrix", None)

    @property
    def default_mixing_matrix(self):
        """
        The default colors applied in the original astropath
        publication.
        """
        mixing_data = [
            [0, "#0000FF"],
            [1, "#7BC043"],
            [2, "#F4E76F"],
            [3, "#EE4035"],
            [4, "#F37736"],
            [5, "#2CBECC"],
            [6, "#B361B4"],
            [7, "#000000"],
        ]
        return pd.DataFrame(mixing_data, columns=("layer", "Color"))

    @property
    def db_mixing_matrix(self):
        """ "
        the mixing matrix in the database choosen
        """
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
        if not self.checkattr(WsiMirror, "mixing_matrix"):
            if self.__use_default_colors:
                self.mixing_matrix = self.default_mixing_matrix
            elif self.__input_mixing_matrix is not None:
                self.mixing_matrix = self.__input_mixing_matrix
            else:
                self.mixing_matrix = self.db_mixing_matrix
        #
        return self.__mixing_matrix

    @mixing_matrix.setter
    def mixing_matrix(self, hexcolors):
        #
        m = np.zeros((len(hexcolors), 3))
        #
        for n in np.arange(len(hexcolors)):
            c1 = hexcolors["Color"].iloc[n][1:]
            for a in range(3):
                idx = 2 * a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        self.__mixing_matrix = m / 256
