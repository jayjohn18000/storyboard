# Task: Fix Service Startup Issues

## Goal
Resolve critical service startup failures preventing the system from running with live data. Currently, services fail to start properly due to import errors, missing dependencies, and configuration issues.

## Files to Touch
- `services/shared/services/export_service.py` (import fixes)
- `services/evidence_processor/pipelines/document_pipeline.py` (OCR handling)
- `services/evidence_processor/pipelines/video_pipeline.py` (OCR/ASR handling)
- `services/evidence_processor/pipelines/audio_pipeline.py` (ASR handling)
- `docker-compose.yml` (timeline-compiler command fix)
- `alembic.ini` (config syntax fix)

## Constraints
- Fix import paths to use relative imports correctly
- Handle optional OCR/ASR services when backends are disabled
- Ensure services can start without crashing
- Maintain backward compatibility

## Acceptance Criteria
- All services start without import errors
- Evidence processor starts with OCR_BACKEND=none and ASR_BACKEND=none
- Timeline compiler uses correct module name
- API Gateway resolves all import dependencies
- Database migrations can run successfully

## Out of Scope
- Performance optimizations
- New features
- UI changes

## Test Steps
```bash
# Test service startup
docker-compose up -d
docker-compose logs api-gateway
docker-compose logs evidence_processor
docker-compose logs timeline-compiler

# Test health endpoints
curl -f http://localhost:8000/health
curl -f http://localhost:8001/health
curl -f http://localhost:8003/health

# Test database migrations
alembic upgrade head
```

## Rollback Notes
- Revert import changes in export_service.py
- Restore original OCR/ASR handling in pipelines
- Revert timeline-compiler command in docker-compose.yml
