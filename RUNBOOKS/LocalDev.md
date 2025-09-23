# Local Dev

## Prereqs
- Python 3.11
- Node 18+ (for frontend)
- Docker + Docker Compose
- Make

## First Run
```bash
# clone
git clone <REPO_URL> storyboard && cd storyboard

# env
cp .env.example .env

# boot stack
make up    # or: docker-compose up -d

# frontend
cd web/case-dashboard && npm install && npm start
```

## Useful Commands

```bash
# migrations
make db-upgrade
make db-downgrade

# seed (P9)
python scripts/seed_dev.py

# health checks
make health
curl -f http://localhost:8000/health

# tests
pytest -q
```

## Service Ports (defaults)

* Gateway 8000, Evidence 8001, Storyboard 8002, Timeline 8003, Render 8004
* Redis 6380, Postgres 5432, MinIO 9000, Temporal 7233

> If 800x busy, bump all by **+10** and update `.env`.

## Env Cheatsheet

See `CONFIG.md` and `.env.example`. Critical keys:

* `APP_ENV`, `DATABASE_URL`, `REDIS_URL`
* `STORAGE_BACKEND=minio`, `MINIO_*`
* Service URLs: `API_GATEWAY_URL`, `EVIDENCE_SERVICE_URL`, `STORYBOARD_SERVICE_URL`, `RENDER_SERVICE_URL`
* Security: `JWT_SECRET_KEY`, `ENCRYPTION_KEY`
* OTEL: `OTEL_SERVICE_NAME`, `OTEL_SERVICE_VERSION`
* Temporal: `TEMPORAL_HOST`, `TEMPORAL_NAMESPACE`
* CORS: `CORS_ORIGINS`

## OpenAPI

* Gateway: [http://localhost:8000/docs](http://localhost:8000/docs)
