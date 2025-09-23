# V1 Integration & Stability Spec (P0–P14)

**Scope:** Bring the system from partially wired services to a resilient, observable, end‑to‑end demoable V1 with health checks, config discipline, storage backends, and no mocks in production paths.

**Guiding Principles:**
- No hardcoded URLs or secrets; environment‑driven config only.
- Fail fast on bad config (non‑dev) and return typed errors.
- Minimal, composable utilities (shared HTTP client, storage factory, metrics) reused across services.
- Small PRs (≤300 LOC) each, with “How to test” and passing smoke tests.

---

## P0 — Config Centralization & Service URLs (env‑driven)
**Goal:** Centralize all service URLs and feature flags; enforce a config gate.

**Files**
- `services/shared/config.py`
- `.env.example`
- `api_gateway/__init__.py` (startup log of effective config sans secrets)

**Do**
1. Add/verify env keys in `.env.example`:
   - `EVIDENCE_SERVICE_URL`, `STORYBOARD_SERVICE_URL`, `RENDER_SERVICE_URL`
   - `STORAGE_BACKEND` ∈ {`local`,`minio`,`s3`}
   - If `STORAGE_BACKEND=minio`: `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`
2. In `config.py`, load and validate required env; **raise** on missing when `APP_ENV != development`.
3. On API Gateway startup, log effective config (mask secrets).
4. Wire CORS and service URLs from env only (no literals).

**Do NOT**
- Hardcode URLs in code paths.
- Commit secrets.

**Acceptance**
- Non‑dev run without required env exits fast with clear error.
- Startup logs show effective config (sans secrets).
- `.env.example` documents all needed keys.

**Output:** concise diff + notes (no large code dumps).

> References: Starter Pack §3 “Environment & Config”, §8 “Config Gate”.

---

## P1 — Service Inventory Doc + Startup Order (Docs‑only)
**Goal:** Single source of truth for local dev topology & boot order.

**Files**
- `docs/ServiceInventory.md`

**Do**
1. Table columns: **Service | Port | Base URL | /health path | Dependencies (DB/Redis/Storage/Temporal) | Startup Order**.
2. Include `curl` examples to verify health locally.
3. Note external deps (Postgres, Redis, MinIO/S3, Temporal).

**Do NOT** change code.

**Acceptance**
- Page exists and is accurate for local dev.
- Referenced by `README.md` and PR template’s “How to test”.

**Output:** Markdown doc.

> References: §1 “Success Criteria,” §13 “Operational Runbook,” §15 README stub.

---

## P2 — Health Checks: Per‑Service Endpoints
**Goal:** Minimal `/health` with dependency probes and timeouts.

**Files**
- `services/*/routers/health.py`
- `api_gateway/routers/health.py`

**Do**
1. Implement `GET /health` → `200` with JSON: `{status:"ok", db:"ok|fail", redis:"ok|fail", storage:"ok|fail", upstreams:{...}}`.
2. Short timeouts; fail fast; do not block.
3. Add to router and OpenAPI.

**Do NOT** add heavy logic or swallow exceptions.

**Acceptance**
- Curl to each `/health` returns `200` when deps are up; `5xx` with reason when down.
- CI smoke test hits `/health` successfully.

**Output:** concise diffs + notes.

> References: §13 “Health checks” and §9 “API Smoke”.

---

## P3 — Shared HTTP Client + Resilience (Circuit Breaker/Retry)
**Goal:** Standardize inter‑service calls with timeouts, retries, backoff, and shaped errors.

**Files**
- `services/shared/http_client.py`
- `api_gateway/services/*` (replace ad‑hoc requests with wrapper)

**Do**
1. Provide `get/post` helpers with configurable timeout, `max_retries`, exponential backoff.
2. Pass through `X‑Correlation‑ID` headers.
3. Standardize error payloads for upstream failures; raise typed exceptions and log upstream status/latency.

**Do NOT** change business logic or hardcode URLs.

**Acceptance**
- Inter‑service calls use the wrapper.
- Logs include latency and upstream status.
- Failure returns consistent `5xx` with trace/corr id.

