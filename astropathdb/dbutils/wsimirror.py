"""
mirrors the wsi database tables
"""
from .wsitools import wsiUpkeep

class wsiMirror(wsiUpkeep):
    """
    class to mirror the database tables as 
    properties. We can get subsets of the 
    table using the set_table method.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    @wsiUpkeep.database.setter
    def database(self, value):
        self.sciBase_database_setter(value)
        self.wsiMirror_database_setter()
    
    def wsiMirror_database_setter(self):
        """
        remove all table properties when 
        switching to a new database
        """
        self.clear_class_attr('wsiMirror')

    @property
    def affine(self):
        self.init_table('affine')
        return self.__affine
    
    @property
    def align(self):
        self.init_table('align')
        return self.__align
    
    @property
    def annotations(self):
        self.init_table('annotations')
        return self.__annotations

    @property
    def batch(self):
        self.init_table('batch')
        return self.__batch
    
    @property
    def calibrations(self):
        self.init_table('calibrations')
        return self.__calibrations
    
    @property
    def cellall(self):
        self.init_table('cellall')
        return self.__cellall
    
    @property
    def cellgeom(self):
        self.init_table('cellgeom')
        return self.__cellgeom
    
    @property
    def cellpos(self):
        self.init_table('cellpos')
        return self.__cellpos
    
    @property
    def cellposzindex(self):
        self.init_table('cellposzindex')
        return self.__cellposzindex
    
    @property
    def celltag(self):
        self.init_table('celltag')
        return self.__celltag
    
    @property
    def cellzindex(self):
        self.init_table('cellzindex')
        return self.__cellzindex
    
    @property
    def clinical(self):
        self.init_table('clinical')
        return self.__clinical
    
    @property
    def cohort(self):
        self.init_table('cohort')
        return self.__cohort
    
    @property
    def constants(self):
        self.init_table('constants')
        return self.__constants
    
    @property
    def cores(self):
        self.init_table('cores')
        return self.__cores
    
    @property
    def ctrlcores(self):
        self.init_table('ctrlcores')
        return self.__ctrlcores
    
    @property
    def ctrlfluxes(self):
        self.init_table('ctrlfluxes')
        return self.__ctrlfluxes
    
    @property
    def ctrlsamples(self):
        self.init_table('ctrlsamples')
        return self.__ctrlsamples
    
    @property
    def densitytablecd8(self):
        self.init_table('densitytablecd8')
        return self.__densitytablecd8
    
    @property
    def duplicates(self):
        self.init_table('duplicates')
        return self.__duplicates
    
    @property
    def exposures(self):
        self.init_table('exposures')
        return self.__exposures
    
    @property
    def exprmarkers(self):
        self.init_table('exprmarkers')
        return self.__exprmarkers
    
    @property
    def exprphenotype(self):
        self.init_table('exprphenotype')
        return self.__exprphenotype
    
    @property
    def extendedclinical(self):
        self.init_table('extendedclinical')
        return self.__extendedclinical
    
    @property
    def fieldgeometry(self):
        self.init_table('fieldgeometry')
        return self.__fieldgeometry
    
    @property
    def fieldoverlaps(self):
        self.init_table('fieldoverlaps')
        return self.__fieldoverlaps
    
    @property
    def hotspotcd8(self):
        self.init_table('hotspotcd8')
        return self.__hotspotcd8
    
    @property
    def hpf(self):
        self.init_table('hpf')
        return self.__hpf
    
    @property
    def hpfall(self):
        self.init_table('hpfall')
        return self.__hpfall
    
    @property
    def markers(self):
        self.init_table('markers')
        return self.__markers
    # buggy
    @property
    def mergeconfig(self):
        self.init_table('mergeconfig')
        return self.__mergconfig
    
    @property
    def neighbors(self):
        self.init_table('neighbors')
        return self.__neighbors
    
    @property
    def neighborsdr(self):
        self.init_table('neighborsdr')
        return self.__neighborsdr
    
    @property
    def neighborsrr(self):
        self.init_table('neighborsrr')
        return self.__neighborsrr
    
    @property
    def phenotype(self):
        self.init_table('phenotype')
        return self.__phenotype
    
    @property
    def randomcell(self):
        self.init_table('randomcell')
        return self.__randomcell
    
    @property
    def responders(self):
        self.init_table('responders')
        return self.__responders
    
    @property
    def rtanno_b(self):
        self.init_table('rtanno_b')
        return self.__rtanno_b
    
    @property
    def samples(self):
        self.init_table('samples')
        return self.__samples
    
    def init_table(self, table):
        """
        initialize a table property if
        it does not exist
        
        Args:
            table: the name of the table/property
        """
        if not hasattr(self, f"_wsiMirror__{table}"):
            self.set_table(table)

    def set_table(self, table):
        """
        set a table property
        
        Args:
            table: the name of the table/property
        """
        setattr(self, f"_wsiMirror__{table}",
            self.get_sql_table(table))
        #
    
    def subset_table(self, table, *args, **kwargs):
        """
        subset a table property with provided args
        
        Args:
            table: the name of the table/property
            *args: the filter criteria added without clauses
            **kwargs: the key word args for get_sql_table
        """
        setattr(self, f"_wsiMirror__{table}",
            self.get_sql_table(table, *args, **kwargs))
        
    def clear_class_attr(self, classname):
        """
        clear all attributes associated with a
        particular class
        """
        matching = [s for s in dir(self) if classname in s] 
        for match in matching:
            delattr(self, match)