"""Render Service main application."""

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
from ..shared.config import config


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize monitoring
monitoring = MonitoringSetup(
    service_name=os.getenv("OTEL_SERVICE_NAME", "render-service"),
    service_version=os.getenv("OTEL_SERVICE_VERSION", "0.1.0")
)

# Initialize metrics collector
metrics = MetricsCollector("render-service")

# Initialize readiness checker
readiness_checker = ReadinessChecker("render-service")

# Global service instances
storage_service = None
render_engine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global storage_service, render_engine
    
    # Startup
    logger.info("Starting Render Service...")
    monitoring.initialize()
    
    # Initialize services
    try:
        # Initialize storage service
        from ..shared.factories.storage_factory import StorageFactory
        env_config = {key: value for key, value in os.environ.items()}
        storage_service = StorageFactory.create_from_env(env_config)
        logger.info("Storage service initialized")
        
        # Initialize render engine
        from ..shared.factories.renderer_factory import RendererFactory
        render_engine = RendererFactory.create_from_env(env_config)
        logger.info("Render engine initialized")
        
        logger.info("Render Service started successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Render Service...")


# Create FastAPI application
app = FastAPI(
    title="Render Service",
    description="Service for managing render jobs and output generation",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add request context middleware
app.add_middleware(RequestContextMiddleware, service_name="render-service")


@app.get("/health")
async def health_check():
    """Health check endpoint with dependency validation."""
    from datetime import datetime
    
    # Check dependencies with timeouts
    dependencies = {
        "database": "fail",
        "redis": "fail",
        "storage": "fail"
    }
    
    # Check database
    try:
        from ..shared.db.session import get_db
        async with get_db() as session:
            await session.execute("SELECT 1")
        dependencies["database"] = "ok"
    except Exception as e:
        logger.warning(f"Database health check failed: {e}")
    
    # Check Redis
    try:
        from ..shared.implementations.event_bus.redis_event_bus import get_event_bus
        event_bus = await get_event_bus()
        await event_bus.ping()
        dependencies["redis"] = "ok"
    except Exception as e:
        logger.warning(f"Redis health check failed: {e}")
    
    # Check storage
    try:
        if storage_service:
            await storage_service.health_check()
            dependencies["storage"] = "ok"
    except Exception as e:
        logger.warning(f"Storage health check failed: {e}")
    
    # Determine overall status
    overall_status = "ok" if all(status == "ok" for status in dependencies.values()) else "degraded"
    
    return {
        "status": overall_status,
        "service": "render-service",
        "time": datetime.utcnow().isoformat() + "Z",
        "dependencies": dependencies,
        "services": {
            "storage_available": storage_service is not None,
            "render_engine_available": render_engine is not None,
        }
    }


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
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
        "message": "Render Service",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.post("/render")
async def create_render_job(request: dict):
    """Create a new render job."""
    try:
        timeline_id = request.get("timeline_id")
        render_config = request.get("render_config", {})
        
        if not timeline_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="timeline_id is required"
            )
        
        # Generate render ID
        render_id = str(uuid.uuid4())
        
        # Store render job in database
        from ..shared.db.session import get_db
        from ..shared.models.database_models import RenderJob
        
        async with get_db() as session:
            # Create render job record
            render_job = RenderJob(
                id=uuid.uuid4(),
                render_id=render_id,
                timeline_id=uuid.UUID(timeline_id),
                status="queued",
                created_at=datetime.utcnow(),
                render_config=render_config,
                progress=0
            )
            
            session.add(render_job)
            await session.commit()
            await session.refresh(render_job)
        
        # Record metrics
        metrics.record_render_job_created("render_job_creation")
        
        # Publish RenderJobCreated event
        try:
            from ..shared.implementations.event_bus.redis_event_bus import get_event_bus
            from ..shared.events.event_factory import EventFactory
            
            event_bus = await get_event_bus()
            event = EventFactory.create_render_job_created(
                render_id=render_id,
                timeline_id=timeline_id,
                render_config=render_config
            )
            await event_bus.publish(event)
            logger.info(f"Published RenderJobCreated event for render {render_id}")
        except Exception as e:
            logger.error(f"Failed to publish RenderJobCreated event: {e}")
            # Don't fail the job creation if event publishing fails
        
        return {
            "status": "queued",
            "render_id": render_id,
            "timeline_id": timeline_id,
            "progress": 0
        }
        
    except Exception as e:
        logger.error(f"Render job creation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Render job creation failed: {str(e)}"
        )