**Output:** concise diffs + notes.

> References: §6 “Probe Checklist” + §11 “Risk Mitigations”.

---

## P4 — Debug Probe: Correlation IDs + Structured Logs
**Goal:** End‑to‑end correlation and JSON logs.

**Files**
- `api_gateway/middleware/correlation.py`
- `services/*/middleware/correlation.py`
- `services/shared/logging.py`

**Add**
- Middleware injects/propagates `X‑Correlation‑ID`.
- JSON logs: `{corr_id, route, method, status, latency_ms, svc:"evidence|storyboard|render"}`.

**Acceptance**
- One run shows correlated entries across services for a single request.

> References: §6 “Probe Checklist”, §10 “Review Checklist”.

---

## P5 — Evidence Service: Smoke Path (Upload → Process → Store)
**Goal:** Real, non‑mock happy path via API Gateway.

**Files**
- `services/evidence/routers/upload.py`
- `api_gateway/routers/evidence.py`
- `shared/storage/factory.py` (see P6)

**Do**
1. Verify port/route wiring; replace mock adapters with real calls via shared HTTP client.
2. Minimal validation (MIME/size).
3. Return real `evidence_id` persisted in DB.

**Do NOT** leave MOCK/placeholder code in prod paths.

**Acceptance**
- `POST /evidence` (through API Gateway) stores file and returns `evidence_id`.
- `grep` shows no `MOCK` in production code paths.

**Output:** concise diffs + notes.

> References: §1 “No mock data in prod paths”, §8 “No‑Mocks Gate”.

---

## P6 — Storage Backend: MinIO/S3 Factory
**Goal:** Pluggable storage backends used by Evidence & Render.

**Files**
- `shared/storage/factory.py`
- `shared/storage/backends/{local.py,minio.py,s3.py}`
- `.env.example` (add storage keys)

**Do**
1. Select backend from env; validate required keys on startup (non‑dev).
2. Implement `put_file`, `get_url`, `delete` primitives.
3. Replace inline filesystem ops with factory calls in Evidence & Render.

**Do NOT** hardcode paths/buckets.

**Acceptance**
- Upload persists to configured backend.
- `GET` returns time‑limited download URL (or static path for `local`).

> References: §3 env rules; §8 acceptance around env/config.

---

## P7 — Storyboard Service: Compile Workflow (No Stubs)
**Goal:** Real compile flow persisted with status.

**Files**
- `services/storyboard/routers/compile.py`
- `api_gateway/routers/storyboard.py`
- `db/models/storyboard.py` (status fields if missing)

**Do**
1. Replace stubs with real service call via shared HTTP client.
2. Persist storyboard status `{draft, active, ...}` with minimal contract.
3. Return `compile_id` for downstream render.

**Do NOT** use constants in list/get routes (query DB).

**Acceptance**
- `POST /storyboards/{id}/compile` returns `compile_id`; list/get reflect DB rows.

---

## P8 — Render Service: Queue → Status → Output
**Goal:** Pollable render lifecycle without blocking.

**Files**
- `services/render/routers/renders.py`
- `api_gateway/routers/renders.py`
- `shared/storage/factory.py` (reuse)

**Do**
1. `POST /renders` creates job (`status=queued`) with `correlation_id`; simulated worker tick OK for V1.
2. `GET /renders/{id}` shows status transitions; on `completed`, provide output path or download URL.
3. Enforce timeout/backoff to avoid infinite polling; cap retries.

**Do NOT** block request during rendering.

**Acceptance**
- End‑to‑end flow completes in ≤60s (sim OK).
- UI can poll and show progress `0..100`.

---

## P9 — DB Migrations & Seed (Cases/Evidence/Storyboard)
**Goal:** Reproducible schema and dev data.

**Do**
- Convert models → initial Alembic migration (cases, evidence, storyboards, renders).
- `scripts/seed_dev.py` → 1 user, 1 case, 1 storyboard.

**Acceptance**
- `alembic upgrade head` + `python scripts/seed_dev.py` → list endpoints show seeded data.

