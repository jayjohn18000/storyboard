# CONFIG

Central, environment-driven configuration. **No hardcoded URLs/secrets.** When `APP_ENV != development`, the app **fails fast** on missing required keys.

## Environments
- `development` — relaxed validation (missing non-critical keys allowed)
- `staging` — strict validation
- `production` — strict validation

## Service URLs & Ports (local defaults)
> If any 800x port is busy, bump the series by **+10** (Gateway 8010, Evidence 8011, Storyboard 8012, Timeline 8013, Render 8014). Update `.env` accordingly.

| Service              | Default Port | Example URL                     |
|----------------------|--------------|----------------------------------|
| API Gateway          | 8000         | `http://localhost:8000`         |
| Evidence Service     | 8001         | `http://localhost:8001`         |
| Storyboard Service   | 8002         | `http://localhost:8002`         |
| Timeline Compiler    | 8003         | `http://localhost:8003`         |
| Render Service       | 8004         | `http://localhost:8004`         |
| Frontend (UI)        | 3002         | `http://localhost:3002`         |
| Redis                | 6380         | `redis://localhost:6380`        |
| Postgres             | 5432         | `postgres://...:5432/...`       |
| MinIO                | 9000         | `http://localhost:9000`         |
| Temporal             | 7233         | `localhost:7233`                |

## Environment Variables

### Core
- `APP_ENV` — `development|staging|production` (**required**)
- `DATABASE_URL` — SQLAlchemy URL for Postgres (**required**)
- `REDIS_URL` — Redis URL (**required**)

### Service URLs
- `API_GATEWAY_URL` — e.g., `http://localhost:8000` (**required non-dev**)
- `EVIDENCE_SERVICE_URL` — e.g., `http://localhost:8001` (**required non-dev**)
- `STORYBOARD_SERVICE_URL` — e.g., `http://localhost:8002` (**required non-dev**)
- `RENDER_SERVICE_URL` — e.g., `http://localhost:8004` (**required non-dev**)

### Storage
- `STORAGE_BACKEND` — `local|minio|s3` (default: `minio`)
- `MINIO_ENDPOINT` — e.g., `http://localhost:9000` (req if `minio`)
- `MINIO_ACCESS_KEY` — (req if `minio`)
- `MINIO_SECRET_KEY` — (req if `minio`)
- `MINIO_BUCKET` — default `legal-sim-evidence` (req if `minio`)

### Security
- `JWT_SECRET_KEY` — required non-dev
- `ENCRYPTION_KEY` — required non-dev

### Workflow/Orchestration
- `TEMPORAL_HOST` — default `localhost:7233`
- `TEMPORAL_NAMESPACE` — default `legal-sim`

### Web
- `CORS_ORIGINS` — CSV; default `http://localhost:3000,http://localhost:3001,http://localhost:3002`

### Nice-to-have (safe defaults)
- `LOG_LEVEL` — `INFO|DEBUG|WARN|ERROR` (default `INFO`)

## Example `.env.example`

```bash
# Environment
APP_ENV=development
LOG_LEVEL=INFO

# Datastores
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/storyboard
REDIS_URL=redis://localhost:6380/0

# Services
API_GATEWAY_URL=http://localhost:8000
EVIDENCE_SERVICE_URL=http://localhost:8001
STORYBOARD_SERVICE_URL=http://localhost:8002
RENDER_SERVICE_URL=http://localhost:8004

# Storage (minio default)
STORAGE_BACKEND=minio
MINIO_ENDPOINT=http://localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=legal-sim-evidence

# Security (use strong secrets outside dev)
JWT_SECRET_KEY=changeme-in-non-dev
ENCRYPTION_KEY=change-this-in-non-dev

# Orchestration
TEMPORAL_HOST=localhost:7233
TEMPORAL_NAMESPACE=legal-sim

# Web
CORS_ORIGINS=http://localhost:3000,http://localhost:3001,http://localhost:3002
```

## Config Gate (Enforcement)
- In `services/shared/config.py`, on import/startup:
  - Load env, validate required keys.
  - If `APP_ENV != development` and any required key is missing → **raise** with a clear error and exit.
- API Gateway startup should log the **effective config** (mask secrets).
