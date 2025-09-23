# Task: <concise title>

## Goal
<What outcome do we need? Why?>

## Files to Touch
- <path/to/file1>
- <path/to/file2>

## Constraints
- Env-driven config only (no literals)
- Use shared HTTP client; propagate X-Correlation-ID
- Health endpoints: fast, short timeouts, no sleeps
- No global try/except; typed errors only (400, 502, 504 with corr_id)
- Keep PR ≤300 LOC

## Acceptance Criteria
- <observable success #1>
- <observable success #2>

## Out of Scope
- <things explicitly not to change>

## Test Steps
```bash
# commands the reviewer can run
make up
curl -f http://localhost:8000/health
pytest -q tests/test_smoke_api.py -k "<relevant>"
```

## Rollback Notes
<how to revert safely; migrations/config to revert if needed>
