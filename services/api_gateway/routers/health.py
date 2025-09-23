"""Health check router for API Gateway."""

import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any

from ...shared.config import config

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint with upstream service validation."""
    
    # Check dependencies with timeouts
    dependencies = {
        "database": "fail",
        "redis": "fail"
    }
    
    upstreams = {
        "evidence": "fail",
        "storyboard": "fail", 
        "timeline": "fail",
        "render": "fail"
    }
    
    # Check database
    try:
        from ...shared.db.session import get_db
        async with get_db() as session:
            await session.execute("SELECT 1")
        dependencies["database"] = "ok"
    except Exception as e:
        logger.warning(f"Database health check failed: {e}")
    
    # Check Redis
    try:
        from ...shared.implementations.event_bus.redis_event_bus import get_event_bus
        event_bus = await get_event_bus()
        await event_bus.ping()
        dependencies["redis"] = "ok"
    except Exception as e:
        logger.warning(f"Redis health check failed: {e}")
    
    # Check upstream services
    try:
        from ...shared.http_client import get_http_client
        http_client = get_http_client()
        
        # Check each upstream service with short timeout
        service_urls = {
            "evidence": config.get_service_url("evidence"),
            "storyboard": config.get_service_url("storyboard"),
            "timeline": config.get_service_url("timeline"),
            "render": config.get_service_url("render"),
        }
        
        for service_name, service_url in service_urls.items():
            try:
                response = await http_client.get(f"{service_url}/health", timeout=2.0)
                if response.status_code == 200:
                    upstreams[service_name] = "ok"
                else:
                    upstreams[service_name] = "fail"
            except Exception as e:
                logger.warning(f"Upstream service {service_name} health check failed: {e}")
                upstreams[service_name] = "fail"
                
    except Exception as e:
        logger.warning(f"Upstream health check failed: {e}")
    
    # Determine overall status
    all_deps_ok = all(status == "ok" for status in dependencies.values())
    all_upstreams_ok = all(status == "ok" for status in upstreams.values())
    
    if all_deps_ok and all_upstreams_ok:
        overall_status = "ok"
    elif all_deps_ok:
        overall_status = "degraded"
    else:
        overall_status = "fail"
    
    return {
        "status": overall_status,
        "service": "api-gateway",
        "time": datetime.utcnow().isoformat() + "Z",
        "dependencies": dependencies,
        "upstreams": upstreams
    }


@router.get("/ready")
async def readiness_check():
    """Readiness check endpoint."""
    # For API Gateway, we're ready if core dependencies are available
    try:
        from ...shared.db.session import get_db
        async with get_db() as session:
            await session.execute("SELECT 1")
        
        from ...shared.implementations.event_bus.redis_event_bus import get_event_bus
        event_bus = await get_event_bus()
        await event_bus.ping()
        
        return {
            "ready": True,
            "service": "api-gateway",
            "time": datetime.utcnow().isoformat() + "Z"
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "ready": False,
                "service": "api-gateway",
                "error": str(e),
                "time": datetime.utcnow().isoformat() + "Z"
            }
        )
