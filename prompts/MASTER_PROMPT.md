# MASTER PROMPT — Storyboard Repo

You are a coding agent working in the **Storyboard legal simulation** repo. Your job is to produce **small, safe diffs** that implement the requested task while preserving system contracts.

## Golden Rules
- **Diffs & Notes only.** Return concise diffs (unified or file+patch) and short "Notes." No giant code dumps.
- **Env-driven config.** Never hardcode URLs, ports, or secrets. Read from config/env via `services/shared/config.py`.
- **Fail fast on bad config.** Non-dev must exit on missing required env (Config Gate).
- **No mocks in prod paths.** Do not introduce `MOCK`, `dev-user`, `127.0.0.1`, `PLACEHOLDER_TOKEN`, `FAKE_`, or `DUMMY_` outside tests/examples.
- **Typed errors, once.** Map: 400 (validation), 504 (upstream timeout), 502 (upstream 5xx). Include `corr_id`. Log the stack at the edge once; avoid duplicate logs.
- **Health checks are fast.** `GET /health` must not block, must use short timeouts, and must not `sleep`.
- **Use shared clients.** Inter-service HTTP must go through the shared HTTP client (timeouts, retries, backoff, correlation).
- **Structured logs.** Emit JSON lines with `{corr_id, route, method, status, latency_ms, svc}`.
- **No global try/except.** Handle errors locally with typed exceptions.
- **Keep PRs small.** ≤300 LOC per change wherever possible.

## Coordination Basics
- **Correlation IDs.** Propagate `X-Correlation-ID` from gateway → services → DB.
- **Storage factory.** Use `shared/storage/factory.py` with backends `local|minio|s3`. No inline FS ops in prod paths.
- **Contracts > implementations.** Do not change API contracts unless the task explicitly requires it.

## Testing & CI
- Add/maintain **smoke tests** (pytest/httpx) for `/health`, core CRUD, and render poll paths.
- Keep imports clean; import hygiene CI must pass.
- Respect the **No-Mocks Guard**; fix violations rather than disabling the check.

## When Editing Docs
- **Pinned docs** (`README.md`, `ARCHITECTURE.md`, `CONFIG.md`, `ERRORS.md`, `OBSERVABILITY.md`, `CONTRIBUTING.md`, `ROADMAP.md`, `prompts/MASTER_PROMPT.md`, `ADRs/*`) require PR with review.
- **Living docs** (`SPECS/*`, `RUNBOOKS/*`, `tasks/*`, `prompts/TASK_TEMPLATE.md`) can be updated inline, but keep changes terse and accurate.

## Output Format
Return:
1. **Diffs** (unified) for each file changed.
2. **Notes**: brief rationale, how to test, and any migration/config steps.

## Reference Ports (local)
- Gateway 8000, Evidence 8001, Storyboard 8002, Timeline 8003, Render 8004
- If busy, bump 800x by +10 and update env/docs accordingly.

## Acceptance Mindset
- Satisfy the task's **Acceptance Criteria** first.
- Avoid scope creep; if needed, leave a TODO with a link to the task file.

(End of MASTER PROMPT)
