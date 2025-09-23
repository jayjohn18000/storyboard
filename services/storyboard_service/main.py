"""Storyboard Service main application."""

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse
import uvicorn
import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from ..shared.utils.monitoring import MonitoringSetup, MetricsCollector, ReadinessChecker
from ..shared.middleware.request_context import RequestContextMiddleware
from ..shared.middleware.correlation import CorrelationMiddleware
from ..shared.config import config


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize monitoring
monitoring = MonitoringSetup(
    service_name=os.getenv("OTEL_SERVICE_NAME", "storyboard-service"),
    service_version=os.getenv("OTEL_SERVICE_VERSION", "0.1.0")
)

# Initialize metrics collector
metrics = MetricsCollector("storyboard-service")

# Initialize readiness checker
readiness_checker = ReadinessChecker("storyboard-service")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Storyboard Service...")
    monitoring.initialize()
    logger.info("Storyboard Service started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Storyboard Service...")


# Create FastAPI application
app = FastAPI(
    title="Storyboard Service",
    description="Service for managing storyboards and compilation",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add correlation middleware (should be first to capture all requests)
app.add_middleware(CorrelationMiddleware)

# Add request context middleware
app.add_middleware(RequestContextMiddleware, service_name="storyboard-service")


# Health monitoring setup
from ..shared.health import HealthChecker, HealthStatus
from ..shared.db.session import health_check as db_health_check
from ..shared.implementations.event_bus.redis_event_bus import get_event_bus

# Global health checker instance
health_checker = HealthChecker("storyboard-service")


async def check_database() -> bool:
    """Check database connectivity."""
    try:
        return await db_health_check()
    except Exception:
        return False


async def check_redis() -> bool:
    """Check Redis connectivity."""
    try:
        event_bus = await get_event_bus()
        await event_bus.ping()
        return True
    except Exception:
        return False


# Initialize health checker
health_checker.add_dependency_checker("database", check_database)
health_checker.add_dependency_checker("redis", check_redis)


@app.on_event("startup")
async def start_health_monitoring():
    """Start background health monitoring."""
    await health_checker.start_background_monitoring()


@app.on_event("shutdown")
async def stop_health_monitoring():
    """Stop background health monitoring."""
    await health_checker.stop_background_monitoring()


@app.get("/health")
async def health_check():
    """Liveness check - always returns OK if service is running."""
    return health_checker.get_liveness()


@app.get("/ready")
async def readiness_check():
    """Readiness check - includes all dependencies."""
    from fastapi import HTTPException, status
    
    readiness = health_checker.get_readiness()
    
    # Return appropriate HTTP status based on readiness
    if readiness["status"] == HealthStatus.FAIL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=readiness
        )
    
    return readiness