> References: Starter Pack “C. Migrations & Seeding”.

---

## P10 — API Smoke Tests (Health, CRUD, Render Poll)
**Goal:** Lean pytest/httpx smoke.

**Files**
- `tests/test_smoke_api.py`

**Do**
1. Test `/health` 200 for API Gateway & core services.
2. Cases CRUD basic (create/list).
3. Create storyboard + `POST /renders` + poll → `completed` (happy path).

**Do NOT** add heavy fixtures; keep deterministic seed IDs.

**Acceptance**
- Tests pass locally and in CI.

> References: §9 “API Smoke (pytest/httpx)”.

---

## P11 — CI Guardrails: No‑Mocks & Import Hygiene
**Goal:** Block mock residue and import breaks.

**Files**
- `.github/workflows/ci.yml`
- `scripts/check_forbidden_tokens.sh` (grep)

**Do**
1. Fail build on forbidden tokens (`MOCK`, `dev-user`, `127.0.0.1`) outside tests/examples.
2. Run `python -c "import services.api_gateway"` to catch package/import errors.

**Acceptance**
- CI fails on mock residues; import check passes pre‑merge.

> References: §11 “Risk Mitigations”.

---

## P12 — Error Handling Policy: Typed 4xx/5xx
**Goal:** Normalize error responses with corr_id.

**Files**
- `shared/errors.py`
- `api_gateway/routers/*` (wrap external calls)
- `services/*/routers/*`

**Do**
1. Map validation → `400`; upstream timeouts → `504`; upstream `5xx` → `502`.
2. Include `corr_id` and machine‑readable `code` in body.
3. Log once at the edge; avoid duplicate stack traces.

**Acceptance**
- Known failure paths return typed errors with `corr_id`.

> References: §10 “Errors: correct HTTP codes; no bare except”.

---

## P13 — Performance & Observability: Timings + p95
**Goal:** Minimal metrics and threshold alerts.

**Files**
- `shared/metrics.py`
- `services/*/routers/*` (wrap critical ops)

**Do**
1. Capture `latency_ms` for external HTTP, DB round trips, render ticks.
2. Expose `/metrics` JSON: `{render_queue_depth, p95_render_ms, error_rate}`.
3. Log WARN when thresholds exceeded.

**Acceptance**
- Demo run shows metrics updating; logs highlight p95 and queue depth.

> References: §13 “Metrics to watch”.

---

## P14 — Frontend Wiring: Polling & No‑Mock Gate
**Goal:** UI uses real endpoints with capped backoff; no mock data in prod.

**Files**
- `web/*` or `case-dashboard/*`
- `frontend/.env` (API base URL)

**Do**
1. Use API Gateway routes for cases/evidence/storyboards/renders.
2. Implement capped backoff polling (1s → 2s → 4s; max 30s).
3. Verify no mock data remains in production build.

**Acceptance**
- UI executes End‑to‑End Render Happy Path from login to download link.

---

## Operational Notes & Startup Order
- Boot order (local): DB → Redis → Storage (MinIO/S3) → Evidence → Storyboard → Render → API Gateway → Frontend.
- Each service must pass `/health` before moving to the next.
- Use `docs/ServiceInventory.md` for ports, health paths, and `curl` commands.

---

## README/PR Template Hooks
- **README:** link to this spec and `docs/ServiceInventory.md`; add “Quickstart → Health checks → Smoke tests”.
- **PR Template:** add checklist (Config gate, No‑mocks scan, Health passes, Smoke tests updated).

---

## How to Test (per PR)
1. Set env via `.env` (or tool‑specific `.env.*`); run service locally.
2. Verify fast‑fail on missing required env in non‑dev.
3. Check startup logs for effective config (secrets masked).
4. Hit `/health` and `/metrics`.
5. Run `pytest -q tests/test_smoke_api.py`.

---

**Change Control:**
- Keep each PR ≤300 LOC focused on one P‑item.
- Include concise diff + notes; avoid large code dumps.
- Tag owners for review; require green CI with smoke tests.

