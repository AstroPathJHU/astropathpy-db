# SciServer Database Client Refactor Plan

> **For agentic workers:** Use `superpowers:executing-plans` for implementation.
> This document plans future work; saving it does not authorize implementation.

**Goal:** Improve the reliability and maintainability of synchronous SciServer queries
while preserving existing query construction, return formats, and AstroDB integration.

**Architecture:** Evolve `CasJobsUrllib3Client` and `SciBase` in place. Keep transport,
authentication, execution policy, SQL compilation, and validation logically separate
without requiring a new public `SciServerClient` facade or five new classes.

**Tech stack:** urllib3, Pydantic v2, SQLAlchemy MSSQL dialect, orjson, pandas,
SciScript-Python, and the existing thread-based query execution.

**Source:** User-supplied “Agent Instructions: Refactor SciServer Database Client,”
revised against the repository on 2026-10-15. This document carries its requirements
and the subsequent decision to land credential-file work separately first.

## Prerequisite and scope

Authentication Stage 1, the credential layer in `db_io/credentials.py` and
`SciBase.sci_login()`, must land before implementation of this plan. Stage 1 owns
credential discovery and file formats, keyring operations, initial login, token
registration/export, Compute handling, and process-wide identity. Consume its
`CredentialManager`, private `Credentials` dataclass, and `SciBase.sci_login()`
contract. Preserve its constructor arguments and authentication bypass when an
existing `db_connection` is supplied. Record the landed commit and verify these
interfaces during Task 1.

This plan adds request-local authentication headers and coordinated recovery after
a 401. Stage 1 supplies no refresh provider and retains no passwords on `SciBase`.
Bare `sci_login()` can reuse the rejected environment or process token; it is not a
refresh operation. Task 1 must settle a recovery interface before implementation.
Credential-file changes and initial authentication behavior remain owned by Stage 1.

Applicable family contracts: `sidus-project-context`, `sidus-dataflow-management`,
`sidus-exceptions`, `sidus-pytest-conventions`, and `sidus-documentation`. Load their
conditional references when implementing tests or docstrings. Database-specific
behavior remains in `astropathdb`; preserve lazy downstream SpatialData/image flows.

## Current implementation and compatibility constraints

- `src/astropathdb/db_io/dbconnect.py` owns `CasJobsTask`,
  `CasJobsUrllib3Client`, `SciBase`, and the separate `DirectDBConnection`.
- The client currently has a class-level pool, 30 connections, and urllib3 retries
  for POST/503. Requests use `preload_content=False`; switching to `True` is an
  intentional change, not preservation of existing behavior.
- `SciBase` accepts an existing client through `db_connection`; database and sample
  objects reuse it. Preserve this sharing and apply limits across all its callers.
- Headers are currently mutable shared state. Build headers per attempt so token
  and Accept values cannot leak between simultaneous requests.
- Single-query and sequence paths differ: sequences return in completion order and
  retain only the first result set of each query. Preserve these contracts, all
  supported output formats, and existing empty-result behavior unless separately
  approved. Characterize ambiguous empty/malformed cases before changing behavior.
- `SciBase.query` already supports `long=True` and `_force_sciscript=True`.
  Preserve those paths without expanding their implementation. The synchronous
  transport is the target; add no async-job API, FastAPI server, or Dask requirement.
- MSSQL literal compilation already exists in `SciBase.__sql_compile`.
  `DirectDBConnection` legitimately uses an Engine; leave that path intact.
- Raw SQL is not structurally restricted to reads. A POST or a leading SELECT is
  insufficient proof that a batch is safe to replay. Resolve retry eligibility in
  Task 1 before enabling new replay behavior for arbitrary SQL.

## Design and execution policy

Retain urllib3 and preload query response bodies. One execution layer owns retries;
disable overlapping urllib3 automatic retries when that layer controls attempts.
Release each response/connection and semaphore permit before backoff or token
recovery. Parsing failures must also leave resources reusable.

Configuration uses Pydantic v2 at the client boundary. Proposed defaults for review
are three active HTTP query attempts per shared client, three transient retries
after the initial attempt, a 10-second connect timeout, a 600-second read timeout,
and a 30-second pool-acquisition timeout. Check the read timeout against the
supported synchronous service limit in Task 1 before finalizing it. Validate finite,
positive timeouts and concurrency, and nonnegative retry/backoff values.

For replay-eligible reads, retry 429, 502, 503, and 504 plus explicitly classified
transient connection/read failures. Use exponential backoff with bounded jitter;
proposed base is 0.5 seconds, cap 30 seconds, jitter up to 0.5 seconds within that cap.
Honor valid Retry-After seconds and HTTP dates. Define a total retry-wait budget
(proposed 120 seconds); if the server delay exceeds the remaining budget, stop with
an actionable error rather than retrying earlier than requested. Invalid or expired
Retry-After falls back to local backoff. These bounds describe retry waiting, not a
hard wall-clock query deadline or cancellation of server-side execution.

