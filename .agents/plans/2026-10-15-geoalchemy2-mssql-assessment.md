# GeoAlchemy2 MSSQL migration assessment

Assessed 2026-10-15. Recommended implementation: use native GeoAlchemy2 >=0.20.0
with a narrow AstroPath Geometry subtype that requests native ST_AsBinary for
ordinary column reads. Preserve existing 2D plain-WKB extraction and client-side
decoding; remove broad dialect/type overrides after retaining required additional
spatial function mappings. Avoid server-side EWKB reconstruction on the default
extraction path. This plan is not yet implemented.

## Implementation plan: efficient geometry extraction

### Extraction contract

| Requirement | SQL Server output | Client handling |
|---|---|---|
| Existing default 2D reads | STAsBinary() | Existing gquery WKB decoding |
| Explicit Z/M-preserving extraction | AsBinaryZM() | Dimension-preserving decoding, validated separately |
| SRID preservation when requested | STSrid as a separate column alongside binary geometry | Preserve metadata explicitly; do not assume SRID 0 identifies a CRS |

Default reads keep full-resolution geometry and current output conventions.
Do not substitute ganno2/ganno3 or simplify geometry automatically. Filters and
column projection belong in SQL so only requested rows and attributes are transferred.
The measured direct serializers both complete in roughly 2–4 seconds for the sample;
there is not enough evidence to declare one consistently faster.

### Implementation sequence

1. Raise the GeoAlchemy2 minimum to 0.20.0. At the geometry-column construction seam
   in build_astrodb.py, use a small private Geometry subtype whose binary-output
   function is ST_AsBinary. Set the output policy at type construction so its
   extended-WKB/result-processing metadata remains consistent. Preserve existing
   select(...) and gquery(...) call signatures and column labels. Verify aliases,
   labels, inherited geometry behavior and nested expressions; do not assume changing
   the column type changes every geometry-returning function's result type.
2. Remove the global admin/type dialect-selector replacements and vendored type,
   bind and administration replacements. Use upstream binding, reflection and DDL.
   Do not globally override ST_AsEWKB to emit plain WKB; explicit EWKB must retain
   its actual meaning even though its present performance is unsuitable for default
   extraction. Keep non-MSSQL behavior outside the scope of this application policy.
3. Inventory the additional spatial functions exposed by the old patch. Preserve
   required working mappings in a small compiler extension using SQLAlchemy clauses,
   with correct argument arity, method/property syntax and nested expressions.
   Resolve defective mappings individually; do not silently remove supported
   capabilities or carry forward the comma-based SQL splitter. Remove the vendored
   package only after replacements and imports are complete.
4. Keep existing client-side WKB conversion unless targeted evidence requires a
   change. Treat Z/M plus separate-SRID extraction as an explicit opt-in contract
   requiring focused design and validation before adding any public API. It is not
   a prerequisite for preserving current 2D behavior, and plain WKB is not a general
   replacement for dimensional/SRID-preserving extraction.
5. Update affected docstrings, exports/import references and examples, including
   the claim that geometry support comes from a fork. Review cassette SQL changes;
   preserving STAsBinary may preserve request text, so re-record only changed
   requests. Do not assume all geometry cassettes need replacement.

### Acceptance criteria

- Ordinary mapped-column selects compile to a direct STAsBinary call, without the
  native EWKB header reconstruction, and gquery returns the existing shape/labels.
- Targeted offline tests cover SQL compilation, nested/aliased expressions, retained
  function mappings and native bind processing. Test result processing where the
  chosen subtype is used, including consistency between WKB bytes and extended flags.
- Use AstroDB(username=..., password=..., database="wsi02") with credentials read
  privately from scicreds and no db_connection argument for live comparisons.
  Recheck the same ordered 100 annotations: IDs, exact coordinates, geometry types
  and empty/null handling must match the established behavior. Add focused coverage
  for cell positions and boundaries before claiming package-wide compatibility.
- Verify the candidate completes inside the synchronous CasJobs limit and has
  performance comparable to a direct STAsBinary control on the same data. Compare
  repeated/interleaved measurements rather than enforcing the observed 2–4 seconds
  as a universal threshold. Measure conversion separately from query time.
