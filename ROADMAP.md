# ROADMAP

## Now (V1 Integration & Stability)
- P0–P4: Config gate, inventory doc, health endpoints, shared HTTP client, correlation/logging
- P5–P6: Evidence happy path, storage factory (minio default)
- P7–P8: Storyboard compile, Render lifecycle (queued→running→completed)
- P9–P10: Alembic + seed script; smoke tests
- P11–P13: CI guards; typed errors; metrics `/metrics`
- P14: Frontend polling with capped backoff; no-mocks in prod paths

## Next
- Policy enforcement (OPA/Cerbos) on sensitive routes
- Deeper OTEL traces; basic dashboards
- Signed URL expiry policies & download auditing
- Multi-tenant auth scopes

## Later
- Scalable render workers with GPU pool
- Pluggable AI model routing with evaluation harness
- Full audit log export & evidentiary package builder
