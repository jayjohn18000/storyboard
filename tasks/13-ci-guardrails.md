# Task: CI Guardrails and Quality Gates

## Goal
Implement CI guardrails to prevent mock data in production, ensure import hygiene, and maintain code quality.

## Files to Touch
- `.github/workflows/ci.yml` (CI pipeline)
- `scripts/check_forbidden_tokens.sh` (mock data scanner)
- `scripts/check_imports.sh` (import hygiene checker)
- `pyproject.toml` (linting configuration)

## Constraints
- Block forbidden tokens (MOCK, dev-user, 127.0.0.1, etc.) outside tests
- Ensure all imports resolve correctly
- Run linting, formatting, and security checks
- Fail CI on quality gate violations

## Acceptance Criteria
- CI fails on mock data in production code
- Import hygiene check passes for all services
- Linting and formatting checks pass
- Security scans complete successfully
- All tests pass in CI environment

## Out of Scope
- Performance benchmarking
- Security penetration testing
- Code coverage requirements

## Test Steps
```bash
# Test forbidden token detection
scripts/check_forbidden_tokens.sh

# Test import hygiene
scripts/check_imports.sh

# Test linting
ruff check services/
black --check services/

# Test security scans
bandit -r services/
safety check

# Run full CI locally
make ci
```

## Rollback Notes
- Remove CI workflow files
- Remove quality check scripts
- Restore original CI configuration
