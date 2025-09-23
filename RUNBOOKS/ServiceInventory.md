# Service Inventory (Local Dev)

> Boot order matters. Verify each service `/health` before starting the next.

## Startup Order (recommended)
1) Postgres
2) Redis
3) MinIO
4) Temporal
5) Evidence Service
6) Storyboard Service
7) Timeline Compiler
8) Render Service
9) API Gateway
10) Frontend (UI)

> If 800x ports are busy, bump the series by **+10** (8000→8010, 8001→8011, …). Keep README and `.env` in sync.

## Services Table

| Service              | Compose/K8s Name      | Port  | Base URL                   | Health Path | Dependencies                   |
|----------------------|-----------------------|-------|----------------------------|-------------|--------------------------------|
| API Gateway          | `api-gateway`         | 8000  | http://localhost:8000      | `/health`   | Evidence, Storyboard, Render   |
| Evidence Service     | `evidence_processor`  | 8001  | http://localhost:8001      | `/health`   | Postgres, Redis, Storage       |
| Storyboard Service   | `storyboard-service`  | 8002  | http://localhost:8002      | `/health`   | Postgres, Redis                |
| Timeline Compiler    | `timeline-compiler`   | 8003  | http://localhost:8003      | `/health`   | Postgres, Redis, Temporal      |
| Render Service       | `render-service`      | 8004  | http://localhost:8004      | `/health`   | Storage, Redis                 |
| Temporal Server      | `temporal`            | 7233  | n/a                        | `/`         | Postgres (Temporal DB)         |
| Temporal Worker      | `temporal-worker`     | n/a   | n/a                        | n/a         | Temporal                        |
| Temporal Bridge      | `temporal-event-bridge`| n/a  | n/a                        | n/a         | Temporal                        |
| Redis                | `redis`               | 6380  | redis://localhost:6380     | n/a         | —                              |
| Postgres             | `postgres`            | 5432  | n/a                        | n/a         | —                              |
| MinIO                | `minio`               | 9000  | http://localhost:9000      | `/minio/health/live` | Disk                   |
| OPA (optional)       | `opa`                 | (TBD) | (TBD)                      | (TBD)       | —                              |
| Cerbos (optional)    | `cerbos`              | (TBD) | (TBD)                      | (TBD)       | —                              |

> **OpenAPI (Gateway):** http://localhost:8000/docs

## Health Verification (curl)
```bash
curl -f http://localhost:8000/health  # API Gateway
curl -f http://localhost:8001/health  # Evidence Processor
curl -f http://localhost:8002/health  # Storyboard Service
curl -f http://localhost:8003/health  # Timeline Compiler
curl -f http://localhost:8004/health
```

## Notes

- All services implement `GET /health` (fast, non-blocking).
- Storage backends selected via `STORAGE_BACKEND` (minio default).
- Temporal defaults: `TEMPORAL_HOST=localhost:7233`, `TEMPORAL_NAMESPACE=legal-sim`.
- If using OPA/Cerbos, update ports and health paths once finalized.