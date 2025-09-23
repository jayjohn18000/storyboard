# Storyboard — Legal Simulation Platform

A comprehensive platform for creating deterministic, court-admissible legal visualizations and storyboards. Using client-provided documentation and evidence, the system builds a visual, defensible case, rejects counterclaims where possible, and explains why the client is in the right.

---

## 🧭 Architecture Overview

- **Microservices:** API Gateway, Evidence, Storyboard, Timeline Compiler, Render
- **AI Orchestration:** Temporal for workflow management (intake, reconciliation, compilation)
- **Dual Modes:** Sandbox (experimentation) vs Demonstrative (court-admissible)
- **Deterministic Rendering:** Reproducible outputs for legal proceedings
- **Chain of Custody:** Provenance + WORM storage
- **Policy-Driven Validation:** OPA/cerbos-style rules for admissibility & compliance

**Tech Stack**
- **Backend:** Python (FastAPI), PostgreSQL, Redis, Alembic, Temporal
- **Frontend:** React + TypeScript, RTK Query, Tailwind, Heroicons
- **Infra:** Docker Compose (local), Kubernetes (optional), observability stack
- **Testing:** pytest, Jest/RTL
- **Dev:** Make, Git

---

## 🚀 Quickstart (Local Dev)

> If ports 8000/8001 are busy, bump the 800x series by **+10** (Gateway 8010, Evidence 8011, …) and keep `.env` + README in sync.

```bash
# 1) Clone and enter
git clone <REPO_URL> storyboard
cd storyboard

# 2) Boot core stack
make up
# or
docker-compose up -d

# 3) Start frontend
cd web/case-dashboard
npm start

# 4) Open UI
open http://localhost:3002
OpenAPI (Gateway): http://localhost:8000/docs
```

### 🔌 Default Local Ports

| Service | Port | Health URL |
|---------|------|------------|
| API Gateway | 8000 | http://localhost:8000/health |
| Evidence Service | 8001 | http://localhost:8001/health |
| Storyboard Service | 8002 | http://localhost:8002/health |
| Timeline Compiler | 8003 | http://localhost:8003/health |
| Render Service | 8004 | http://localhost:8004/health |
| Frontend | 3002 | http://localhost:3002 |
| Redis | 6380 |  |
| Postgres | 5432 |  |
| MinIO | 9000 | http://localhost:9000 |
| Temporal | 7233 |  |

### 🧩 Environment & Config Gate

`APP_ENV` controls validation. When `APP_ENV != development`, startup fails fast if required env is missing.

**APP_ENV:** `development` (relaxed) • `staging` • `production` (strict)

**Required keys:**
- **Core:** `APP_ENV`, `DATABASE_URL`, `REDIS_URL`
- **Services:** `API_GATEWAY_URL`, `EVIDENCE_SERVICE_URL`, `STORYBOARD_SERVICE_URL`, `RENDER_SERVICE_URL`
- **Storage:** `STORAGE_BACKEND` ∈ `{local,minio,s3}`
- **If minio:** `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET`
- **Security:** `JWT_SECRET_KEY`, `ENCRYPTION_KEY`
- **Optional:** `CORS_ORIGINS` (CSV), `TEMPORAL_HOST`

See `.env.example` for a canonical list. Do not commit secrets.

### 🏥 Health & Smoke

All services expose `GET /health` with JSON like:

```json
{ "status":"ok", "db":"ok|fail", "redis":"ok|fail", "storage":"ok|fail", "upstreams":{...} }
```

**Smoke check:**
```bash
make health
# or minimal:
curl -f http://localhost:8000/health \
 && curl -f http://localhost:8001/health \
 && curl -f http://localhost:8002/health
```

### 🗃️ Migrations & Seed (P9)

Alembic is configured.

```bash
# upgrade
make db-upgrade
# or
cd services/shared && alembic upgrade head

# rollback one
make db-downgrade
# or
cd services/shared && alembic downgrade -1

# seed (P9)
python scripts/seed_dev.py
```

If `scripts/seed_dev.py` isn't present yet, initial schema may be mounted via Compose (legacy). P9 adds the seed script.

---

## 🧠 Core Capabilities

- **Evidence Processing:** OCR/ASR/NLP (pluggable), duplicate detection, chain of custody
- **AI Agents (Sandbox only):** evidence intake & triage; timeline reconciliation & conflict detection
- **Storyboard Creation:** visual timelines anchored to evidence
- **3D / Scene Graphs:** OpenUSD-style scene descriptions (optional)
- **Render Pipeline:** deterministic outputs (e.g., Blender integration)
- **Compliance:** admissibility checks, audit trails, WORM storage

For workflow details, see Temporal orchestration docs (link/placeholder).

---

## 🗂️ Repo Layout (Docs-first)

- **SPECS/** — specifications (e.g., V1-Integration-and-Stability.md)
- **RUNBOOKS/** — ServiceInventory, LocalDev, Troubleshooting
- **prompts/** — MASTER_PROMPT.md, TASK_TEMPLATE.md
- **tasks/** — one brief per change (≤200 lines), closed when merged
- **ADRs/** — architecture decisions (optional; start with .gitkeep)

**Notable code paths:**
- `services/shared/` — config, http client, storage factory, models
- `services/api_gateway/routers/` — gateway endpoints
- `services/evidence-processor/` — evidence pipeline
- `web/case-dashboard/` — frontend
- `alembic/versions/` — DB migrations
- `tests/` — unit/integration/e2e

---

## 🤖 Agent Quick Brief (Cursor/Coding Agents)

Read `prompts/MASTER_PROMPT.md` and the relevant `/tasks/*.md` first.

- Respect the **Config Gate:** no hardcoded URLs; read from env; fail fast in non-dev.
- Health endpoints must be fast and non-blocking (short timeouts).
- Use the shared HTTP client (timeouts/retries/backoff; pass X-Correlation-ID).
- Emit structured logs `{corr_id, route, method, status, latency_ms, svc}`.
- Return typed errors: 400 validation, 504 upstream timeout, 502 upstream 5xx; include corr_id.
- **Production paths:** no MOCK data. CI enforces a no-mocks scan.

---

## ✅ Contributing & CI

**Owner:** @jayjohn18000

- Protect main (PR required).
- Add `.github/CODEOWNERS` (owner for pinned docs).

**CI targets:**
- **Lint/format:** ruff, black, isort, mypy, TS lint
- **Security:** bandit, safety, Trivy
- **Tests:** unit, integration, e2e
- **Build:** Docker images
- **No-Mocks scan (P11):** fail on `MOCK|dev-user|127.0.0.1` outside tests/examples
- **Import hygiene:** `python -c "import services.api_gateway"`

---

## 📜 License & Status

- **License:** MIT (see LICENSE)
- **Status:** V1 in progress — Alpha

---

## 🔗 Links

- **OpenAPI (local):** http://localhost:8000/docs
- **Issues:** GitHub (enable when ready)
- **Notion board:** (add link when created)