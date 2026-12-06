"""T-SQL fragments of the CD8 hotspot batches.

Each fragment is a :meth:`str.format` template ported from a procedure of the
``wsi_global_tables`` repository, read-only: the procedure's parameters are declared
variables or literals, and the tables it writes are ``#temp`` tables or table variables.
Each comment names the source and the changes beyond that.
"""

# pCaptureDensity.sql @samples_included: every sample, or those in {where}.
SAMPLES = """\
set nocount on;
create table #samps (sampleid int primary key);
insert into #samps select sampleid from dbo.Samples{where} order by sampleid;
"""

# ReduceTAnno.sql: dbo.fReduceTAnno(@buf) and dbo.fRTField() inlined as table variables.
REDUCED_TUMOR_FIELDS = """\
declare @buf float = {buffer};
declare @t0 table (sampleid int not null, geom geometry not null);
insert into @t0 select sampleid, ganno.Reduce(10) from dbo.Annotations
 where lname = 'tumor' and sampleid in (select sampleid from #samps);
declare @t1x table (sampleid int not null, geom geometry not null);
insert into @t1x select t.sampleid, e.geom from @t0 t cross apply WSI.dbo.STExtract(t.geom, 1) e where e.sid = 1;
declare @t2x table (sampleid int not null, geom geometry not null);
insert into @t2x select sampleid, geom.STBuffer(@buf) from @t1x;
declare @t3x table (geom geometry not null, sampleid int not null);
insert into @t3x select geometry::UnionAggregate(geom).Reduce(5), sampleid from @t2x group by sampleid;
declare @t4x table (sampleid int not null, gid int not null, sid int not null, geom geometry not null);
insert into @t4x select t.sampleid, e.* from @t3x t cross apply WSI.dbo.STExtract(t.geom, 1) e;
declare @t5x table (sampleid int not null, geom geometry not null);
insert into @t5x select sampleid, geom.STBuffer(-@buf) from @t4x where sid = 1;
declare @rtanno table (sampleid int not null, RTAnno geometry not null);
insert into @rtanno select sampleid, geometry::UnionAggregate(geom).Reduce(5) from @t5x group by sampleid;
declare @t7x table (sampleid int not null, hpfid int not null, geom geometry not null);
insert into @t7x select r.sampleid, h.hpfid, r.RTAnno from @rtanno r, dbo.HPF h where r.sampleid = h.sampleid;
declare @t8x table (sampleid int not null, hpfid int not null, primarea float not null,
  annofrac float not null, tumorarea float not null, tannoarea float not null);
insert into @t8x select r.sampleid, r.hpfid, f.primarea, annofrac,
  f.gprim.STIntersection(r.geom).STArea(), f.ganno.STIntersection(r.geom).STArea()
from dbo.FieldGeometry f, @t7x r where f.hpfid = r.hpfid;
declare @rtfield table (sampleid int not null, hpfid int not null, primarea float, annofrac float,
  tumorarea float, tumorfrac float, tannoarea float, tannofrac float);
insert into @rtfield select sampleid, hpfid, primarea, annofrac, tumorarea, tumorarea/primarea,
  tannoarea, tannoarea/primarea from @t8x;
"""

# pGetHotSpotRanked.sql into #hotspot_result. The ranking phenotype is the literal
# {ptype}, and its flux sum {flux} is static in place of sp_executesql. The rank r
# breaks ties by hpfid, and the fraction p is computed from the stored r.
RANKED_FIELDS = """\
declare @tlo float = {tumor_low}, @thi float = {tumor_high};
declare @t1 table (sampleid int not null, hpfid int not null, primarea float not null, annoarea float not null);
insert into @t1 select f.sampleid, f.hpfid, primarea, primarea * annofrac from @rtfield f
 where f.tumorfrac between @tlo and @thi and f.annofrac >= {annotation_fraction}
 group by f.sampleid, f.hpfid, primarea, primarea * annofrac;
declare @t3 table (hpfid int not null, cellcount bigint not null);
insert into @t3 select a.hpfid, count(*) from dbo.CellTag a
 where a.ptype = {ptype} and a.sampleid in (select sampleid from #samps) group by a.hpfid;
declare @t4 table (hpfid int not null, cellflux float not null);
insert into @t4 select hpfid, sum({flux}) cellflux from dbo.CellTag
 where sampleid in (select sampleid from #samps) group by hpfid;
declare @t5 table (sampleid int, hpfid int, annoarea float, primarea float, cellcount bigint, cell_d float);
insert into @t5 select a.sampleid, a.hpfid, a.annoarea, primarea, coalesce(cellcount, 0),
  coalesce(cellcount, 0)/a.primarea from @t1 a left outer join @t3 b on a.hpfid = b.hpfid OPTION (RECOMPILE);
declare @t6 table (sampleid int, hpfid int, annoarea float, primarea float, cellflux float, cellflux_d float);
insert into @t6 select a.sampleid, a.hpfid, a.annoarea, primarea, coalesce(cellflux, 0),
  coalesce(cellflux, 0)/a.primarea from @t1 a left outer join @t4 b on a.hpfid = b.hpfid OPTION (RECOMPILE);
declare @t7 table (sampleid int not null, hpfid int not null, annoarea float not null, primarea float not null,
  cellcount int not null, cell_d float not null, cellflux float not null, cellflux_d float not null, r int not null);
insert into @t7 select a.sampleid, a.hpfid, a.annoarea, a.primarea, cellcount, cell_d, cellflux, cellflux_d,
  Row_Number() over(partition by a.sampleid order by cell_d desc, cellflux desc, a.hpfid)
 from @t5 a, @t6 b where a.sampleid = b.sampleid and a.hpfid = b.hpfid OPTION (RECOMPILE);
declare @t8 table (sampleid int not null, hpfid int not null, annoarea float not null, primarea float not null,
  cellcount int not null, cell_d float not null, cellflux float not null, cellflux_d float not null, r int not null, p float);
insert into @t8 select a.sampleid, hpfid, annoarea, primarea, cellcount, cell_d, cellflux, cellflux_d, r,
  Ceiling((r - 1)/(nn / 100)) / 100
 from @t7 a, (select sampleid, cast(count(*) as float) nn from @t7 group by sampleid) as b
 where a.sampleid = b.sampleid;
create table #hotspot_result (sampleid int not null, hpfid int not null, annoarea float not null,
  primarea float not null, cellcount int not null, cell_d float not null, cellflux float not null,
  cellflux_d float not null, r int not null, p float);
insert into #hotspot_result
select c.sampleid, coalesce(hpfid, 0), coalesce(annoarea, 0), coalesce(primarea, 0), coalesce(cellcount, 0),
  coalesce(cell_d, 0), coalesce(cellflux, 0), coalesce(cellflux_d, 0), coalesce(r, 0), c.p
from (select sampleid, p from (select distinct sampleid from @t8) a, (select distinct p from @t8) b) c
 left outer join @t8 a on a.p = c.p and a.sampleid = c.sampleid;
"""

# pCaptureDensity.sql: the quantile list {quantile_list}, the ranked fields as #hot
# with mrank {mrank} and run {run}, and #dens_data.
DENSITY_INPUTS = """\
declare @q varchar(max) = '{quantile_list}';
declare @qt table (t varchar(20), q int);
insert into @qt select REVERSE(PARSENAME(REPLACE(REVERSE(mval), '-', '.'), 1)),
  REVERSE(PARSENAME(REPLACE(REVERSE(mval), '-', '.'), 2)) from (select value as mval from string_split(@q, ',')) a;
declare @mq int = (select max(q) from @qt);
create table #hot (sampleid int not null, hpfid int not null, mrank float not null, run int not null, area float not null);
insert into #hot select sampleid, hpfid, {mrank}, {run}, annoarea from #hotspot_result;
create table #dens_data (sampleid int NULL, qt bigint NULL, ptype int NULL, dens float NULL,
  expression varchar (max) NULL, TotalQuantiles varchar (max) NULL, expr varchar(max) NULL, mrank float NULL, run int NULL);
declare @mp int = (select max(ptype) + 1 from dbo.Phenotype);
"""

# pCreateQuantiles.sql into #qs_{m}. dbo.fGetExpr is the literal row ({val}, {bit},
# 'Opal{opal}', '{target}') in @g_{m}, the marker's flux column {flux} stands in place of
# the per-database CASE, and cells of equal flux are numbered by cellid.
MARKER_TERTILES = """\
declare @g_{m} table (val int, b int, Opal varchar(100), t varchar(100));
insert into @g_{m} values ({val}, {bit}, 'Opal{opal}', '{target}');
declare @t1_{m} table (val int, b int, opal varchar(20), t varchar(20), q int);
insert into @t1_{m} select e.*, q from @g_{m} e, @qt a where a.t = e.t;
create table #my_sub_{m} (sampleid int, hpfid int, cellid bigint, ptype tinyint, flux float, val int, b int, q int);
insert into #my_sub_{m}
select c.sampleid, c.hpfid, c.cellid, c.ptype, c.{flux} AS flux, val, (8+(@mq * b)) b, q
from dbo.CellTag c, @t1_{m}, #samps s
where (c.exprPhenotype & val) = val and c.{flux} is not null and c.sampleid = s.sampleid
OPTION (RECOMPILE);
create table #my_sub1_{m} (sampleid int, hpfid int, cellid bigint, ptype tinyint, flux float, qt bigint);
insert into #my_sub1_{m}
SELECT sampleid, hpfid, cellid, ptype, flux,
  a.val + POWER(2, (CEILING(ROW_NUMBER() OVER (partition by a.val ORDER BY flux ASC, cellid ASC) / (c / q))+b)) AS qt
FROM #my_sub_{m} a, (select CAST(COUNT(*) + 1 AS FLOAT) c, val FROM #my_sub_{m} group by val) b
where a.val = b.val OPTION (RECOMPILE);
drop table #my_sub_{m};
create table #qs_{m} (sampleid int not null, hpfid bigint not null, cellid bigint not null, ptype tinyint not null,
  flux float not null, qt bigint not null);
insert into #qs_{m}
select sampleid, hpfid, cellid, ptype, sum(flux) flux, sum(qt) qt from #my_sub1_{m} group by sampleid, hpfid, cellid, ptype;
drop table #my_sub1_{m};
"""

# pCumDensityAcrossFieldsByQuantiles.sql and pCumDensityAcrossFields.sql into #dens_data,
# reading @g_{m} and #qs_{m}. The tertile labels come from {labels}, and
# dbo.fGetHPFCountsByExpressionMarker is reduced to a per-cell expression label,
# equivalent for one marker.
MARKER_DENSITIES = """\
select h.sampleid, h.hpfid, h.mrank, h.run, h.area / {area_unit} area, p.ptype, a.qt
into #hlq_{m} from #hot h, dbo.Phenotype p, (select distinct qt from #qs_{m}) a;
select h.sampleid, h.mrank, h.run, h.ptype, h.qt, sum(h.area) area, sum(c) c into #ctq_{m}
from (select h.sampleid, h.hpfid, h.mrank, h.run, h.ptype, h.qt, h.area, coalesce(c, 0) c
 from (select t.sampleid, t.hpfid, t.qt, t.ptype, count(*) c from #qs_{m} t group by t.sampleid, t.hpfid, t.qt, t.ptype) a
 right outer join #hlq_{m} h on a.hpfid = h.hpfid and a.ptype = h.ptype and a.sampleid = h.sampleid and a.qt = h.qt) h
group by h.sampleid, h.mrank, h.run, h.ptype, h.qt;
drop table #hlq_{m};
select a.sampleid, qt, ptype, case when area = 0 then 0 else (cnt / area) end as dens,
  '{expression}' as expression, @q as TotalQuantiles, mrank, run
into #cdq_{m} from (
 select d.sampleid, qt, ptype, mrank, run,
  sum(d.c) over (partition by sampleid, qt, ptype, run order by mrank asc rows between unbounded preceding and current row) cnt,
  sum(d.area) over (partition by sampleid, qt, ptype, run order by mrank asc rows between unbounded preceding and current row) area
 from #ctq_{m} d) a;
drop table #ctq_{m};
declare @tq_{m} table (val bigint, mytype varchar(max), t varchar(20));
insert into @tq_{m} select power(2, (8+(@mq*b))+c), concat_ws(':', e.t, concat_ws('of', cast(c as varchar(2)), cast(q as varchar(1)))), e.t
from @g_{m} e, @qt a, {labels} n (c)
where a.t = e.t;
select sampleid, qt, ptype, dens, expression,
  string_agg(b.mytype, '_') within group(order by b.t) as TotalQuantiles, expr, mrank, run
into #ccq_{m} from (
 select sampleid, qt, ptype, dens, expression,
  string_agg(c.t+(case when (a.qt & c.val) = c.val then '+' else '-' end), '') within group(order by c.t) as expr, mrank, run
 from #cdq_{m} a, @g_{m} c group by sampleid, qt, ptype, dens, expression, mrank, run) a, @tq_{m} b
where (a.qt & b.val) = b. val
group by sampleid, qt, ptype, dens, expression, expr, mrank, run;
drop table #cdq_{m};
insert into #dens_data
select sampleid, qt, ptype, dens, expression, TotalQuantiles, expr, mrank, run from #ccq_{m}
union all
select sampleid, qt, @mp as ptype, sum(dens), expression, TotalQuantiles, expr, mrank, run from #ccq_{m}
group by sampleid, qt, mrank, expression, TotalQuantiles, expr, mrank, run;
drop table #ccq_{m};
select sampleid, hpfid, expr, ptype, count(*) c into #hc_{m} from (
 select a.sampleid, a.hpfid, a.ptype, t+(case when (a.exprPhenotype & val) = val then '+' else '-' end) expr
 from dbo.CellTag a, @g_{m} g where a.sampleid in (select sampleid from #samps)) x
group by sampleid, hpfid, expr, ptype;
select h.sampleid, h.hpfid, h.mrank, h.run, h.area / {area_unit} area, p.ptype, expr
into #hl_{m} from #hot h, dbo.Phenotype p, (select distinct expr from #hc_{m}) e;
select h.sampleid, h.mrank, h.run, h.ptype, h.expr, sum(h.area) area, sum(c) c into #ct_{m}
from (select h.sampleid, h.hpfid, h.mrank, h.run, h.ptype, h.expr, h.area, coalesce(c, 0) c
 from #hc_{m} a right outer join #hl_{m} h on a.hpfid = h.hpfid and a.ptype = h.ptype
  and a.sampleid = h.sampleid and a.expr = h.expr) h
group by h.sampleid, h.mrank, h.run, h.ptype, h.expr;
drop table #hc_{m}; drop table #hl_{m};
select a.sampleid, 1 as qt, ptype, case when area = 0 then 0 else (cnt / area) end as dens,
  '{expression}' as expression, cast(NULL as varchar(max)) as TotalQuantiles, expr, mrank, run
into #cd_{m} from (
 select d.sampleid, ptype, mrank, expr, run,
  sum(d.c) over (partition by sampleid, ptype, expr, run order by mrank asc rows between unbounded preceding and current row) cnt,
  sum(d.area) over (partition by sampleid, ptype, expr, run order by mrank asc rows between unbounded preceding and current row) area
 from #ct_{m} d) a;
drop table #ct_{m};
insert into #dens_data
select * from #cd_{m}
union all
select sampleid, qt, @mp as ptype, sum(dens), expression, TotalQuantiles, expr, mrank, run from #cd_{m}
group by sampleid, qt, mrank, expression, TotalQuantiles, expr, mrank, run
union all
select sampleid, qt, ptype, sum(dens), '0' as expression, TotalQuantiles, '0' as expr, mrank, run from #cd_{m}
group by sampleid, qt, ptype, mrank, expression, TotalQuantiles, mrank, run;
drop table #cd_{m};
drop table #qs_{m};
"""

# pCaptureDensity.sql, cleaning and naming into #long_results, with the literal ptype
# list {ptypes}.
DENSITY_NAMES = """\
create table #clean (id int identity, sampleid int not null, qt bigint not null, ptype int not null, dens float not null,
  expression varchar(max) not null, TotalQuantiles varchar(max), expr varchar(max) not null, mrank float not null, run int not null);
insert into #clean (sampleid, qt, ptype, dens, expression, TotalQuantiles, expr, mrank, run)
select sampleid, qt, ptype, dens, expression, TotalQuantiles, expr, mrank, run from #dens_data
where expression not in('0') and mrank > 0
union all
select sampleid, qt, ptype, avg(dens) dens, 'all' expression, TotalQuantiles, 'all' expr, mrank, run from #dens_data
where expression = '0' and mrank > 0
group by sampleid, qt, ptype, expression, TotalQuantiles, mrank, run
order by sampleid, mrank, run, ptype, expression, expr desc, TotalQuantiles;
create table #long_results (id int not null, sampleid int not null, mytype varchar(max), dens float not null,
  mrank float not null, run int not null, expression varchar(max) not null);
insert into #long_results
select a.id, a.sampleid, concat_ws (';', Phenotype, expr, TotalQuantiles) mytype, dens, mrank, run, expression
from #clean a, (select phenotype, ptype from dbo.Phenotype union all select 'all' Phenotype, (max(ptype) + 1) ptype from dbo.Phenotype) b
where a.ptype = b.ptype and a.ptype in ({ptypes});
"""

# The column definitions of the two tables, as dbo.Hotspot and dbo.DensityTableCD8 hold them.
FIELDS_TABLE = (
    "sampleid int not null, hpfid int not null, annoarea float not null, primarea float not null, "
    "cellcount int not null, cell_d float not null, cellflux float not null, "
    "cellflux_d float not null, r int not null, p float"
)
DENSITY_TABLE = (
    "id int not null, sampleid int not null, mytype varchar(max), dens float not null, "
    "mrank float not null, run int not null, expression varchar(max) not null"
)

# The last statement of a batch: the rows in order, or the rows into a MyDB table.
SELECT_RESULT = "select {columns} from {source} order by {order};\n"
INSERT_RESULT = "insert into MyDB.{table} select {columns} from {source};\n"

# The ordinary queries in the MyDB context around a long job.
CREATE_TABLE = "create table {table} ({definition})"
READ_TABLE = "select {columns} from {table} order by {order}"
DROP_TABLE = "drop table {table}"