Handle 401 independently: at most one recovery and one authentication replay per
logical query, without resetting its transient retry budget. Protect recovery with
coordination shared across clients using Stage 1's process-wide SciScript identity.
Recheck the rejected token's generation and identity after acquiring the lock, so
concurrent failures reuse a completed recovery without switching accounts.
Recovery must explicitly select an authorized source for the same identity and
exclude the rejected token; do not rerun automatic discovery or assume a changed
token belongs to the same account. Keep Stage 1's no-retained-password contract,
Compute identity rules, and opt-in keyring/environment persistence. Recovery must
not prompt or introduce persistence side effects. When renewal or identity continuity
cannot be established, fail with an actionable authentication error. Token-only and
Compute sessions need explicit coverage of unavailable or externally renewed tokens.
Keep the HTTP pool alive through recovery. Never retry 400/403,
malformed successful responses, permanent TLS/configuration failures, or validation
errors as transient failures.

The semaphore limits active attempts across single and sequence queries. Existing
`nthreads` continues to control sequence workers; it cannot bypass the transport
limit. Separate clients' limits are independent unless they deliberately share the
same transport. Document pool ownership and idempotent close behavior; borrowers
must not close another caller's shared pool. A shared 503 cooldown is deferred
unless measurements show bounded retries plus jitter are insufficient.

Use Pydantic for configuration, request fields, and response envelope/column
metadata. Preserve wire field names and validate once at ingress. Keep row data
opaque to Pydantic: avoid coercion, per-cell validation, or model serialization that
copies the entire result. Preserve orjson decoding and direct pandas conversion.
Reuse Stage 1's private `Credentials` dataclass and sanitized authentication
exceptions; do not add a competing Pydantic credential model. Transport configuration
may describe recovery policy without containing secrets. Do not expose secrets in
repr, validation errors, or logs. Preserve Stage 1's suppressed raw SciScript login
exception chains; transport cause chaining must not undo that protection.

## Tasks

### 1. Establish the compatibility contract

**Files:** Inspect `db_io/dbconnect.py`, `db_io/build_astrodb.py`,
`db_io/load_sample.py`, `db_io/credentials.py`, `shared/_constants`,
`tests/conftest.py`, Stage 1's scoped fixtures and authentication tests,
`tests/db_io/test_sql.py`, and the landed Stage 1 prerequisite.

- [ ] Record the Stage 1 commit and initial authentication interfaces. Reuse its
  source-resolution tests, exception types, and constructor forwarding/bypass tests.
- [ ] Agree and record the recovery interface: how same-account renewable sources
  are supplied without retaining passwords, how identity/generation is tracked,
  and how token-only/Compute recovery fails or accepts an external renewal. Stage 1
  provides no such interface. Do not implement recovery until this handoff is settled.
- [ ] Compare the installed and official SciScript-Python CasJobs and Authentication
  implementations. Record source revision and verify endpoint, task name, headers,
  JSON shape, encoding, token behavior, and synchronous timeout. In particular,
  reconcile the current gzip header with the actual request bytes.
- [ ] Confirm the proposed configuration defaults, configuration entry point, pool
  lifetime, and read-only replay contract with the user before implementation.
  Preserve raw SQL acceptance; do not introduce a heuristic SQL safety parser.
  Explicit replay opt-in is the proposed fallback where read-only status cannot be
  established. A read timeout can leave a query running on the server.
- [ ] Confirm test seams as required by `sidus-pytest-conventions`: client execution
  methods for transport/results, token-provider operations for recovery, and
  `SciBase.query`/`print_sql` for compilation and routing. Record the agreement here.

**Done:** The Stage 1 dependency, recovery interface, retry eligibility, configuration
interface, and test seams are settled. Stop and re-plan if these require changing
Stage 1's authentication contract.

### 2. Add configuration, wire validation, and transport ownership

**Files:** Modify `src/astropathdb/db_io/dbconnect.py`, `pyproject.toml`, `uv.lock`,
and Stage 1's existing `tests/db_io/test_dbconnect.py`; create
`src/astropathdb/db_io/_casjobs_models.py`. Adjust `tests/conftest.py` and existing
scoped fixtures only for transport setup.

- [ ] Add focused failing tests for equivalent request fields, supported result
  formats, multi-result and empty-result behavior, invalid configuration, malformed
  envelopes, independent per-request headers, and reuse after parsing failure.
- [ ] Add Pydantic v2 as an explicit runtime dependency and private models with the
  contracts above. Preserve row values, column order, and output types.
- [ ] Give each owned transport a reusable pool, validated timeouts, and explicit
  cleanup. Preserve existing client sharing through `db_connection`.
- [ ] Extend Stage 1's opt-in `casjobs_session` fixture arrangement: database callers
  request replay through `casjobs_client` or explicitly, while isolated unit tests
  remain independent. Adapt its pool patch to the actual transport ownership and
  preserve recording serialization. Use isolated HTTP doubles to prove concurrency,
  not the serialized cassette fixture. Preserve credential-free replay protections.
- [ ] Run the new targeted tests red then green and lint the changed Python files.

**Done:** The validated request/response path preserves characterized results and
reuses resources correctly, including after errors.

