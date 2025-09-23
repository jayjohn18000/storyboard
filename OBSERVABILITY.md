# OBSERVABILITY

Minimal, consistent observability across services: structured logs, correlation IDs, timings, and a small `/metrics` JSON.

## Correlation IDs
- Propagate `X-Correlation-ID` from API Gateway → services → DB.
- If absent, generate a UUID at the edge.
- Include it in logs and error bodies.

## Structured Logs (JSON lines)
Each inbound request and upstream call should emit one JSON line:
```json
{
  "ts": "2025-09-19T12:34:56.789Z",
  "svc": "evidence|storyboard|render|gateway",
  "route": "GET /health",
  "method": "GET",
  "status": 200,
  "latency_ms": 12,
  "corr_id": "0b8c...",
  "msg": "request_ok"
}
```

For upstream HTTP calls, add:

```json
{
  "ts": "...",
  "svc": "gateway",
  "upstream": "evidence",
  "method": "POST",
  "url": "/v1/evidence",
  "status": 201,
  "latency_ms": 87,
  "corr_id": "0b8c...",
  "msg": "upstream_ok"
}
```

## Timings

* Capture timing for: HTTP upstream calls, DB round trips, render ticks.
* Emit WARN when thresholds exceeded (e.g., p95 render ms > target).

## Metrics Endpoint

* Path: `GET /metrics` on each service.
* Content-Type: `application/json`.
* Example:

```json
{
  "service": "render",
  "uptime_s": 4123,
  "p95_http_ms": 42,
  "render_queue_depth": 1,
  "error_rate_1m": 0.00
}
```

## OpenTelemetry (OTEL)

**Env keys per service**

* `OTEL_SERVICE_NAME` — logical service name (e.g., `api-gateway`, `evidence-processor`)
* `OTEL_SERVICE_VERSION` — semver/git sha
* (Optional exporters) `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_EXPORTER_OTLP_HEADERS`

**Guidelines**

* Export traces/spans for inbound requests and upstream calls.
* Respect `APP_ENV=development` to keep OTEL optional locally.

## Health Checks

* `GET /health` must be fast, non-blocking (short timeouts), and reflect dependency summary:

```json
{ "status":"ok", "db":"ok", "redis":"ok", "storage":"ok", "upstreams": {"storyboard":"ok"} }
```

Return 5xx with brief reason if a critical dependency is down.

## Dashboards (later)

* Add lightweight panels: p95 HTTP, error\_rate, queue\_depth, and health status counts.
