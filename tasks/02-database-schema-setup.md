# Task: Database Schema Setup and Migrations

## Goal
Establish a working database schema with proper migrations and seed data to support live data operations instead of mock data.

## Files to Touch
- `alembic/versions/` (new migration files)
- `scripts/seed_dev.py` (create if missing)
- `services/shared/models/database_models.py` (verify models)
- `alembic/env.py` (fix async migration issues)

## Constraints
- Use Alembic for all schema changes
- Ensure migrations are reversible
- Support both development and production environments
- Include proper foreign key relationships

## Acceptance Criteria
- `alembic upgrade head` runs successfully
- Database tables are created with proper structure
- Seed script creates test data for development
- All services can connect to database
- Migration rollback works correctly

## Out of Scope
- Complex data transformations
- Performance tuning
- Backup/restore procedures

## Test Steps
```bash
# Run migrations
alembic upgrade head

# Verify tables exist
docker-compose exec postgres psql -U legal_sim -d legal_sim -c "\dt"

# Run seed script
python scripts/seed_dev.py

# Test service database connections
curl -f http://localhost:8000/health
curl -f http://localhost:8002/health
```

## Rollback Notes
- Run `alembic downgrade -1` to rollback last migration
- Drop and recreate database if needed
- Restore from backup if available
