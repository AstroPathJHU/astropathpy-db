# astropathdb Project Context

`astropathdb` is a Python API for querying the AstroPath databases on SciServer: Microsoft
SQL Server databases of whole-slide multispectral imaging data at single-cell resolution.
It returns query results and lazily loaded images as `SpatialData` for analysis with
`sidus`, so users can start analyzing AstroPath data with little SQL knowledge.

## Database tests

- Tests replay recorded CasJobs traffic from `tests/cassettes/casjobs.yaml` and need no
  credentials. A `CannotOverwriteExistingCassetteException` means a query is new or
  changed: re-record with credentials as `tests/conftest.py` documents and commit the
  cassette. Without credentials, report the re-record as not done.
- Re-recording and `--disable-recording` query the live AstroPath SQL Server on SciServer.
  One pytest session shares one connection: a dropped connection or a server refusing
  requests fails every later database test in that run. Rerun the narrowest failing node
  before treating the failure as a code defect.
- Raw SQL is T-SQL. Before writing a query, read the target database's tables and columns
  in `docs/data_reference/database_schema/defs/yml/database_columns.yml`.
- That file is the snapshot the docs build renders the schema pages from. After adding a
  database to `APDBWSICONST.WSI_DATABASES`, refresh it with credentials as the
  `DocsSchema` docstring documents. Without credentials, report the refresh as not done.

## Credentials

- `scicreds/` holds local SciServer credentials and is git-ignored except
  `sciserver_creds_template.txt`. Keep real credentials in `scicreds/` or the
  environment only; tracked files, logs, and test code carry placeholders.

## Vendored code

- `src/astropathdb/shared/_geoalchemy2_patch/` is copied from `geoalchemy2` and adapted
  for the MSSQL dialect; Ruff and pylint skip it. Edit it only to fix MSSQL spatial
  behavior, and keep it close to upstream so it can be re-synced.
