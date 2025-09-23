"""Render Orchestrator Service main application."""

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
    service_name=os.getenv("OTEL_SERVICE_NAME", "render-orchestrator"),
    service_version=os.getenv("OTEL_SERVICE_VERSION", "0.1.0")
)

# Initialize metrics collector
metrics = MetricsCollector("render-orchestrator")

# Initialize readiness checker
readiness_checker = ReadinessChecker("render-orchestrator")

# Global service instances
storage_service = None
render_engine = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global storage_service, render_engine
    
    # Startup
    logger.info("Starting Render Orchestrator Service...")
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
        
        logger.info("Render Orchestrator Service started successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Render Orchestrator Service...")


# Create FastAPI application
app = FastAPI(
    title="Render Orchestrator Service",
    description="Service for orchestrating 3D scene rendering with Blender",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add correlation middleware (should be first to capture all requests)
app.add_middleware(CorrelationMiddleware)

# Add request context middleware
app.add_middleware(RequestContextMiddleware, service_name="render-orchestrator")


@app.get("/health")
async def health_check():
    """Health check endpoint with dependency validation."""
    from datetime import datetime
    
    # Check dependencies with timeouts
    dependencies = {
        "database": "fail",
        "redis": "fail",
        "storage": "fail",
        "blender": "fail"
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
    
    # Check Blender availability
    try:
        if render_engine:
            # Try to validate a simple scene
            test_scene = {"type": "test", "data": {}}
            is_valid = await render_engine.validate_scene(test_scene)
            dependencies["blender"] = "ok" if is_valid else "degraded"
    except Exception as e:
        logger.warning(f"Blender health check failed: {e}")
    
    # Determine overall status
    overall_status = "ok" if all(status == "ok" for status in dependencies.values()) else "degraded"
    
    return {
        "status": overall_status,
        "service": "render-orchestrator",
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
        "message": "Render Orchestrator Service",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.post("/render/scene")
async def render_scene(request: dict):
    """Render a 3D scene using Blender."""
    try:
        scene_data = request.get("scene_data")
        render_config = request.get("render_config", {})
        profile = request.get("profile", "neutral")
        
        if not scene_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="scene_data is required"
            )
        
        # Generate render ID
        render_id = str(uuid.uuid4())
        
        # Validate scene data
        if not await render_engine.validate_scene(scene_data):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid scene data"
            )
        
        # Start rendering
        logger.info(f"Starting render job {render_id} with profile {profile}")
        
        # Record metrics
        metrics.record_render_job_created("scene_render_creation")
        
        # Publish RenderJobStarted event
        try:
            from ..shared.implementations.event_bus.redis_event_bus import get_event_bus
            from ..shared.events.event_factory import EventFactory
            
            event_bus = await get_event_bus()
            event = EventFactory.create_render_job_started(
                render_id=render_id,
                scene_data=scene_data,
                render_config=render_config,
                profile=profile
            )
            await event_bus.publish(event)
            logger.info(f"Published RenderJobStarted event for render {render_id}")
        except Exception as e:
            logger.error(f"Failed to publish RenderJobStarted event: {e}")
            # Don't fail the render if event publishing fails
        
        return {
            "status": "rendering",
            "render_id": render_id,
            "profile": profile,
            "progress": 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Scene render failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Scene render failed: {str(e)}"
        )


@app.get("/render/{render_id}/status")
async def get_render_status(render_id: str):
    """Get render job status."""
    try:
        # For now, return a mock status
        # In a real implementation, this would check the actual render progress
        return {
            "render_id": render_id,
            "status": "rendering",
            "progress": 50,  # Mock progress
            "estimated_completion": datetime.utcnow().isoformat() + "Z",
            "profile": "neutral"
        }
        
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
        # Mock implementation - in real implementation, this would return actual output
        return {
            "render_id": render_id,
            "download_url": f"/downloads/{render_id}/output.mp4",
            "output_path": f"renders/{render_id}/output.mp4",
            "expires_at": datetime.utcnow().isoformat() + "Z"
        }
        
    except Exception as e:
        logger.error(f"Failed to get render output: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get render output: {str(e)}"
        )


@app.get("/profiles")
async def list_render_profiles():
    """List available render profiles."""
    return {
        "profiles": [
            {
                "name": "neutral",
                "description": "Court-appropriate render settings with flat lighting and neutral colors",
                "allowed_modes": ["DEMONSTRATIVE", "SANDBOX"]
            },
            {
                "name": "cinematic",
                "description": "Enhanced render settings with dynamic lighting and camera movements",
                "allowed_modes": ["SANDBOX"]
            }
        ]
    }


@app.get("/metrics")
async def get_metrics():
    """Get render orchestrator metrics."""
    return {
        "render_queue_depth": 0,  # TODO: Implement actual queue depth
        "p95_render_ms": 0,  # TODO: Implement actual latency metrics
        "error_rate": 0.0,  # TODO: Implement actual error rate
        "active_jobs": 0,  # TODO: Implement actual active job count
        "completed_jobs": 0,  # TODO: Implement actual completed job count
        "determinism_success_rate": 1.0,  # TODO: Implement actual determinism metrics
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Global HTTP exception handler."""
    metrics.record_error("http_exception", "render-orchestrator")
    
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
    metrics.record_error("unhandled_exception", "render-orchestrator")
    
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
        port=int(os.getenv("API_PORT", "8005")),
        workers=int(os.getenv("API_WORKERS", "1")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )
