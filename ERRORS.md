# ERRORS — Typed Responses

Consistent, machine-readable error bodies with correlation IDs.

## Canonical Body
```json
{
  "code": "UPSTREAM_TIMEOUT",
  "message": "Evidence service timed out",
  "corr_id": "0b8c...",
  "details": { "upstream": "evidence", "timeout_ms": 2000 }
}
```

## Mappings

* **400 — VALIDATION\_ERROR**: bad input, schema violations
* **502 — UPSTREAM\_ERROR**: upstream returned 5xx
* **504 — UPSTREAM\_TIMEOUT**: upstream didn't respond in time
* **500 — INTERNAL\_ERROR**: unexpected exception (logged once at the edge)
* **500 — STORAGE\_UNAVAILABLE**: storage backend not reachable
* **500 — CFG\_MISSING**: required configuration is missing (non-dev)

## Rules

* Include `corr_id` in every error.
* Log the stack trace **once** at the edge; downstreams should not duplicate.
* No global `try/except`. Catch narrow exceptions and map to the above codes.
* Never leak secrets in messages or details.

## Examples

**Validation (400)**

```json
{ "code":"VALIDATION_ERROR", "message":"file_type is required", "corr_id":"..." }
```

**Timeout (504)**

```json
{ "code":"UPSTREAM_TIMEOUT", "message":"Storyboard service timed out", "corr_id":"...", "details":{"timeout_ms":2000} }
```

**Config (500)**

```json
{ "code":"CFG_MISSING", "message":"MINIO_ACCESS_KEY not set", "corr_id":"..." }
```