### 3. Implement bounded retries, concurrency, and authentication recovery

**Files:** Modify `db_io/dbconnect.py`,
`logging/exceptions/_connection.py`, `logging/exceptions/__init__.py`, and
`tests/db_io/test_dbconnect.py` under the existing source/test roots.

- [ ] Add deterministic tests at the agreed seams for transient statuses, permanent
  failures, Retry-After forms and budget exhaustion, bounded attempts, recovery
  failure, a second 401, and concurrent stale-token responses triggering one refresh.
- [ ] Extend Stage 1's header/401 tests to cover the new recovery behavior, rejected
  token exclusion, identity changes, token-only/Compute sessions, and absence of
  prompting or persistence. Preserve the terminal local
  `CasJobsConnectionRefusedError` and Compute `CasJobsConnectionError` contracts;
  immediate failure becomes bounded recovery followed by failure when appropriate.
- [ ] Implement the single retry owner and semaphore policy above. Use request-local
  headers and the recovery interface agreed in Task 1 on top of Stage 1's initial
  authentication. Keep source resolution and login orchestration in their owners.
- [ ] Test mixed single/sequence calls never exceed the configured active-attempt
  limit and that a sleeping retry frees its slot. Use controlled events/barriers and
  external HTTP/time doubles; avoid timing-sensitive sleeps and private-method tests.
- [ ] Preserve exception categories where practical, chaining transport causes and
  retaining safe status/attempt context. Expose per-query causes for batch failures
  without adding SQL or secrets to messages. Add any custom exceptions through the
  family exception package and both its imports and `__all__`. Reuse Stage 1's
  authentication exceptions; chain only causes safe to expose.
- [ ] Run the narrow tests red then green. Assert custom exception type/message;
  do not pin error logging implementation details.

**Done:** All attempts, refreshes, and waits are bounded; shared-client concurrency
and recovery are exercised independently of VCR serialization.

### 4. Preserve compilation and caller behavior; document and validate

**Files:** Modify `db_io/dbconnect.py`, `tests/db_io/test_dbconnect.py`, and relevant
existing tests only for their own behavior. Update caller docstrings and
`docs/intro/logging_into_sciserver_locally.rst` and
`docs/intro/getting_started_with_sciserver_compute.rst` for runtime recovery.
Extend Stage 1's documentation without restating its source-selection contract.

- [ ] Test raw strings, SQLAlchemy constructs, mixed sequences, last-query reuse,
  completion ordering, and the existing SciScript/long-job routing without live jobs.
- [ ] Keep MSSQL compilation local to its existing owner. Test quoted strings,
  Unicode, NULL, numeric/date values, expanding IN binds, and missing/unsupported
  binds through the agreed compilation seam. Fail before HTTP when values cannot
  be compiled; use SQLAlchemy literal processing rather than manual substitution.
  Re-plan if current ambiguous bind behavior requires a public semantic change.
- [ ] Replace default SQL-content logging with safe structured fields for status,
  elapsed time, attempt count, and failure category. Exclude tokens, passwords,
  bodies, and echoed SQL from normal logs and exception formatting.
- [ ] Update Google-style docstrings, type hints, relevant exports, and concise
  examples to match configuration, ownership, replay eligibility, and recovery.
- [ ] Replace Stage 1's explicit-reauthentication-only guidance with the implemented
  recovery conditions and terminal failure instructions. Preserve its initial-login,
  keyring, token-export, and Compute rules; describe the shared process identity.
- [ ] Run targeted offline client tests and existing cassette-backed caller tests.
  Preserve current query bytes where possible. New cassette interactions require
  recording with credentials; report that as not done if credentials are unavailable.
- [ ] Measure successful throughput, failures, and peak active attempts at limits
  1, 3, and 6 using a controlled HTTP fixture. Label results as synthetic; live
  service benchmarking is optional and requires a separately agreed workload.

**Done:** Compatibility and diagnostic behavior are verified, and measured claims
are distinguished from service-level assumptions.

## Review focus and completion gate

Review token-only/Compute sessions and cross-client global authentication (Task 3),
large responses without row copies (Task 2), batch ordering and empty result sets
(Tasks 2/4), read failures after server execution (Tasks 1/3), and recording fixtures
that can hide concurrency defects (Tasks 2/3).

Use absolute paths and `uv run` for Python tooling. Start with the exact new test
node, then its module and affected existing caller nodes; do not run the full suite
to orient. For example, from this repository's configured working directory:

```bash
uv run pytest /Users/bgreen42/code/repos/astropathpy-db/tests/db_io/test_dbconnect.py
uv run pytest /Users/bgreen42/code/repos/astropathpy-db/tests/db_io/test_sql.py
```

Run `uv run ruff check <changed-python-paths>` and
`uv run ruff format --check <changed-python-paths>` with absolute file paths.
Warnings remain errors; justified filters belong in `pyproject.toml`. Build Sphinx
only when requested. Report targeted results, skipped live checks, limitations,
and a reviewable diff. Invoke `self-improvement-reflection` at completion. Do not
commit automatically or include credential-file changes in this plan's deliverable.
