# ARCHITECTURE

## System Overview
Microservices for legal storyboard creation with deterministic rendering and strong provenance.

### Services
- **API Gateway** — request routing, auth, correlation IDs, error shaping
- **Evidence Service** — ingestion, metadata, storage (via factory)
- **Storyboard Service** — case/storyboard CRUD, compile workflow
- **Timeline Compiler** — sequence reconciliation, Temporal workflows
- **Render Service** — job queue → render → artifact URL
- **Infra** — Postgres, Redis, MinIO, Temporal, (optional) OPA/Cerbos

### Data Flow (happy path)
1. Client → **Gateway**: upload evidence → **Evidence** persists metadata, writes binary via storage factory → returns `evidence_id`.
2. Client → **Gateway**: compile storyboard → **Storyboard** marks status, triggers **Timeline** (Temporal) for reconciliation.
3. Client → **Gateway**: render request → **Render** enqueues job, stores output via storage factory → returns pollable `render_id`.

### Ports (local)
Gateway 8000 · Evidence 8001 · Storyboard 8002 · Timeline 8003 · Render 8004  
Redis 6380 · Postgres 5432 · MinIO 9000 · Temporal 7233  
> If busy, bump the 800x series by +10.

### Cross-cutting
- **Config Gate:** env-driven, fail fast non-dev
- **HTTP client:** timeouts, retries, backoff, correlation header
- **Health:** fast `/health` per service; short timeouts
- **Logs:** JSON lines `{corr_id, route, method, status, latency_ms, svc}`
- **Metrics:** `/metrics` JSON (p95, queue_depth, error_rate)
- **Errors:** typed (400, 502, 504) with `{code, message, corr_id}`

### Storage Factory
Backends: `local|minio|s3`  
Primitives: `put_file`, `get_url`, `delete`  
Env: `STORAGE_BACKEND`, `MINIO_*`

### Temporal
`TEMPORAL_HOST=localhost:7233`, `TEMPORAL_NAMESPACE=legal-sim`  
Workers: `temporal-worker`, bridge: `temporal-event-bridge`

### Security & Policy (stubs)
- JWT for auth (secret in env)
- (Optional) OPA/Cerbos sidecar for policy checks
