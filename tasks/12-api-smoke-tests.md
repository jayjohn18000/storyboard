# Task: API Smoke Tests Implementation

## Goal
Create comprehensive smoke tests for all API endpoints to ensure system functionality and catch regressions.

## Files to Touch
- `tests/test_smoke_api.py` (main smoke tests)
- `tests/conftest.py` (test configuration)
- `tests/fixtures/` (test data fixtures)
- `.github/workflows/ci.yml` (CI integration)

## Constraints
- Use pytest and httpx for testing
- Keep tests deterministic and fast
- Use seeded test data with known IDs
- Test both happy path and error scenarios

## Acceptance Criteria
- All `/health` endpoints return 200
- Basic CRUD operations work for cases, evidence, storyboards
- End-to-end render workflow completes successfully
- Tests pass in CI environment
- Test data is properly isolated

## Out of Scope
- Performance testing
- Load testing
- Security testing

## Test Steps
```bash
# Run smoke tests
pytest tests/test_smoke_api.py -v

# Run specific test categories
pytest tests/test_smoke_api.py::test_health_endpoints -v
pytest tests/test_smoke_api.py::test_evidence_workflow -v
pytest tests/test_smoke_api.py::test_render_workflow -v

# Run with coverage
pytest tests/test_smoke_api.py --cov=services
```

## Rollback Notes
- Remove smoke test files
- Remove CI test integration
- Restore original test configuration
