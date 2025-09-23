# CONTRIBUTING

## Tooling & Versions
- Python **3.11**, Node 18+
- `pip` + `venv`
- Docker + Compose, Make

## Setup
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
make up
```

## Branching & PRs

* Protect `main`. Use feature branches, small PRs (≤300 LOC).
* Include **How to Test**, and acceptance criteria in PR.
* If pinned docs change (README/ARCHITECTURE/CONFIG/ERRORS/OBSERVABILITY/CONTRIBUTING/ROADMAP/MASTER\_PROMPT/ADRs), request review (CODEOWNERS).

## CI Guardrails

* **No-Mocks Guard**: blocks `MOCK|dev-user|127.0.0.1|PLACEHOLDER_TOKEN|FAKE_|DUMMY_` outside tests/examples/docs.
* **Import Hygiene**: `python -c "import services.api_gateway"`
* Lint/format, security scans, tests must pass.

## Coding Rules

* Env-driven config; **no hardcoded URLs/secrets**.
* Health endpoints must be **fast**; no sleeps/blocking.
* Use shared HTTP client (timeouts, retries, backoff, correlation).
* Typed errors: 400/502/504 with `corr_id`; log once at the edge.
* Structured logs JSON: `{corr_id, route, method, status, latency_ms, svc}`.

## Docs Contract

* **Living**: `SPECS/*`, `RUNBOOKS/*`, `tasks/*`, `prompts/TASK_TEMPLATE.md`
* **Pinned**: README, ARCHITECTURE, CONFIG, ERRORS, OBSERVABILITY, CONTRIBUTING, ROADMAP, prompts/MASTER\_PROMPT.md, ADRs/\*