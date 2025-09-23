"""Health check router for API Gateway."""

import logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any

from ...shared.config import config
from ...shared.health import HealthChecker, HealthStatus
from ...shared.db.session import health_check as db_health_check
from ...shared.implementations.event_bus.redis_event_bus import get_event_bus
from ...shared.http_client import get_http_client

logger = logging.getLogger(__name__)

router = APIRouter()

# Global health checker instance
health_checker = HealthChecker("api-gateway")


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


async def check_evidence_service() -> bool:
    """Check evidence service connectivity."""
    try:
        http_client = get_http_client()
        response = await http_client.get(f"{config.service.evidence_service_url}/health", timeout=2.0)
        return response.get("status") == "ok"
    except Exception:
        return False


async def check_storyboard_service() -> bool:
    """Check storyboard service connectivity."""
    try:
        http_client = get_http_client()
        response = await http_client.get(f"{config.service.storyboard_service_url}/health", timeout=2.0)
        return response.get("status") == "ok"
    except Exception:
        return False


async def check_timeline_service() -> bool:
    """Check timeline service connectivity."""
    try:
        http_client = get_http_client()
        response = await http_client.get(f"{config.service.timeline_service_url}/health", timeout=2.0)
        return response.get("status") == "ok"
    except Exception:
        return False


async def check_render_service() -> bool:
    """Check render service connectivity."""
    try:
        http_client = get_http_client()
        response = await http_client.get(f"{config.service.render_service_url}/health", timeout=2.0)
        return response.get("status") == "ok"
    except Exception:
        return False


# Initialize health checker
health_checker.add_dependency_checker("database", check_database)
health_checker.add_dependency_checker("redis", check_redis)
health_checker.add_upstream_checker("evidence", check_evidence_service)
health_checker.add_upstream_checker("storyboard", check_storyboard_service)
health_checker.add_upstream_checker("timeline", check_timeline_service)
health_checker.add_upstream_checker("render", check_render_service)


@router.on_event("startup")
async def start_health_monitoring():
    """Start background health monitoring."""
    await health_checker.start_background_monitoring()


@router.on_event("shutdown")
async def stop_health_monitoring():
    """Stop background health monitoring."""
    await health_checker.stop_background_monitoring()


@router.get("/health")
async def health_check():
    """Liveness check - always returns OK if service is running."""
    return health_checker.get_liveness()


@router.get("/ready")
async def readiness_check():
    """Readiness check - includes all dependencies and upstreams."""
    readiness = health_checker.get_readiness()
    
    # Return appropriate HTTP status based on readiness
    if readiness["status"] == HealthStatus.FAIL:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=readiness
        )
    
    return readiness