@app.get("/render/{render_id}")
async def get_render_status(render_id: str):
    """Get render job status."""
    try:
        from ..shared.db.session import get_db
        from ..shared.models.database_models import RenderJob
        from sqlalchemy import select
        
        async with get_db() as session:
            result = await session.execute(
                select(RenderJob).where(RenderJob.render_id == render_id)
            )
            render_job = result.scalar_one_or_none()
            
            if not render_job:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Render job not found: {render_id}"
                )
            
            return {
                "render_id": render_job.render_id,
                "timeline_id": str(render_job.timeline_id),
                "status": render_job.status,
                "progress": render_job.progress,
                "created_at": render_job.created_at.isoformat() + "Z",
                "started_at": render_job.started_at.isoformat() + "Z" if render_job.started_at else None,
                "completed_at": render_job.completed_at.isoformat() + "Z" if render_job.completed_at else None,
                "error_message": render_job.error_message,
                "output_path": render_job.output_path,
                "render_config": render_job.render_config
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get render status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get render status: {str(e)}"
        )


@app.get("/render/{render_id}/output")
async def get_render_output(render_id: str):
    """Get render output download URL."""
    try:
        from ..shared.db.session import get_db
        from ..shared.models.database_models import RenderJob
        from sqlalchemy import select
        
        async with get_db() as session:
            result = await session.execute(
                select(RenderJob).where(RenderJob.render_id == render_id)
            )
            render_job = result.scalar_one_or_none()
            
            if not render_job:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Render job not found: {render_id}"
                )
            
            if render_job.status != "completed":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Render job is not completed. Current status: {render_job.status}"
                )
            
            if not render_job.output_path:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Render output not found"
                )
            
            # Get download URL from storage
            try:
                download_url = await storage_service.get_download_url(render_job.output_path)
                return {
                    "render_id": render_id,
                    "download_url": download_url,
                    "output_path": render_job.output_path,
                    "expires_at": datetime.utcnow().isoformat() + "Z"  # TODO: Add actual expiration
                }
            except Exception as storage_error:
                logger.error(f"Failed to get download URL: {storage_error}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to generate download URL"
                )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get render output: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get render output: {str(e)}"
        )


@app.get("/renders")
async def list_render_jobs(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    timeline_id: Optional[str] = None
):
    """List render jobs with optional filtering."""
    try:
        from ..shared.db.session import get_db
        from ..shared.models.database_models import RenderJob
        from sqlalchemy import select
        from uuid import UUID
        
        async with get_db() as session:
            # Build query
            query = select(RenderJob)
            
            if status_filter:
                query = query.where(RenderJob.status == status_filter)
            
            if timeline_id:
                query = query.where(RenderJob.timeline_id == UUID(timeline_id))
            
            # Apply pagination
            query = query.offset(skip).limit(limit)
            
            result = await session.execute(query)
            render_jobs = result.scalars().all()
            
            # Convert to response format
            render_data = []
            for render_job in render_jobs:
                render_data.append({
                    "render_id": render_job.render_id,
                    "timeline_id": str(render_job.timeline_id),
                    "status": render_job.status,
                    "progress": render_job.progress,
                    "created_at": render_job.created_at.isoformat() + "Z",
                    "completed_at": render_job.completed_at.isoformat() + "Z" if render_job.completed_at else None,
                    "output_path": render_job.output_path
                })
            
            return {
                "renders": render_data,
                "total_count": len(render_data),
                "skip": skip,
                "limit": limit
            }
        
    except Exception as e:
        logger.error(f"Failed to list render jobs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list render jobs: {str(e)}"
        )


@app.get("/metrics")
async def get_metrics():
    """Get render service metrics."""
    return {
        "render_queue_depth": 0,  # TODO: Implement actual queue depth
        "p95_render_ms": 0,  # TODO: Implement actual latency metrics
        "error_rate": 0.0,  # TODO: Implement actual error rate
        "active_jobs": 0,  # TODO: Implement actual active job count
        "completed_jobs": 0,  # TODO: Implement actual completed job count
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Global HTTP exception handler."""
    metrics.record_error("http_exception", "render-service")
    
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
    metrics.record_error("unhandled_exception", "render-service")
    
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
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8004")),
        workers=int(os.getenv("API_WORKERS", "1")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )
