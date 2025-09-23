# Task: Render Service Queue and Status Management

## Goal
Implement a pollable render lifecycle with job queuing, status tracking, and output management without blocking requests.

## Files to Touch
- `services/render_service/routers/renders.py`
- `services/api_gateway/routers/renders.py`
- `services/render_service/services/render_queue.py`
- `services/render_service/workers/render_worker.py`

## Constraints
- Non-blocking render job creation
- Proper status transitions (queued → running → completed/failed)
- Timeout and retry limits for render jobs
- Use correlation IDs for job tracking

## Acceptance Criteria
- `POST /renders` creates queued jobs with correlation ID
- `GET /renders/{id}` shows current status
- Completed renders provide output URL or download path
- Render jobs timeout after reasonable duration
- Status transitions are properly tracked in database

## Out of Scope
- Complex rendering algorithms
- GPU resource management
- Render job prioritization

## Test Steps
```bash
# Create a render job
curl -X POST http://localhost:8000/renders -d '{"storyboard_id":"test-storyboard"}'

# Check render status
curl http://localhost:8000/renders/{render_id}

# Poll until completion
while true; do
  curl http://localhost:8000/renders/{render_id}
  sleep 5
done

# Verify output URL when completed
curl http://localhost:8000/renders/{render_id} | jq '.output_url'
```

## Rollback Notes
- Remove render queue implementation
- Restore blocking render operations
- Remove status tracking