- Cover empty results, nulls and multipart geometries at the correct seam. If an
  existing defect is discovered outside this migration, report it and re-plan rather
  than silently expanding scope. Validate Z/M and nonzero SRID explicitly before
  claiming support for the optional dimensional extraction contract.
- Check direct-connection reflection and binding separately. Live write tests require
  a designated writable test target and authorization; do not write to wsi02 as part
  of these extraction checks. wsi01 remains blocked by the backend login failure.
- Run the narrowest relevant tests, then uv run ruff check and uv run ruff format
  --check on changed Python files. Report unrun live checks and any required cassette
  re-recording. Do not build documentation unless requested.

### Deferred optimization and upstream work

After the serializer change, benchmark bounded batches and modest concurrency for
larger extractions. Do not choose a batch size or expand concurrency from this
100-row measurement alone. Further transport or decoding optimization needs a new
profile; neither is the demonstrated bottleneck here.

An upstream EWKB performance correction should avoid repeated full-geometry binary
header extraction while retaining supported SRID/Z/M and geometry-type semantics.
The diagnostic Polygon/MultiPolygon CASE rewrite below is evidence, not a production
implementation. An upstream fix is not required to preserve the existing plain-WKB
AstroPath read contract.

No runtime code or dependencies were changed for this assessment. The sections below
retain the source comparison and dated diagnostic evidence supporting this plan.

## Version and local integration

