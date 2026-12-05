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
  in `docs/database_schema/defs/yml/database_columns.yml`.
- That file is the snapshot the docs build renders the schema pages from. After adding a
  database to `APDBWSICONST.PUBLIC_DATABASES`, refresh it with credentials as the
  `BuildDocsSchema` docstring documents. Without credentials, report the refresh as not done.

## Credentials

- `scicreds/` holds local SciServer credentials and is git-ignored except
  `sciserver_creds_template.txt`. Keep real credentials in `scicreds/` or the
  environment only; tracked files, logs, and test code carry placeholders.

## Vendored code

- `src/astropathdb/shared/_geoalchemy2_patch/` is copied from `geoalchemy2` and adapted
  for the MSSQL dialect; Ruff and pylint skip it. Edit it only to fix MSSQL spatial
  behavior, and keep it close to upstream so it can be re-synced.

## Agent skills

### Issue tracker

Issues live as GitHub issues in the tracker repo `beng1290/astropathpy-db`, not in
this repo; every `gh issue` command names it with `-R`. See
`.agents/docs/issue-tracker.md`. When a spec or issue is named in a task, update the relevant spec or tickets before completing it.

### Triage labels

The five canonical roles with their default names: `needs-triage`, `needs-info`,
`ready-for-agent`, `ready-for-human`, `wontfix`. See `.agents/docs/triage-labels.md`.

### Domain docs

Single-context: `.agents/GLOSSARY.md` plus `.agents/docs/adr/`. See
`.agents/docs/domain.md`.

Issues and specs are only created upon request. Review the referenced docs and issues before editing or creating.