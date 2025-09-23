# Task: Evidence Service Real Data Implementation

## Goal
Replace mock data and placeholder implementations in the evidence service with real file upload, processing, and storage functionality.

## Files to Touch
- `services/evidence_processor/routers/upload.py`
- `services/api_gateway/routers/evidence.py`
- `services/shared/storage/factory.py`
- `services/shared/storage/backends/` (implement backends)

## Constraints
- Remove all MOCK/placeholder code from production paths
- Use storage factory for file operations
- Implement proper file validation (MIME type, size limits)
- Return real evidence IDs from database

## Acceptance Criteria
- `POST /evidence` accepts real file uploads
- Files are stored using the configured storage backend
- Evidence metadata is persisted to database
- Real evidence IDs are returned (not mock UUIDs)
- File validation works correctly
- No MOCK data in production code paths

## Out of Scope
- Advanced file processing (OCR, ASR)
- File format conversion
- Virus scanning

## Test Steps
```bash
# Test file upload
curl -X POST -F "file=@test.pdf" http://localhost:8000/evidence

# Verify file storage
ls -la ./data/minio/  # or check MinIO console

# Test database persistence
docker-compose exec postgres psql -U legal_sim -d legal_sim -c "SELECT * FROM evidence;"

# Test file retrieval
curl http://localhost:8000/evidence/{evidence_id}
```

## Rollback Notes
- Restore mock implementations
- Remove storage factory usage
- Restore placeholder evidence IDs
