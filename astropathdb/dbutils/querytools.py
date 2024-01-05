"""
basic database query utilities that allow
us to easily build basic queries on the fly.
"""

class queryUtils():
    """
    class for basic query protocols that can 
    be reused to create more advanced queries on 
    the fly with python
    """

    @staticmethod
    def add_sql_filter(sql, *args, where = True):
        """
        add generic sql filters to the end
        of an query

        Args:
            sql: the query string to add to
            *args: the clause strings without the
                clause prefix (i.e. 'and' or 'where')
            where: whether a where clause exists yet 
                or not
        """
        #
        for clause in args:
            #
            if not where:
                sql = f"{sql} where {clause}"
                where = True
            #
            sql = f"{sql} and {clause}"
        #
        return sql

    @staticmethod
    def sql_table_prefix(column, table = None):
        """
        add a table prefix to a column name for
        an sql operation
        
        Args:
            column: the column to edit
            table: the table prefix (if none will just return column)
        """
        if table is not None:
            return f"{table}.{column}"
        return column

    def sql_filter(
        self, column = None, value = None, clause = 'and', 
        include = True, table = None, **_):
        """
        optionally add a basic filter to the end of an
        sql query handling a tuple vs int arguement and 
        whether to include or exclusion value(s)

        Args:
            column: the column to filter
            value: the value(s) to filter with (int or tuple)
            clause: the type of clause (typically 'and' or 'where')
            include: logical to include or exclude
            table: table prefix for the filter
        """
        if value is not None:
            #
            column = self.sql_table_prefix(column, table)
            #
            c = []
            #
            if include:
                c.append(''); c.append('')
            else:
                c.append('not'); c.append('!')
            #
            if isinstance(value, tuple):
                return f"{clause} {column} {c[0]} in {value}"
            else:
                return f"{clause} {column} {c[1]} = {value}"
            #
        return ''
    
    def sql_between_filter(
        self, column = None, x = None, y = None, 
        clause = 'and', include = True, table = None, **_):
        """
        optionally add a basic filter to the end of an
        sql query handling a tuple vs int arguement and 
        whether to include or exclusion value(s)

        Args:
            column: the column to filter
            x: the left side of the between
            y: the right side of the between 
            clause: the type of clause (typically 'and' or 'where')
            include: logical to include or exclude
            table: table prefix for the filter
        """
        if x is not None and y is not None:
            #
            column = self.sql_table_prefix(column, table)
            #
            if include:
                c = ''
            else:
                c = 'not'
            #
            return f"{clause} {column} {c} between {x} and {y}"
            #
        return ''
    
    def sql_bit_filter(
        self, column = None, value = None, clause = 'and', 
        include = True, unique = None, table = None, **_):
        """
        optionally add a basic filter to the end of an
        sql query handling a tuple vs int arguement and 
        whether to include or exclusion value(s)

        Args:
            column: the column to filter
            value: the value(s) to filter with (int)
            clause: the type of clause (typically 'and' or 'where')
            include: logical to include or exclude
            unique: whether the filter should include the unqiue bit
                integer comparison or return all +/- combinations
            table: table prefix for the filter
        """
        if value is not None:
            #
            column = self.sql_table_prefix(column, table)
            #
            c = []
            #
            if include:
                c.append(''); c.append(value)
            else:
                c.append('!'); c.append(0)
            #
            if unique: 
                return f"{clause} {column} = {value}"
            else:
                return f"{clause} ({column} & {value}) = {c[1]}"
            #
        return ''
    
    def construct_query(self, from_clause, *args, top_n = '', col_names = '*'):
        """
        constructs a basic query for the database 
        given a from clause and other things
        
        Args:
            from_clause: the name of the table to pull or a from clause ( '(...) spec')
            *args: will be passed as filter clauses ('where' then 'and' appended)
            top_n: number of top lines to gather
            col_names: optional comma separated list of columns to include
        """
        if top_n != '':
            top_n = f"top {top_n}"
        #
        sql = f"select {top_n} {col_names} from {from_clause}"
        #
        return self.add_sql_filter(sql, *args, where = False)

class apQueryUtils(queryUtils):
    """
    class with query filters and protocols
    specific for the astropath databases
    """

    def sql_ptype_filter(self, ptype = None, **kwargs):
        """
        optionally add a ptype filter to the end of a query

        Args:
            ptype: the ptype(s) to filter on (int or tuple)
            **kwargs: the optional arguments for sql_filter
        """
        return self.sql_filter('ptype', ptype, **kwargs)
    
    def sql_expr_filter(self, expr = None, unique = False, **kwargs):
        """
        optionally add an expression marker
        filter to the end of a query

        Args:
            expr: expr to filter on
            unique: only positive for the specified 
                expression status vs positive for
                all combinations (logical)
            **kwargs: the optional arguments for sql_bit_filter
        """
        return self.sql_bit_filter(
            'exprPhenotype', expr, unique = unique, **kwargs)
    
    def sql_cell_type_filters(
        self, ptype_clause = 'and', expr_clause = 'and', **kwargs):
        """
        add cell type filters to a query for both expr and ptype

        Args:
            sql: sql query to add to
            **kwargs: the kwargs for add_ptype_filter and add_expr_filter
        """
        a = self.sql_ptype_filter(clause = ptype_clause, **kwargs)
        b = self.sql_expr_filter(clause = expr_clause, **kwargs)
        #
        return f"{a} {b}"

    def sql_location_filter(
        self, xmin = None, xmax = None, 
        ymin = None, ymax = None, **kwargs):
        """
        optionally add a location filter to 
        the end of a query

        Args:
            xmin: the x minimum for the filter
            xmax: the x maximum for the filter
            ymin: the y minimum for the filter
            ymax: the y maximum for the filter
            **kwargs: the optional arguments for sql_between_filter
        """
        #
        a = self.sql_between_filter('px', xmin, xmax, **kwargs)
        b = self.sql_between_filter('py', ymin, ymax, **kwargs)
        #
        return f"{a} {b}"