# Task: Implement Comprehensive Health Endpoints

## Goal
Create fast, non-blocking health check endpoints for all services with dependency status reporting.

## Files to Touch
- `services/api_gateway/routers/health.py`
- `services/evidence_processor/routers/health.py`
- `services/storyboard_service/routers/health.py`
- `services/timeline_compiler/routers/health.py`
- `services/render_service/routers/health.py`

## Constraints
- Health checks must be fast (< 1 second)
- Use short timeouts for dependency checks
- Do not block on slow dependencies
- Return consistent JSON format across all services

## Acceptance Criteria
- All services expose `GET /health` endpoint
- Health responses include dependency status (db, redis, storage, upstreams)
- Health checks return 200 when healthy, 5xx when unhealthy
- Health checks complete within 1 second
- Consistent JSON format: `{status, db, redis, storage, upstreams}`

## Out of Scope
- Health check authentication
- Complex dependency health logic
- Health check caching

## Test Steps
```bash
# Test all health endpoints
curl -f http://localhost:8000/health
curl -f http://localhost:8001/health
curl -f http://localhost:8002/health
curl -f http://localhost:8003/health
curl -f http://localhost:8004/health

# Test with dependencies down
docker-compose stop redis
curl http://localhost:8000/health  # Should return 5xx

# Restart and test again
docker-compose start redis
curl -f http://localhost:8000/health
```

## Rollback Notes
- Remove health router files
- Remove health endpoint registrations
- Restore original service startup without health checks