# Legacy endpoint for backward compatibility
@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check for backward compatibility."""
    from datetime import datetime
    
    readiness = health_checker.get_readiness()
    
    return {
        "status": readiness["status"],
        "service": "storyboard-service",
        "time": datetime.utcnow().isoformat() + "Z",
        "dependencies": readiness["dependencies"],
    }


@app.get("/legacy/ready")
async def legacy_readiness_check():
    """Legacy readiness check endpoint."""
    readiness_status = await readiness_checker.is_ready()
    
    if not readiness_status["ready"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=readiness_status
        )
    
    return readiness_status


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Storyboard Service",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.post("/compile")
async def compile_storyboard(request: dict):
    """Compile storyboard into timeline."""
    try:
        storyboard_id = request.get("storyboard_id")
        storyboard_data = request.get("storyboard_data")
        
        if not storyboard_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="storyboard_id is required"
            )
        
        if not storyboard_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="storyboard_data is required"
            )
        
        # Generate compile ID
        compile_id = str(uuid.uuid4())
        
        # Store compilation request in database
        from ..shared.db.session import get_db
        from ..shared.repositories.storyboard import StoryboardRepository
        from ..shared.models.database_models import StoryboardCompilation
        
        async with get_db() as session:
            storyboard_repo = StoryboardRepository(session)
            
            # Create compilation record
            compilation = StoryboardCompilation(
                id=uuid.uuid4(),
                storyboard_id=uuid.UUID(storyboard_id),
                compile_id=compile_id,
                status="queued",
                created_at=datetime.utcnow(),
                storyboard_data=storyboard_data
            )
            
            session.add(compilation)
            await session.commit()
            await session.refresh(compilation)
        
        # Record metrics
        metrics.record_storyboard_compiled("storyboard_compilation")
        
        # Publish StoryboardCompilationRequested event
        try:
            from ..shared.implementations.event_bus.redis_event_bus import get_event_bus
            from ..shared.events.event_factory import EventFactory
            
            event_bus = await get_event_bus()
            event = EventFactory.create_storyboard_compilation_requested(
                storyboard_id=storyboard_id,
                compile_id=compile_id,
                storyboard_data=storyboard_data
            )
            await event_bus.publish(event)
            logger.info(f"Published StoryboardCompilationRequested event for compile {compile_id}")
        except Exception as e:
            logger.error(f"Failed to publish StoryboardCompilationRequested event: {e}")
            # Don't fail the compilation if event publishing fails
        
        return {
            "status": "queued",
            "compile_id": compile_id,
            "storyboard_id": storyboard_id,
        }
        
    except Exception as e:
        logger.error(f"Storyboard compilation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Storyboard compilation failed: {str(e)}"
        )


@app.get("/compile/{compile_id}")
async def get_compilation_status(compile_id: str):
    """Get compilation status."""
    try:
        from ..shared.db.session import get_db
        from ..shared.repositories.storyboard import StoryboardRepository
        from sqlalchemy import select
        from ..shared.models.database_models import StoryboardCompilation
        
        async with get_db() as session:
            result = await session.execute(
                select(StoryboardCompilation).where(StoryboardCompilation.compile_id == compile_id)
            )
            compilation = result.scalar_one_or_none()
            
            if not compilation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Compilation not found: {compile_id}"
                )
            
            return {
                "compile_id": compilation.compile_id,
                "storyboard_id": str(compilation.storyboard_id),
                "status": compilation.status,
                "created_at": compilation.created_at.isoformat() + "Z",
                "completed_at": compilation.completed_at.isoformat() + "Z" if compilation.completed_at else None,
                "error_message": compilation.error_message,
                "timeline_id": compilation.timeline_id
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get compilation status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get compilation status: {str(e)}"
        )


@app.get("/storyboards")
async def list_storyboards(
    skip: int = 0,
    limit: int = 100,
    case_id: Optional[str] = None,
    status_filter: Optional[str] = None
):
    """List storyboards with optional filtering."""
    try:
        from ..shared.db.session import get_db
        from ..shared.repositories.storyboard import StoryboardRepository
        from uuid import UUID
        
        async with get_db() as session:
            storyboard_repo = StoryboardRepository(session)
            
            # Build filters
            filters = {}
            if case_id:
                filters["case_id"] = UUID(case_id)
            if status_filter:
                filters["status"] = status_filter
            
            # Get storyboards from database
            storyboards = await storyboard_repo.get_multi(
                skip=skip,
                limit=limit,
                **filters
            )
            
            # Convert to response format
            storyboard_data = []
            for storyboard in storyboards:
                storyboard_data.append({
                    "storyboard_id": str(storyboard.id),
                    "case_id": str(storyboard.case_id),
                    "title": storyboard.title,
                    "status": storyboard.status,
                    "created_at": storyboard.created_at.isoformat() + "Z",
                    "updated_at": storyboard.updated_at.isoformat() + "Z",
                    "created_by": str(storyboard.created_by)
                })
            
            return {
                "storyboards": storyboard_data,
                "total_count": len(storyboard_data),
                "skip": skip,
                "limit": limit
            }
        
    except Exception as e:
        logger.error(f"Failed to list storyboards: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list storyboards: {str(e)}"
        )


@app.get("/storyboards/{storyboard_id}")
async def get_storyboard(storyboard_id: str):
    """Get storyboard by ID."""
    try:
        from ..shared.db.session import get_db
        from ..shared.repositories.storyboard import StoryboardRepository
        from uuid import UUID
        
        async with get_db() as session:
            storyboard_repo = StoryboardRepository(session)
            
            # Get storyboard from database
            storyboard = await storyboard_repo.get_with_relationships(UUID(storyboard_id))
            
            if not storyboard:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Storyboard not found: {storyboard_id}"
                )
            
            return {
                "storyboard_id": str(storyboard.id),
                "case_id": str(storyboard.case_id),
                "title": storyboard.title,
                "description": storyboard.description,
                "status": storyboard.status,
                "storyboard_data": storyboard.storyboard_data,
                "created_at": storyboard.created_at.isoformat() + "Z",
                "updated_at": storyboard.updated_at.isoformat() + "Z",
                "created_by": str(storyboard.created_by)
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get storyboard {storyboard_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Storyboard not found: {storyboard_id}"
        )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Global HTTP exception handler."""
    metrics.record_error("http_exception", "storyboard-service")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "path": str(request.url),
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    metrics.record_error("unhandled_exception", "storyboard-service")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "status_code": 500,
            "path": str(request.url),
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "services.storyboard_service.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8002")),
        workers=int(os.getenv("API_WORKERS", "1")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )
