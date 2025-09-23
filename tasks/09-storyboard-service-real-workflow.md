# Task: Storyboard Service Real Workflow Implementation

## Goal
Replace stub implementations in the storyboard service with real compile workflow and database persistence.

## Files to Touch
- `services/storyboard_service/routers/compile.py`
- `services/api_gateway/routers/storyboard.py`
- `services/shared/models/database_models.py` (storyboard status fields)
- `services/storyboard_service/services/compile_service.py`

## Constraints
- Remove all stub/placeholder implementations
- Use real database operations
- Implement proper status tracking
- Return real compile IDs for downstream processing

## Acceptance Criteria
- `POST /storyboards/{id}/compile` creates real compile jobs
- Storyboard status is properly tracked in database
- Compile jobs return real compile IDs
- List/get endpoints query database instead of returning constants
- Status transitions work correctly (draft → active → completed)

## Out of Scope
- Complex storyboard validation logic
- Timeline reconciliation algorithms
- Render job creation

## Test Steps
```bash
# Create a storyboard
curl -X POST http://localhost:8000/storyboards -d '{"title":"Test Storyboard","case_id":"test-case"}'

# Compile the storyboard
curl -X POST http://localhost:8000/storyboards/{id}/compile

# Check compile status
curl http://localhost:8000/storyboards/{id}

# Verify database persistence
docker-compose exec postgres psql -U legal_sim -d legal_sim -c "SELECT * FROM storyboards;"
```

## Rollback Notes
- Restore stub implementations
- Remove database status tracking
- Restore constant return values