[0.20.0 is the latest stable release and introduces MSSQL support](https://github.com/geoalchemy/geoalchemy2/releases/tag/0.20.0).
[PyPI](https://pypi.org/project/GeoAlchemy2/) also lists 0.21.0rc0 as a prerelease.
The repository already locks and installs 0.20.0; pyproject.toml still permits
versions starting at 0.18. Removing native-support replacements therefore requires
raising that minimum to 0.20.0.

`src/astropathdb/db_io/build_astrodb.py:21-24` imports the local patch and replaces
both GeoAlchemy dialect selectors globally. Importing the patch also registers
function/type compilers that override native implementations. Its Geometry columns
are defined at line 212. Ordinary CasJobs queries compile with `literal_binds=True`
in `dbconnect.py:551`; they do not use DBAPI bind processors. The separate
`DirectDBConnection.open_connection` uses SQLAlchemy reflection at line 864.

## Benefits still supplied by the patch

The [native MSSQL compiler registrations](https://github.com/geoalchemy/geoalchemy2/blob/0.20.0/geoalchemy2/admin/dialects/mssql.py)
cover constructors, serialization, SRID, buffer, area, length, distance, DWithin,
and common spatial predicates, but omit many mappings present in the patch.
Examples with useful simple-argument translations include ST_Centroid,
ST_Boundary, ST_ConvexHull, ST_Intersection, ST_Union, ST_Difference,
ST_SymDifference, ST_GeometryN, ST_PointN, ST_MakeValid and ST_ShortestLine.
Native `ST_Centroid(geom)` currently remains that SQL spelling, whereas the patch
produces SQL Server's `geom.STCentroid()`. This is a real capability difference,
although a source/docs scan found no internal use of these additional functions.
Users can still access them through exposed SQLAlchemy constructs.

The patch also accepts SQL Server `0x...` strings as WKB in its binder. The
[native binder](https://github.com/geoalchemy/geoalchemy2/blob/0.20.0/geoalchemy2/types/dialects/mssql.py)
treats strings as WKT/EWKT and accepts WKBElement/bytes instead. This is distinct
from `SciBase.convert_to_geom`, which independently decodes returned hex strings
and is unaffected by removal of the binder override.

## Reasons to retire the broad overrides

Offline probes against the installed release reproduced these differences:

| Operation | Existing patch on 0.20.0 | Native 0.20.0 |
|---|---|---|
| Geometry bind processor with WKTElement | TypeError: two arguments accepted, three supplied | Plain WKT string |
| Geometry type compilation with defaults | `geometry NOT` | `geometry` |
| ST_SRID | `geom.STSrid()` | `geom.STSrid` |
| ST_Envelope | `geom.STEnvelop()` (misspelled) | Untranslated function; still needs a mapping |
| ST_X | `geom.STX()` (property treated as method) | Untranslated function; still needs a mapping |
| ST_Relate(geom, geom, pattern) | Drops the pattern argument | Untranslated function; still needs a mapping |
| Selecting a Geometry column | Plain `STAsBinary()` | Expression producing EWKB with SRID/Z/M flags |
| ST_AsText | `STAsText()` | `AsTextZM()` |

The bind failure follows from the native type calling the MSSQL binder with
`(type, value, dialect)` while the local replacement only accepts `(type, value)`;
see [native type processing](https://github.com/geoalchemy/geoalchemy2/blob/0.20.0/geoalchemy2/types/__init__.py).
The local function compiler splits rendered SQL on commas and keeps at most one
method argument. Multiargument calls and expressions containing nested commas
can therefore be corrupted. Native compilers process expression clauses.

Upstream also implements geography, SRID validation, dimensional serialization,
spatial constraints/index management, and meaningful reflection. The local
reflection callback is effectively a stub and index creation is commented out.
See the native admin/type sources linked above. Upstream still labels MSSQL
[experimental, tested with SQL Server 2022 CU24](https://geoalchemy-2.readthedocs.io/en/0.20.0/index.html).

## Initial migration concerns (resolved by the plan above)

The initial comparison left default serialization undecided. The live investigation
below resolves the default in favor of direct plain-WKB output for existing 2D reads.
Native EWKB remains semantically distinct and retains explicit availability.
Additional function coverage and direct-connection behavior still need the targeted
validation described above.

## Initial offline verification

Downloaded the official 0.20.0 wheel and verified SHA256
`1489a1d106519542a79c97cd0b4c537d80462c353610ebc2429cf2c43daac717`
against uv.lock. Installed MSSQL admin/type modules are byte-identical to that wheel.
Ran `uv run --no-sync python` offline compilation/bind probes before and after loading
the patch directly, avoiding application startup and any credentials or live database.
Inspected runtime call sites, notebook function references and recorded request text.
At this initial stage no pytest suite, live SQL Server calls, cassette re-recording
or documentation build was run. Subsequent live results are recorded below. No
Python files were changed by the assessment, so Python lint/format checks do not apply.


## Live compatibility attempt (2026-10-15)

At the user's request, authenticated with the local scicreds credentials and attempted
read-only access to wsi01.dbo.annotations. SciServer authentication succeeded.
A bounded gquery of the first 100 annotations ordered by annoid, using the existing
patch, failed before any geometry conversion or native comparison. CasJobs returned
HTTP 500: Cannot open database "WSI01" requested by the login; login failed for the
backend user 'webuser'. CasJobs log message ID: 80173f97-e2fe-4af1-bc7b-32f8a2ef3265.

A fresh connection and minimal nonspatial retry also failed with the same backend
error: `SELECT TOP (1) annoid FROM dbo.annotations ORDER BY annoid`.
Retry log message ID: 7f7ac311-b7a6-445e-9659-92ec632626f3.
This establishes that the current blocker is not specific to GeoAlchemy geometry
serialization. It does not determine whether WSI01 is unavailable or backend
permissions/configuration need repair.

Live compatibility remains unverified. Once database access is restored, compare
patched and native gquery results for the same ordered annotation IDs, exact geometry
coordinates, area, geometry types, SRIDs and query durations. The temporary probe
captured pristine native SQL before application import, but the native execution
stage was never reached; no credentials, tokens or returned tissue data were saved. No runtime files,
database contents or cassettes were modified.

Lowercase-context follow-up: retried gquery with database="wsi01" and explicit
db="wsi01", selecting one annotation via STAsBinary(). Instrumented only the
outgoing URL path and verified `/CasJobs/RestApi/contexts/wsi01/query`.
The server still returned HTTP 500 naming "WSI01" and backend user webuser.
Uppercase WSI01 originates in the server response, not the submitted context.
Log message ID: e0c10dfe-099d-4951-877a-2063cdeb0472.

AstroDB/test-usage follow-up: inspected tests/conftest.py:90-153 and reproduced
its live authentication and construction pattern: Authentication.login with local
scicreds values, then AstroDB(database="wsi01", db_connection=CasJobsUrllib3Client()).
Authentication succeeded, but AstroDB initialization failed during its schema query
with the same HTTP 500 / WSI01 / backend webuser login error. AstroDB.gquery was
therefore not reached. Log message ID: b53df9f1-a0e4-41bd-a34a-0c124708136a.
The earlier probes used SciBase directly; this follow-up uses the public AstroDB
class exactly as the test fixture does. No runtime code or cassettes changed.

Direct-credential constructor follow-up: passed the username and password read
from scicreds directly to AstroDB(username=username, password=password,
database="wsi01"), omitting db_connection entirely as requested. Initialization
still failed with HTTP 500: cannot open WSI01; backend webuser login failed.
No gquery comparison was reached. Log message ID:
a586f2cb-823f-4933-a2bb-9a7c7c655cf2.


## Successful wsi02 live check (2026-10-15)

At the user's request, switched to lowercase wsi02 and passed username/password
from scicreds directly into AstroDB, with no db_connection argument. Initialization
succeeded. Queried the annotations ORM (dbo schema as documented), selecting annoid,
sampleid and full-resolution ganno, ordered by annoid and limited to 100 rows.
All reads used AstroDB.gquery with geometry_id="ganno". No database writes occurred.

The first patched query returned 100 rows in 3.482 seconds: 82 MultiPolygons and
18 Polygons, no null/empty output geometries, and decoded SRIDs all zero.
After restoring native GeoAlchemy2 admin/type selectors and reloading its MSSQL
function compilers in the temporary process, the same default geometry query
failed with HTTP 500: "Query exceeds queue time. Please revise your query or use
a longer queue." Log ID: 3932f09d-2dcd-4eae-aca1-8e20904a4552.

A fresh AstroDB connection then produced these bounded comparison results:

| Query | Rows | Elapsed seconds | Comparison with patched baseline |
|---|---:|---:|---|
| Existing patch, default geometry output | 100 | 3.536 | Baseline |
| Native compiler, explicit ST_AsBinary(ganno) | 100 | 2.518 | Same annoid/sampleid and exact coordinates at zero tolerance |
| Native compiler, default EWKB output | 1 | 1.115 | Same annoid/sampleid and exact coordinates at zero tolerance |

This confirms live gquery compatibility for these wsi02 annotations with native
plain-WKB output, and basic default-EWKB compatibility for one annotation. The
100-row default-EWKB timeout is a practical migration concern. These sequential
single-run timings are observations, not a controlled benchmark or proof that
serialization alone caused the timeout. No broader geometry-type, null, nonzero
SRID, Z/M, write-path or whole-table validation was performed. The local patch was
not removed from the repository; native serializers/selectors were restored only
inside the probe process, sufficient for these read-query comparisons.

Recommendation refined: retain the existing plain-WKB semantics explicitly where
appropriate for AstroPath reads, using native ST_AsBinary rather than globally
redefining ST_AsEWKB. Resolve the separately documented missing-function coverage
before deleting the patch wholesale. Wsi01 access remains unverified/unavailable
under the earlier attempts; wsi02 succeeds using the same credential file.


## EWKB timeout root-cause investigation (2026-10-15)

Finding: native GeoAlchemy2 0.20.0 MSSQL EWKB header generation is a demonstrated
performance problem for the tested full-resolution annotations. The expensive seam
is `_compile_mssql_ewkb_body` in `geoalchemy2/admin/dialects/mssql.py:1008` and its
nested type-word/endianness helpers. The compiler repeats binary serialization in
header extraction expressions rather than computing and reusing the binary header.
[Versioned upstream source](https://github.com/geoalchemy/geoalchemy2/blob/0.20.0/geoalchemy2/admin/dialects/mssql.py#L1008).

Read-only probes used AstroDB(username=..., password=..., database="wsi02"), with
credentials loaded internally from scicreds and no db_connection argument. Native
selectors and MSSQL function compilers were restored in the temporary process.
The first 100 annotations ordered by annoid were held constant across comparisons.
The diagnostic separated AstroDB.query time (server, transport and response parsing)
from the subsequent convert_to_geom time; together these are the gquery path.

| Representation | Rows | Query seconds | Geometry conversion seconds | Result |
|---|---:|---:|---:|---|
| Native explicit ST_AsBinary | 100 | 3.808 | 0.0156 | Passed |
| Raw native SQL Server AsBinaryZM | 100 | 2.327 | 0.0157 | Passed, same IDs and exact coordinates |
| Native default EWKB | 10 | 14.614 | 0.0033 | Passed, same IDs and exact coordinates |
| Native default EWKB repeat | 100 | 60.952 | Not reached | Same queue-timeout error |
| Fresh-connection ST_AsBinary control | 100 | 3.294 | 0.0174 | Passed |
| EWKB with diagnostic header substitution | 100 | 6.750 | Checked separately | Exact expected EWKB bytes and coordinates |
| Native default EWKB byte-comparison repeat | 10 | 16.029 | Checked separately | Exact match to expected EWKB bytes |

The 100 annotations contain 702,260 points. The largest has 67,796 points and
1,084,825 WKB bytes. Total WKB/AsBinaryZM output is 11,262,837 bytes. EWKB adds only
400 bytes across those rows (four bytes per SRID), ruling out a meaningful output
size increase as the explanation. Python geometry conversion is negligible here.
SQL Server AsBinaryZM alone is also fast; it returns WKB augmented with Z/M when
present, per [Microsoft documentation](https://learn.microsoft.com/en-us/sql/t-sql/spatial-geometry/asbinaryzm-geometry-datatype?view=sql-server-ver17).

### Controlled intervention

Native default SQL contains 56 textual AsBinaryZM() references. Its little-endian
geometry type is recovered with four SUBSTRING calls on the full serialization;
the type expression is then repeated while calculating EWKB flags and converting
the output header back to little endian. The big-endian branch also repeats it.
The branch count is not a measured count of CLR invocations: no execution plan or
server CPU profile was available.

The probe first inspected all 100 ISO-WKB type words and SRIDs: only 2D Polygon
(type 3), 2D MultiPolygon (type 6), and SRID 0 were present. It then changed only
the binary-to-integer type extraction expressions to this cheaper metadata lookup:

```sql
CASE annotations.ganno.STGeometryType()
    WHEN 'Polygon' THEN 3
    WHEN 'MultiPolygon' THEN 6
END
```

All remaining EWKB assembly stayed as generated by GeoAlchemy2. This reduced the
serialization references from 56 to 5. The same 100-row query completed in 6.750
seconds. Every result byte matched an independently constructed EWKB reference
from the original ISO-WKB header, payload and returned SRID; IDs and coordinates
also matched. Native EWKB on the first 10 rows matched the same reference exactly.
This intervention strongly localizes the slowdown to repeated binary-header
extraction, rather than authentication, gquery conversion or larger EWKB results.
The repeat timeout log ID was 0f288526-d10d-4a3e-a1ed-e1730655e2d7.

### Consequences for migration

The diagnostic CASE expression is deliberately limited to the verified sample and
is not a production fix: it does not handle other geometry types, dimensions or
null cases. Do not ship it as a general EWKB replacement. An upstream correction
should compute/reuse serialized data and header information efficiently while
preserving the full supported EWKB semantics; verify the actual SQL execution plan
because a textual CTE/CROSS APPLY alone need not ensure evaluation only once.

For AstroPath, a narrow local Geometry subtype using native ST_AsBinary for ordinary
column output is a plausible way to preserve existing plain-WKB read semantics
without the broad compiler/dialect monkeypatch. This is a design proposal, not an
implemented change. Full SRID/Z/M preservation requires a separate explicit contract;
plain WKB is not an equivalent replacement for every use of EWKB. Extra spatial
function mappings documented above still need a migration decision.

Validation scope: bounded live reads and byte/coordinate comparisons only; no server
writes, production code edits, cassette edits, pytest suite or documentation build.
Timings are sequential measurements on a shared service, not a controlled capacity
benchmark. Temporary probe scripts and metadata-only result files were removed after
recording these findings. No credentials or tissue geometry payloads were saved.
