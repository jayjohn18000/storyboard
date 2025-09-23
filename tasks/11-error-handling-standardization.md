# Task: Standardize Error Handling and Response Format

## Goal
Implement consistent error handling across all services with typed HTTP status codes and structured error responses.

## Files to Touch
- `services/shared/errors.py` (error classes and handlers)
- `services/api_gateway/routers/*` (error handling)
- `services/*/routers/*` (error handling)
- `services/shared/middleware/error_handler.py`

## Constraints
- Map validation errors to 400
- Map upstream timeouts to 504
- Map upstream 5xx to 502
- Include correlation ID in all error responses
- Log errors once at the edge

## Acceptance Criteria
- All errors return structured JSON with code, message, corr_id
- HTTP status codes match error types (400, 502, 504, 500)
- Correlation IDs are included in all error responses
- Errors are logged once at the service edge
- No bare except clauses in production code

## Out of Scope
- Error reporting to external services
- Error analytics and dashboards
- Custom error pages

## Test Steps
```bash
# Test validation error (400)
curl -X POST http://localhost:8000/evidence -d '{}'

# Test upstream timeout (504)
# Stop a service and test gateway call
docker-compose stop evidence_processor
curl http://localhost:8000/evidence

# Test upstream error (502)
# Start service with invalid config
curl http://localhost:8000/evidence

# Verify error format
curl http://localhost:8000/evidence 2>/dev/null | jq '.'
```

## Rollback Notes
- Remove error handling middleware
- Restore original error responses
- Remove structured error classes
