# Task: Implement Correlation IDs and Structured Logging

## Goal
Add end-to-end request correlation and structured JSON logging across all services for better debugging and observability.

## Files to Touch
- `services/shared/middleware/correlation.py` (correlation middleware)
- `services/shared/logging.py` (structured logging setup)
- All service main files (add middleware)
- All service routers (use structured logging)

## Constraints
- Generate correlation ID if not present in request
- Propagate correlation ID through all service calls
- Use JSON format for all log entries
- Include correlation ID in all log messages

## Acceptance Criteria
- All requests have correlation IDs
- Correlation IDs are propagated through service calls
- All logs are in structured JSON format
- Log entries include: corr_id, route, method, status, latency_ms, svc
- One request shows correlated entries across all services

## Out of Scope
- Log aggregation setup
- Log retention policies
- Log analysis tools

## Test Steps
```bash
# Test correlation ID generation and propagation
curl http://localhost:8000/health

# Check logs for correlation ID
docker-compose logs api-gateway | jq '.corr_id'
docker-compose logs evidence_processor | jq '.corr_id'

# Test with custom correlation ID
curl -H "X-Correlation-ID: test-correlation-123" http://localhost:8000/evidence

# Verify correlation ID appears in all service logs
docker-compose logs | grep test-correlation-123
```

## Rollback Notes
- Remove correlation middleware
- Restore original logging format
- Remove correlation ID propagation
