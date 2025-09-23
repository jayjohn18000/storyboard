# Task: Storage Backend Factory Implementation

## Goal
Implement pluggable storage backends (local, MinIO, S3) with a factory pattern to support different storage environments.

## Files to Touch
- `services/shared/storage/factory.py` (storage factory)
- `services/shared/storage/backends/local.py`
- `services/shared/storage/backends/minio.py`
- `services/shared/storage/backends/s3.py`
- `.env.example` (add storage configuration)

## Constraints
- Support local, MinIO, and S3 backends
- Use environment variables for configuration
- Implement consistent interface across backends
- Validate required configuration on startup

## Acceptance Criteria
- Storage backend selected from environment variable
- All backends implement consistent interface (put_file, get_url, delete)
- Required configuration validated on startup
- Files can be uploaded and retrieved from configured backend
- Download URLs work correctly (time-limited for cloud backends)

## Out of Scope
- File versioning
- File encryption at rest
- Cross-region replication

## Test Steps
```bash
# Test with local storage
STORAGE_BACKEND=local docker-compose up -d

# Test with MinIO storage
STORAGE_BACKEND=minio docker-compose up -d

# Test file operations
curl -X POST -F "file=@test.pdf" http://localhost:8000/evidence
curl http://localhost:8000/evidence/{evidence_id}/download

# Verify backend-specific behavior
# Local: files in local directory
# MinIO: files in MinIO bucket
```

## Rollback Notes
- Remove storage factory
- Restore direct filesystem operations
- Remove backend-specific implementations
