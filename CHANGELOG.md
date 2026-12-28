# Changelog

All notable changes to mgi-link are documented here.

## [Unreleased]

## [0.10.4] - 2026-12-28

### Changed

- Re-pin the immutable MGI data release to `data-mgi-2f78d9cbfeaca520` (MGI reports of 2026-12-21; 656,911 markers, 142,315 alleles, 286,470 genotype-phenotype rows, 15,430 MP terms, 21,928 orthologs, 4,472 disease models).
- Align `docker/docker-compose.npm.yml` with Deploy Contract Standard v1 (`name: mgi-link`, `GF_IMAGE` fallback, explicit data volume name, and fleet internal subnet `10.251.7.0/28`).
- Adopt `genefoundry-core` 0.2.1, pinned by commit, and refresh all locked dependencies.
- Bump `github/codeql-action` to v4.39.6; bound the container-security job at 30 minutes.

### Fixed

- A human gene with several mouse orthologs (AGTR1, AMY1A) returns `ambiguous_query` with the
  candidates, as documented, instead of silently picking one.
- A refresh whose build failed after the download is retried on the next run. Upstream's 304
  answers previously left the old index in place until the reports changed again.
- `/health` hashes the index, and allele, phenotype, ortholog, ontology and diagnostics tools
  query it, off the event loop.
- The stdio transport now stops on SIGTERM and Ctrl-C; a handler meant for the HTTP server
  swallowed both.

## [0.10.3] - 2026-12-03

### Changed

- Adopt `genefoundry-core` v0.2.0 (`ReadOnlySqlitePool` with 64 MiB `mmap_size`, build-time `finalize_readonly_db()` running `ANALYZE` + `PRAGMA optimize`, and `DataVersionHeaderMiddleware` emitting `X-GF-Data-Version`).

## [0.10.2] - 2026-12-03

### Changed

- Pin immutable MGI data release to `data-mgi-6643a6289b499acf` (MGI reports of 2026-11-30; 656,906 markers, 142,187 alleles, 286,279 genotype-phenotype rows, 15,430 MP terms, 21,928 orthologs, 4,463 disease models).
- Add `mgi_link/data/pool.py` to `container-release.json` `data.image_allowlist` for the new bounded SQLite read pool.

### Fixed

- Bounded SQLite connection pool (`mgi_link/data/pool.py`), `asyncio.to_thread` offload and throttle lock for MouseMine requests, unused `orjson` dependency removal, and CI/Docker hardening.

## [0.10.1] - 2026-11-26

### Fixed

- `_meta.next_commands` no longer carries the caller's unvalidated input (GTS-CORE-TXT-04): the `search_markers` no-hit step forwards the query to `resolve_marker` only when it is a valid MGI/MP/HGNC identifier or gene symbol (otherwise `get_server_capabilities`); the `search_markers` and `search_phenotype_terms` widen steps repeat the query only when it has at most 200 characters and no control or format characters (new `echo_safe` helper); the `resolve_marker` no-id step follows the same identifier rule.

## [0.10.0] - 2026-11-26

- Gene identifier forms: every `query` parameter resolves a prefixed NCBI Gene id
  (`NCBIGene:3845`), the mouse gene itself or the mouse ortholog of a human gene. A human
  Ensembl gene id (`ENSG...`), which the MGI reports do not carry, is rejected with
  `invalid_input` (`field`, `allowed_values`, and `hgnc_resolve_symbol` as the converter in
  `_meta.next_commands`) instead of `not_found`.
- List tools report `_meta.pagination` (`total_count`, `has_more`, `next_cursor`). These tools
  page by `limit` only, so `next_cursor` is always `null`; the top-level `total`, `returned`,
  `limit` and `truncated` are unchanged.

## [0.9.0] - 2026-11-26

Adopts the Response-Envelope Standard v1.2 (#130).

- BREAKING: every successful result is the standard frame `{success, result | results,
  _meta}`. A tool that returned its fields at the top level (`resolve_marker`, `get_marker`,
  `get_mp_term`, `get_server_capabilities`, `get_diagnostics`, ...) returns them unchanged
  under `result`: read `result.mgi_id` instead of `mgi_id`. Tools that return `results` and
  error envelopes keep their shape.
- Provenance on every successful result: `_meta.source` (`mgi`), `_meta.data_version` (the
  MGI release the local index was built from) and `_meta.retrieved_at` (RFC 3339 UTC build
  time of that index, when its reports were fetched). An answer from the live MouseMine
  fallback reports `mousemine`, `live` and the time of the call.
- `_meta.elapsed_ms` on every result, success and error.
- Tests run every data tool against the fixture index and validate each result against the
  envelope JSON Schema (berntpopp/genefoundry-envelope v1.2.0, vendored with its sha256).

## [0.8.3] - 2026-11-19

- search_markers honours response_mode: compact returns the advertised summary keys
  {mgi_id, symbol, name, marker_type, score, match}; standard/full add feature_type and
  chromosome (Behaviour Conformance v1 compact-vs-full probe).

## [0.8.2] - 2026-11-19

- Shorten the pinned get_marker_phenotypes description (1,091 → 450 chars).

## [0.8.1] - 2026-11-19

- Tool descriptions lead with what each tool returns (D1, Tool-Schema Documentation v1.1).

## [0.8.0] - 2026-11-18

### Changed

- Upgrade FastMCP 3.4 → 4.2.2 and MCP SDK 1.x → 2.x; supports the 2026-07-28 sessionless
  protocol era alongside the legacy handshake.
- Not-found reflection guard Layer 3 (protocol backstop) ported to the SDK 2 request-handler
  API (`get_request_handler`/`add_request_handler`); resource/prompt dispatch failures still
  return fixed, input-free messages, now as `MCPError` with code -32602.
- Tool annotations use the SDK 2 snake_case fields; `httpx2`/`httpcore2` loggers are pinned
  to WARNING like their httpx counterparts.
- Security: SDK 2 echoes an unknown JSON-RPC method name in the METHOD_NOT_FOUND error `data`;
  a low-level middleware now strips it (fixed `Method not found`, -32601, no `data`) in both
  eras, and the log-scrub filter covers the SDK 2 `mcp.server.runner` dropped-frame records.
- New tests drive `server/discover` → `tools/list` → `tools/call` over the modern era and
  assert an unknown JSON-RPC method is never echoed (legacy and modern).

## [0.7.3] - 2026-11-13

### Changed

- Release built with genefoundry-router v0.10.17 reusable workflows (recovery/attestation fixes).
- CI: re-pin the reusable container CI/release workflows to genefoundry-router v0.10.17 (`2cd86e3`), picking up the release recovery-path platform fix (v0.10.14), `validate-config` applying the evidence assembler's data predicate (v0.10.16), and recovery attestation verification, the GHCR tag race and partial-rerun evidence lookup fixes (v0.10.17).

## [0.7.2] - 2026-11-13

### Fixed

- **Agent-facing data-source text no longer says "refreshed by cron".** Since 0.7.0 the container serves a pinned, owner-reviewed `data-mgi-*` release (reported in `/health` and `get_diagnostics`); the capabilities `data_source`, the server instructions and the reference notes now say so. Cron remains documented only for source checkouts. Guarded by `tests/unit/test_data_source_wording.py`.

## [0.7.1] - 2026-11-13

### Fixed

- **Licence text matches the verified MGI terms.** The served `license` (capabilities and
  reference notes), README and `docs/data.md` said MGI data were "freely available for
  research use"; they now state CC BY 4.0 (as `release/data-authorization.json` records),
  quote MGI's attribution template, and note that MGI website images are excluded. A new
  contract test pins every surface to the authorization record.
- Regression test that the cached runtime-v1 `/health` identity re-hashes only when the
  served file's stat changes.

## [0.7.0] - 2026-11-13

### Changed

- **Data mode `upstream-live` -> `external-reference`** (genefoundry-router#63 option A). The
  container no longer downloads the MGI reports at boot. A one-shot `mgi-data-init` service
  runs the new `mgi-link-data materialize-data`: it restores the pinned data release
  `data-mgi-5f11fe44b4ba9e20` (MGI reports of 2026-11-09, 656,899 markers) from this
  repository's GitHub releases, verifies the `mgi.sqlite.gz` and expanded SQLite SHA-256 and the
  schema, and atomically selects `/data/current`. The server mounts the volume read-only
  (`MGI_LINK_DATA__DB_FILENAME=current/mgi.sqlite`).
- `/health` adds `release_identity.data_identity` (`expected` from the pin, `actual` re-proved
  from the served bytes, re-hashed only when the file changes); `container-release.json` adopts
  `data_identity_contract: runtime-v1` with the `immutable-bundle` smoke profile.
- Data releases are no longer marked as the repository's "Latest" release.
- The SQLite snapshot uses a rollback journal instead of WAL so it can be served from a
  read-only mount.

### Removed

- `docker/entrypoint.sh` (boot-time `mgi-link-data refresh`) and the `refresh` compose service.
  `mgi-link-data build` / `refresh` remain for a source checkout.

### Added

- Data-release pipeline (genefoundry-router#63 option A): `mgi-link-data build --reproducible`
  pins `build_utc` to the newest report `Last-Modified` and omits the build duration, so the
  same reports always build to the same SQLite bytes; `mgi-link-data package` writes the
  content-addressed `data-mgi-<sha16>` assets (gzip bundle, manifest, owner authorization,
  `SHA256SUMS`). `.github/workflows/data-release.yml` downloads each report once per weekly run
  and publishes through the owner-reviewed `data-release` environment.
- `release/data-authorization.json`: the repository owner's 2026-11-13 redistribution decision
  for the CC BY 4.0 MGI reports, with the MGI licence quote and the required attribution.

### Fixed

- `mp_closure` rows were written in per-process string-hash order, so two builds of the same
  reports differed; they are now sorted.

## [0.6.14] - 2026-11-13

### Changed

- CI: re-pin the reusable container CI/release workflows to genefoundry-router v0.10.14 (`bda1aca`), which fixes the release re-run/recovery path (genefoundry-router #277).

## [0.6.13] - 2026-11-11

### Security

- fastmcp/fastmcp-slim 3.4.11 and opentelemetry-api 1.45.2 (medium advisories fixed in 3.4.10 / 1.45.1);
  full lock refresh; floor `fastmcp>=3.4.10,<4.0.0`.

### Changed

- GitHub Actions pins: setup-python v7.1.0, setup-uv v10.3.3, codeql-action v4.39.1.

## [0.6.12] - 2026-10-28

### Fixed

- Re-release of 0.6.11: pin the router reusable workflows to genefoundry-router v0.10.10, whose
  refreshed control ledger lets the container release pass "Enforce fleet release controls" (0.6.11 was
  tagged but never published).

## [0.6.11] - 2026-10-28

### Security

- Authlib 1.9.1 (CVE-2026-96760 critical, CVE-2026-114615/114616 high) and dnspython 2.9.0
  (CVE-2026-114605 high); both transitive, lock-only bump.

## [0.6.10] - 2026-10-20

### Security

- certifi 2026.10.19: drops emSign root CAs whose intermediate CA keys were compromised (critical).

### Changed

- Unify on Python 3.14 (`requires-python`, ruff/mypy targets, CI single-version matrix, router reusable workflows pinned to genefoundry-router v0.10.5); cancel superseded PR runs; Dependabot no longer proposes Python minor jumps.

## [0.6.9] - 2026-10-20

### Security

- Upgrade `mcp` to 1.30.0 (fixes GHSA for unbounded session accumulation in the StreamableHTTP transport) and raise the `mcp[cli]` floor to `>=1.30.0`.

### Changed

- Update locked Python dependencies (fastapi, pydantic, pydantic-core, pydantic-settings, orjson, typer, typing-inspection, librt, ast-serialize, mypy, ruff) and GitHub Actions (setup-uv v10.3.0, upload-artifact v7.0.2, codeql-action v4.38.3); pin reusable container workflows to genefoundry-router v0.10.4.

## [0.6.8] - 2026-10-03

- Update FastAPI and pytest-mock to the current dependency releases.

## [0.6.7] - 2026-10-03

### Security

- Refresh targeted dependency security updates, including PyJWT, and pin reusable container workflows to the verified router v0.9.3 source.

### Changed

- Refresh the digest-pinned Python 3.14 slim base image and update pinned GitHub Actions.

## [0.6.6] - 2026-09-18

- Consolidated Dependabot updates for python dependencies (pydantic, typer, ruff, mypy).
- Configured Dependabot groups for uv and github-actions ecosystems.
- Updated reusable workflows to genefoundry-router v0.9.1.
- Updated action pins for setup-uv (v10.1.0) and codeql-action (v4.38.0).

## [0.6.5] - 2026-09-02

- Deploy: declare the image's numeric uid:gid in docker/docker-compose.npm.yml so the fleet
  controller can deploy the service; a guard test keeps `user` out of the release Compose files.

## [0.6.4] - 2026-08-31

- Updated fleet dependencies and immutable CI action pins, including the trusted
  router container workflows.

## [0.6.3] - 2026-08-10

Maintenance release for the consolidated Dependabot refresh. No application
behaviour changed.

### Changed

- Refreshed the locked Python dependency set, including the coordinated
  `cryptography` 50.0.0 update, and raised exercised dependency floors for
  uvicorn, Typer, FastMCP, and Ruff to match the resolved environment.
- Updated both Python 3.14 container stages to the refreshed digest-pinned
  `python:3.14-slim` base.
- Re-pinned the reusable container CI and release workflows to the released
  GeneFoundry router v0.7.6 standard at
  `84c6ac1fc0eb26f7dfa093cc6394eee3c44d4222`.

## [0.6.2] - 2026-07-30

### Changed

- **CI runs a Python matrix (`3.12`, `3.14`) instead of a single 3.12 job.** This
  repo was the starkest case of the shipped-vs-tested interpreter gap in the fleet:
  `docker/Dockerfile` ships `python:3.14-slim` in both build stages and
  `container-release.json`'s `data.image_allowlist` already names
  `opt/venv/lib/python3.14/site-packages/...` paths, while every quality gate ran on
  3.12. The image was exercised on 3.14 by `container-ci`/`conformance`, but a
  3.14-only stdlib or typing regression inside `mgi_link/` would have reached
  production without a single test having run on that interpreter. This is a matrix,
  not a swap: 3.12 stays because it is the declared `requires-python` floor, and
  dropping it would make that floor a false claim. The coverage gate still runs once,
  on 3.14.
- Added the `Programming Language :: Python :: 3.14` classifier, which the matrix now
  backs with evidence.

### Notes

- `requires-python` deliberately stays `>=3.12`, ruff's `target-version` stays `py312`
  and mypy's `python_version` stays `3.12`. All three track the supported *floor*, not
  the shipped interpreter: `>=3.12` is satisfied by the 3.14 container, and a `py314`
  ruff target would let the `UP` rules rewrite code into syntax the declared floor
  cannot run. Raising the floor would also contradict the `Python 3.12+` badge that
  README Standard v1 pins by exact string in the vendored `scripts/check_readme.py`.
- `docker/Dockerfile` and `container-release.json` are unchanged; both already named
  3.14. This release only closes the gap between what CI tests and what the image runs.

## [0.6.1] - 2026-07-30

### Added

- **Dependabot coverage — this repo had never had a `.github/dependabot.yml`.**
  Its "zero open Dependabot PRs" was the absence of a watcher, not health: the
  Python lock, the pinned GitHub Actions and the container base image had never
  been auto-bumped since the repo was created. Now watched on the fleet schedule
  (weekly Monday, Europe/Berlin, staggered) across all four ecosystems that exist
  here: `uv` at `/`, `github-actions` at `/`, and `docker` + `docker-compose` at
  `/docker`.

### Changed

- **Swept the drift the missing watcher hid.** First blanket `uv lock --upgrade`:
  30 packages moved, including fastapi 0.136.3 → 0.141.1, uvicorn 0.49.0 →
  0.52.0, mcp 1.28.1 → 1.29.0, fastmcp 3.4.4 → 3.4.5, typer 0.26.7 → 0.27.0,
  pytest 9.0.3 → 9.1.1, mypy 2.1.0 → 2.3.0, ruff 0.15.17 → 0.16.0. Dependency
  floors are unchanged — this repo states generous compatibility minimums with a
  next-major cap rather than mirroring the lock, and every cap still holds.
- **Container re-based on `python:3.14-slim`** (digest `cea0e60`), from
  `python:3.12-slim` (digest `423ed6a`) — two Python minors of unpatched runtime
  drift, and the last `-link` image still on 3.12. Verified by building the
  `production` target and smoke-importing the MCP facade in the image
  (python 3.14.6), not by inspection: the Dockerfile's hardening steps are
  Debian-release-sensitive. CI still tests on Python 3.12, which
  `requires-python = ">=3.12"` continues to cover. `container-release.json`'s
  `data.image_allowlist` moved with it — it names interpreter-versioned
  `site-packages` paths, so the release gate's OCI content inspection fails if
  the two disagree.
- **Pinned GitHub Actions bumped**: `actions/checkout` v7.0.0 (and a stray v6.0.3
  in the container-security workflow) → v7.0.1, `actions/setup-python` v6.3.0 →
  v7.0.0, `astral-sh/setup-uv` v8.2.0 → v9.0.0. Every SHA was resolved back to
  its tag before use, dereferencing annotated tags.
- **`ruff` config uses `select`, not `extend-select`.** ruff 0.16 grows the
  implicit default rule set from 59 to 413 rules, which `extend-select` would
  have silently absorbed. The rule list is byte-identical and already supersets
  ruff's historical default, so the enforced policy is unchanged.

### Fixed

- **A pinned-action version comment named a moving alias.** `github/codeql-action`
  was commented `# v4`; that SHA is an annotated tag object dereferencing to the
  same commit as tag v4.35.3, so the comment now names the artefact it actually
  pins. The SHA is unchanged.
- `docs/deployment.md` said the image was built on `python:3.12-slim`.
- `CITATION.cff` still declared `version: 0.5.7` against a 0.6.0 release.

### Notes

- CodeQL alert #1 (`py/clear-text-logging-sensitive-data`, HIGH, `envelope.py`)
  was triaged as a **false positive** and dismissed: the flagged "secret" is the
  return of `_validated_trusted_allowed_values()` — public MP-ontology system
  labels and marker/allele types that `get_server_capabilities` already
  advertises — classified as a secret purely because the identifier contains
  "trusted". The logged expression is `envelope["error_code"]`, a closed
  six-value enum assigned from `_classify()`, never the flagged value. No code
  change; silencing it by rewriting working sanitisation code would have been
  worse than the alert.

## [0.6.0] - 2026-07-15

### Changed

- Re-vendored the behaviour conformance gate from genefoundry-router `56db958`
  (`docs/conformance/behaviour.py` blob `c69801687`) so live MCP contract checks
  treat not-found example probes as inconclusive and keep empty auxiliary objects from hiding counted rows.

### Fixed

- **HNF1B reported ZERO renal phenotypes with `success:true` — a confidently-empty
  answer that is the OPPOSITE of the truth (issue #28, D1).** The phenotype tools are
  backed by `MGI_GenePheno`, which excludes conditional/Cre-driven and multi-genic
  genotypes — exactly the genotypes that carry Hnf1b's renal phenotypes (Wnt4-Cre
  conditional alleles). A `total:0, truncated:false, success:true` result was therefore
  indistinguishable from "this gene has no renal phenotype in mouse". EVERY path that
  reads the single-locus `genopheno` population now carries the scope —
  `get_marker_phenotypes`, `get_phenotype_overview`, and `find_markers_by_phenotype`
  each return `scope: "single_locus_genotypes_only"` + `excludes_conditional_genotypes:
  true` + a `scope_note`, and `get_marker`'s summary counts carry `phenotype_scope` — so
  no zero/partial count looks authoritative, and the `get_phenotype_overview` description
  no longer claims MGI-gene-page parity.
- **An invalid `mp_system` listed 2 of ~25 valid systems (issue #28, D2).** The error's
  `allowed_values` ran through the envelope's whitespace-free sanitiser, which dropped
  every multi-word system name — leaving only `mortality/aging` and `neoplasm`. The
  vocabulary is now surfaced in full via a trusted-label channel
  (`InvalidInputError(allowed_trusted=True)`); the error lists all 28 top-level systems,
  including the (valid) `renal/urinary system phenotype`. The emitted names are filtered
  through a curated server-controlled allowlist (`MP_TOP_SYSTEM_NAMES`), so a label from
  the downloaded MP OBO (external data) can never reach the caller.
- **`marker_type` / `allele_type` silently matched nothing on an unrecognised value.** A
  bogus filter value returned `success:true` with zero rows (the silent-empty-filter
  class). Both now reject an unrecognised value with `invalid_input`, naming the full
  vocabulary, and resolve a known value case-insensitively.
- **Error envelopes did not set MCP `isError`.** Both error paths — a tool body's
  `success:false` envelope and an argument-binding failure — now carry `isError: true`, so
  a client branching on it sees the failure (Response-Envelope Standard v1).

### Changed

- **`error_code` is closed to the six-value fleet enum** (`invalid_input`, `not_found`,
  `ambiguous_query`, `upstream_unavailable`, `rate_limited`, `internal`). The out-of-enum
  codes are mapped on: `data_unavailable` → `upstream_unavailable`, `internal_error` →
  `internal`, `response_limit_exceeded` → `invalid_input`. `get_server_capabilities` now
  advertises the closed set.
- **Tool surface trimmed 6,497 → ~4,200 tokens** by suppressing every tool's
  `outputSchema` (`output_schema=None`, 39% → 0% of surface — the structured envelope is
  unchanged) and emitting compact input schemas (`dereference_schemas=False`).
- **Schema documentation:** `marker_type` and `allele_type` are declared as schema
  `enum`s (derived from the constants, so no drift; the runtime stays a superset —
  case-insensitive marker types and allele aliases still resolve), so a schema-validating
  client rejects an unknown value before the call; required search parameters carry
  `examples`, so every tool is probeable (0 UNGATED). The discovery surface
  (`get_server_capabilities`, `mgi://reference`) advertises the six-code enum.

### Testing

- Vendored the fleet Behaviour Conformance v1 gate (`tests/conformance/behaviour.py` +
  `test_behaviour_v1.py`, byte-identical from the router) and wired it into
  `conformance.yml`. The gate is CONFORMANT (0 fail, 0 UNGATED) against a live server.

## [0.5.7] - 2026-07-14

### Changed

- **The NPM deployment pulls the released image instead of building from source.**
  `docker/docker-compose.npm.yml` carried `build:`, so a deploy rebuilt the image on the
  server even though CI had already published an attested, digest-addressable image to
  GHCR — the released image was never consumed. It now requires `MGI_LINK_IMAGE` pinned
  to a digest and fails closed when it is unset. Nothing else in the overlay changed:
  `container_name` (NPM routes to it), the Compose project name (it names the volumes),
  the healthcheck and its long first-boot `start_period`, networks and the `mgi-data`
  volume are all preserved, so the deployed topology and the SQLite index it carries are
  untouched.

## [0.5.6] - 2026-07-13

### Fixed

- Re-pin the reusable container CI and container release callers to the
  corrected GeneFoundry router release standard
  (`86b11f7ed062ed84dfddcbd309e34da88f3dae5b`), so the signed release evidence
  states the data contract this repository actually declares. The previous
  standard hardcoded a `data-independent` contract and `{"mode":"none"}` data
  requirements, which understated this `data-bound` / `upstream-live` service in
  its signed manifest and silently skipped the data-binding assertion that the
  captured data identity equals the declared artifact. Research use only.

## [0.5.5] - 2026-07-13

### Fixed

- Re-pin the reusable container CI and container release callers to the
  corrected GeneFoundry router release standard
  (`58d011d9c72efe90337244342fdec703f2b5b4b9`), which repairs seven latent
  defects in the previously pinned revision that prevented the container
  release workflow from completing. Research use only.

## [0.5.4] - 2026-07-13

### Security

- Adopt the GeneFoundry router container-release standard with SHA-pinned
  reusable CI/release callers, typed release configuration, digest-only
  production Compose, complete OCI labels, and code-only image content policy.

## [0.5.3] - 2026-07-12

### Security

- Replaced the mutable uv installer bootstrap in the Docker builder with a
  digest-pinned image copy, so production builds are reproducible from the
  reviewed container digest. Research use only.

## [0.5.2] - 2026-07-11

### Security

- Guard FastMCP-core not-found reflection: an unknown tool name, unknown/malformed
  resource URI, or unknown prompt name is no longer reflected — neither the
  caller-supplied text nor its control/zero-width/bidi/NUL code points — into any
  caller-visible field (structured_content and the TextContent mirror), the JSON-RPC
  error frame, or any log record at any level. Adds a layered guard
  (`mgi_link/mcp/notfound_guard.py`): a registry preflight returning a fixed,
  name-free `not_found` envelope (`is_error=True`, no `_meta.tool` echo); a
  URI-free `on_read_resource` boundary; a protocol-handler backstop covering the
  unknown-tool return path and the unknown-prompt echo; and a marker-based
  validation-log scrub filter attached to FastMCP's own non-propagating handlers.
  Research use only. (Response-Envelope Standard v1.1, error-message-sanitation
  fast-follow; non-breaking — error content only.)

## [0.5.1] - 2026-07-11

### Security

- Defense in depth: caller-visible error messages and structured fields are built
  from fixed/validated values (no upstream/exception prose), sanitized of
  control/zero-width/bidi/NUL code points; the local DB path, upstream error text,
  and decode failures are no longer echoed or logged raw. Research use only.

## [0.5.0] - 2026-07-11

### Changed (BREAKING)

- Response-Envelope Standard v1.1 untrusted-content fencing: `get_mp_term`'s
  `/definition` and `search_phenotype_terms`' `/results/*/definition` — both
  externally sourced Mammalian Phenotype (MP) ontology prose — are now emitted
  as the typed `untrusted_text` object (`kind`/`text`/`provenance`/
  `raw_sha256`) instead of a bare string, so MCP hosts can never confuse
  retrieved ontology prose with instructions. This is a breaking reshape (no
  legacy string field is kept alongside the typed object); callers reading
  `definition` as a string must update to read `definition.text`.
- Added `mgi_link/mcp/untrusted_content.py` (the fleet's shared fencing
  primitive: `fence_untrusted_text`, `UntrustedText`, plus a v1.1 limits guard,
  `enforce_untrusted_text_limits`, that raises `UntrustedTextLimitError` on a
  ceiling breach rather than silently truncating).

### Added

- New typed error code `response_limit_exceeded` (non-retryable,
  `recovery_action: reformulate_input`): a v1.1 untrusted-text limit breach now
  surfaces as its own explicit execution error in the MCP envelope instead of a
  generic `internal_error`, and is listed in `get_server_capabilities`.

### Security

- Defense in depth: upstream MP-ontology definitions are typed as data at the
  MCP serialization boundary, closing off prompt-injection vectors carried in
  externally sourced free text. Research use only; not clinical decision
  support.

## [0.4.0] - 2026-07-10

### Security

- Enforce exact configurable Host and Origin allowlists across every HTTP
  route, with safe loopback defaults, wildcard rejection, explicit production
  proxy hosts, and native FastMCP protection in depth. FastMCP is upgraded to
  3.4.4 while preserving structured argument-validation error envelopes.

### Changed (BREAKING)

- Host and Origin admission is now default-deny outside the configured
  loopback values. Non-loopback and reverse-proxy deployments must list their
  exact public names in `MGI_LINK_ALLOWED_HOSTS` and browser origins, when
  used, in `MGI_LINK_ALLOWED_ORIGINS`.

## [0.3.3] - 2026-07-10

### Security

- Harden MGI and MouseMine acquisition with redirect rejection, configurable
  size and time limits, same-directory atomic replacement, and preservation of
  the previous valid report on transfer failure.

## [0.3.2] - 2026-07-07

### Security

- Disabled CORS credentials on this unauthenticated backend (it holds no
  cookies/session) and added a startup guard that rejects the
  credentials-with-wildcard-origin footgun.
- Redacted URL secrets (userinfo, query, fragment) before the MouseMine
  `base_url` is echoed in the `get_diagnostics` payload or written to the
  live-fallback log.
- Removed the personal maintainer email from the default MouseMine
  `User-Agent`; a non-personal project URL is advertised unless an operator
  explicitly configures a contact mailbox
  (`MGI_LINK_MOUSEMINE__CONTACT_EMAIL`).
- Stopped logging the absolute database path on startup/refresh and on the
  corrupt-db warning (it could expose local usernames / directory layout);
  the database filename is logged instead.

### Changed

- Per-call research-use disclaimer (`unsafe_for_clinical_use`) now emitted in
  `_meta` on every tool response, all response_modes, success and error paths
  (fleet Response-Envelope Standard v1 disclaimer standardization). Previously
  this restriction was declared only once, in `get_server_capabilities`.

## [0.3.1] - 2026-06-30

### Security (Container & Deployment Hardening Standard v1)

- Pinned the `python:3.12-slim` base image by digest, added a root
  `.dockerignore` (keeps the local `docker/.env` and caches out of image layers),
  added a `container-security` CI workflow (Trivy + CycloneDX SBOM), and brought
  the base `docker-compose.yml` to parity with the npm overlay (`read_only`
  rootfs + tmpfs scratch, `cap_drop: ALL`, `no-new-privileges`, `init`,
  pids/mem/cpu limits; the `mgi-data` volume remains the only writable mount).

## [0.3.0] - 2026-06-13

Adopt the **GeneFoundry Tool-Naming Standard v1** so the server composes cleanly
behind `genefoundry-router` (tools surface as `mgi_<tool>` at the gateway).

### Changed (BREAKING)

- Renamed the discovery tool `get_mgi_diagnostics` → **`get_diagnostics`**. The
  embedded `mgi` source token was redundant under the gateway's `mgi_` namespace
  prefix (it produced `mgi_get_mgi_diagnostics`). The gateway-qualified name is
  now `mgi_get_diagnostics`. The payload, behaviour, and the service method are
  unchanged; update any direct callers of the tool name.

### Added

- Tool-name compliance test (`tests/unit/test_tool_names.py`): every registered
  tool must match `^[a-z0-9_]{1,50}$`, start with a canonical verb
  (`get|search|list|resolve|find|compare|compute`), and not self-prefix the
  `mgi` namespace token.
- README documents the canonical gateway **namespace token** `mgi`.

### Fixed

- Reconciled the package version (`pyproject.toml` was `0.1.0`, `__init__.py` was
  `0.2.0`) to a single `0.3.0`.

## [0.2.0] - 2026-06-13

### Added

- **Optional live MouseMine (InterMine) cold-start fallback.** When the local
  index is unavailable and `MGI_LINK_MOUSEMINE__ENABLE_LIVE_FALLBACK=true`,
  `resolve_marker` and `get_marker` serve from a live MouseMine query (genes
  only); responses carry `_meta.source="mousemine"` and `get_marker` sets
  `_meta.partial`. All other tools return `data_unavailable` while cold. Default
  off — behaviour is unchanged.
- Uniform truncation contract (`{total, returned, limit, truncated}`) on list
  tools, deduplicated support-ordered phenotype term view, exact-match search
  boosting, `_meta.elapsed_ms`, and build provenance in diagnostics.

## [0.1.0] - 2026-06-12

Initial release. An MCP server grounding mouse-genetics work in MGI (Mouse Genome
Informatics), reproducing the gene/marker page — Mutations, Alleles, Phenotypes —
from a local SQLite index built from the MGI bulk reports.

### Added

- **Offline SQLite index** built from the MGI bulk data reports (MRK_List2,
  MGI_PhenotypicAllele, MGI_GenePheno, VOC_MammalianPhenotype, MPheno_OBO,
  HOM_MouseHumanSequence, MGI_DO, MRK_ENSEMBL): atomic build, conditional-GET
  refresh, `fcntl` build lock, MP ontology closure + top-level system derivation.
- **13 MCP tools**: `resolve_marker`, `get_marker`, `search_markers`,
  `get_marker_alleles` (with generation-method category counts),
  `get_marker_phenotypes`, `get_phenotype_overview` (the 27-system grid),
  `get_marker_diseases`, `get_marker_ortholog`, `get_mp_term`,
  `search_phenotype_terms`, `find_markers_by_phenotype`, plus
  `get_server_capabilities` and `get_mgi_diagnostics`.
- Human-gene → mouse-ortholog resolution (`match_type=ortholog`).
- Structured output schemas, `response_mode` verbosity, `_meta.next_commands`
  chaining, the 7-code error taxonomy, argument aliases + did-you-mean, and the
  `mgi://` discovery resources.
- `mgi-link-data` CLI (`build` / `refresh` / `status`), Docker image, and
  cron/systemd deployment docs.
- Unit + integration test suites (validated against the live MGI release for Wt1,
  MGI:98968).

### Notes

- Phenotype annotations are single-gene genotypes (MGI_GenePheno). Multigenic
  genotypes, IMSR strain availability, gene expression (GXD), and recombinase
  activity are out of scope in v1.
- A live MouseMine (InterMine) enrichment client is reserved for v2.
