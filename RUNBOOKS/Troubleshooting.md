# Troubleshooting

## 1) Port Conflicts (800x busy)
**Symptom:** services fail to bind (EADDRINUSE).
**Fix:**
- Choose a +10 offset: 8010/8011/8012/8013/8014.
- Update `.env` service URLs to match.
- Restart: `docker-compose up -d --force-recreate`.

## 2) Import Path Errors ("services module not found")
**Symptom:** `ModuleNotFoundError: services...`
**Fix:**
- Ensure you run from repo root so relative imports resolve.
- Verify `PYTHONPATH` includes repo root (optional).
- Run import hygiene check:
```bash
python -c "import services.api_gateway" && echo OK
```

## 3) Docker Volume Permissions (evidence storage)

**Symptom:** Evidence upload fails; MinIO or local storage path permission denied.
**Fix:**

* On macOS/Linux: set UID/GID compatible with container user.
* Ensure host directory exists and is writable:

```bash
mkdir -p ./data/minio && chmod -R 775 ./data/minio
```

* For MinIO via Compose, confirm env matches `MINIO_*` and bucket exists.

## 4) Config Gate Failures

**Symptom:** App exits on startup citing missing env.
**Fix:**

* Set `APP_ENV=development` for relaxed local runs.
* For staging/production, provide all required envs per `CONFIG.md`.

## 5) Health Fails or Hangs

**Symptom:** `/health` 5xx or long response.
**Fix:**

* Ensure health uses **short timeouts** and does not block.
* Verify dependencies (DB/Redis/Storage) are reachable.
* Inspect logs for `{corr_id, route, latency_ms}` entries.

If issues persist, open an issue with: `.env` (redact secrets), logs (with `corr_id`), and steps to reproduce.
