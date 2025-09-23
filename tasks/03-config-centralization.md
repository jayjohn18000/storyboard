# Task: Config Centralization and Environment Management

## Goal
Implement centralized configuration management with environment-driven settings and fail-fast validation for non-development environments.

## Files to Touch
- `services/shared/config.py` (centralize config loading)
- `.env.example` (canonical environment template)
- `services/api_gateway/__init__.py` (startup config logging)
- All service main files (use centralized config)

## Constraints
- No hardcoded URLs or secrets in code
- Fail fast on missing required environment variables in non-dev
- Mask secrets in startup logs
- Support development, staging, and production environments

## Acceptance Criteria
- All service URLs loaded from environment variables
- Non-development environments fail fast on missing required config
- Startup logs show effective configuration (secrets masked)
- `.env.example` documents all required keys
- Services use centralized config instead of direct os.environ

## Out of Scope
- Secret management systems (Vault, etc.)
- Dynamic configuration updates
- Configuration validation UI

## Test Steps
```bash
# Test with missing required env (should fail)
APP_ENV=production docker-compose up api-gateway

# Test with complete config (should start)
docker-compose up -d

# Verify config logging
docker-compose logs api-gateway | grep -i config

# Test service URL resolution
curl -f http://localhost:8000/health
```

## Rollback Notes
- Revert to direct os.environ usage in services
- Remove config validation logic
- Restore hardcoded URLs if any were removed
