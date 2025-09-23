# Task: Implement Shared HTTP Client with Resilience

## Goal
Create a standardized HTTP client for inter-service communication with timeouts, retries, backoff, and correlation ID propagation.

## Files to Touch
- `services/shared/http_client.py` (create shared client)
- `services/api_gateway/services/*` (replace ad-hoc requests)
- All service-to-service communication code

## Constraints
- Use exponential backoff for retries
- Propagate X-Correlation-ID headers
- Standardize error handling and logging
- Support configurable timeouts and retry counts

## Acceptance Criteria
- All inter-service calls use the shared HTTP client
- Correlation IDs are properly propagated
- Failed requests are retried with exponential backoff
- Error responses include correlation ID and structured error details
- Logs include upstream status and latency information

## Out of Scope
- Circuit breaker implementation
- Request/response caching
- Load balancing

## Test Steps
```bash
# Test correlation ID propagation
curl -H "X-Correlation-ID: test-123" http://localhost:8000/evidence

# Check logs for correlation ID
docker-compose logs api-gateway | grep test-123
docker-compose logs evidence_processor | grep test-123

# Test retry behavior (stop a service temporarily)
docker-compose stop evidence_processor
curl http://localhost:8000/evidence  # Should retry and eventually fail gracefully
docker-compose start evidence_processor
```

## Rollback Notes
- Remove shared HTTP client
- Restore direct requests library usage
- Remove correlation ID propagation
