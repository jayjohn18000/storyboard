# Task: Docker Container Optimization and Service Dependencies

## Goal
Optimize Docker containers for better startup reliability, proper service dependencies, and resource efficiency.

## Files to Touch
- `infrastructure/docker/services/*.Dockerfile` (optimize builds)
- `docker-compose.yml` (service dependencies)
- `services/*/requirements.txt` (dependency management)
- `.dockerignore` (optimize build context)

## Constraints
- Ensure proper service startup order
- Optimize container image sizes
- Use multi-stage builds where appropriate
- Implement proper health checks

## Acceptance Criteria
- All services start in correct order
- Container images are optimized for size
- Health checks work reliably
- Services wait for dependencies before starting
- Build times are reasonable

## Out of Scope
- Kubernetes deployment
- Container orchestration
- Advanced monitoring

## Test Steps
```bash
# Test service startup order
docker-compose up -d
docker-compose ps

# Test health checks
docker-compose exec api-gateway curl http://localhost:8000/health

# Test dependency waiting
docker-compose down
docker-compose up api-gateway  # Should wait for dependencies

# Check container sizes
docker images | grep storyboard
```

## Rollback Notes
- Restore original Dockerfiles
- Remove service dependencies
- Restore original docker-compose configuration
