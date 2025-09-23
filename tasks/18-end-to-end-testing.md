# Task: End-to-End Testing and Validation

## Goal
Create comprehensive end-to-end tests that validate the complete workflow from evidence upload to render completion.

## Files to Touch
- `tests/e2e/test_complete_workflow.py` (main E2E tests)
- `tests/e2e/fixtures/` (test data and files)
- `tests/e2e/helpers/` (test utilities)
- `scripts/run_e2e_tests.sh` (test runner)

## Constraints
- Test complete user workflows
- Use real data and files
- Verify data persistence across services
- Test error scenarios and recovery

## Acceptance Criteria
- Complete workflow from evidence upload to render works
- All services integrate correctly
- Data persists across service boundaries
- Error scenarios are handled gracefully
- Tests run reliably in CI

## Out of Scope
- Performance testing
- Load testing
- Security testing

## Test Steps
```bash
# Run E2E tests
pytest tests/e2e/ -v

# Run specific workflow tests
pytest tests/e2e/test_complete_workflow.py::test_evidence_to_render -v

# Run with test data
pytest tests/e2e/ --test-data=fixtures/sample_case/

# Run in CI mode
scripts/run_e2e_tests.sh --ci
```

## Rollback Notes
- Remove E2E test files
- Remove test utilities
- Restore original test configuration
