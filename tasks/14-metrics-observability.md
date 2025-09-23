# Task: Metrics and Observability Implementation

## Goal
Add basic metrics collection and observability features to monitor system health and performance.

## Files to Touch
- `services/shared/metrics.py` (metrics collection)
- `services/*/routers/*` (add metrics collection)
- `services/*/main.py` (expose metrics endpoints)
- `monitoring/dashboards/` (basic dashboards)

## Constraints
- Capture latency for HTTP calls, DB operations, render jobs
- Expose `/metrics` endpoint on each service
- Use JSON format for metrics
- Log warnings when thresholds exceeded

## Acceptance Criteria
- All services expose `/metrics` endpoint
- Metrics include uptime, p95 latency, error rates
- HTTP and DB operations are timed
- Warnings logged when thresholds exceeded
- Metrics format is consistent across services

## Out of Scope
- Complex alerting rules
- Metrics aggregation
- Custom dashboards

## Test Steps
```bash
# Test metrics endpoints
curl http://localhost:8000/metrics
curl http://localhost:8001/metrics
curl http://localhost:8002/metrics

# Generate some load and check metrics
for i in {1..10}; do
  curl http://localhost:8000/health
done

# Check metrics for latency data
curl http://localhost:8000/metrics | jq '.p95_http_ms'
```

## Rollback Notes
- Remove metrics collection code
- Remove metrics endpoints
- Restore original logging
