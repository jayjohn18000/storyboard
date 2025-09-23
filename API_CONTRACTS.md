# API CONTRACTS (snapshot)

> Canonical reference for agents. Keep concise and link to OpenAPI when available.
OpenAPI (Gateway): http://localhost:8000/docs

## Health
**GET** `/health` → 200
```json
{ "status":"ok", "db":"ok|fail", "redis":"ok|fail", "storage":"ok|fail", "upstreams":{} }
```

5xx with `{code,message,corr_id}` when critical deps fail.

## Metrics

**GET** `/metrics` → 200

```json
{ "service":"gateway", "uptime_s":123, "p95_http_ms":42, "error_rate_1m":0.00 }
```

## Evidence

**POST** `/evidence` (multipart/form-data)

* `file`: binary
* returns `201`:

```json
{ "evidence_id":"uuid", "mime":"application/pdf" }
```

## Storyboards

**POST** `/storyboards` → `201`

```json
{ "id":"uuid", "case_id":"uuid", "title":"...", "status":"draft" }
```

**POST** `/storyboards/{id}/compile` → `202`

```json
{ "compile_id":"uuid", "status":"queued" }
```

## Renders

**POST** `/renders` body:

```json
{ "storyboard_id":"uuid" }
```

→ `202`:

```json
{ "render_id":"uuid", "status":"queued" }
```

**GET** `/renders/{id}` → `200`:

```json
{ "render_id":"uuid", "status":"queued|running|completed|failed", "output_url":null }
```

If `completed`, `output_url` is a signed URL or path.

## Errors (all endpoints)

Body:

```json
{ "code":"VALIDATION_ERROR|UPSTREAM_TIMEOUT|UPSTREAM_ERROR|CFG_MISSING|STORAGE_UNAVAILABLE",
  "message":"...", "corr_id":"...", "details":{...} }
```
