"""API Gateway main application."""

import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from .routers import cases, evidence, storyboards, renders, export, health, auth
from .middleware import auth as auth_middleware, mode_enforcer, audit
from ..shared.policy.middleware import PolicyMiddleware
from ..shared.utils.monitoring import MonitoringSetup, MetricsCollector, ReadinessChecker
from ..shared.middleware.request_context import RequestContextMiddleware
from ..shared.middleware.correlation import CorrelationMiddleware
from ..shared.config import config
from ..shared.logging import setup_structured_logging


# Configure structured logging
logger = setup_structured_logging("api-gateway", log_level=os.getenv("LOG_LEVEL", "INFO"))

# Initialize monitoring
monitoring = MonitoringSetup(
    service_name=os.getenv("OTEL_SERVICE_NAME", "api-gateway"),
    service_version=os.getenv("OTEL_SERVICE_VERSION", "0.1.0")
)

# Initialize metrics collector
metrics = MetricsCollector("api-gateway")

# Initialize readiness checker
readiness_checker = ReadinessChecker("api-gateway")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting API Gateway...")
    
    # Log effective configuration (masks secrets)
    effective_config = config.get_effective_config()
    logger.info("Effective configuration loaded:")
    logger.info(f"  App: {effective_config['app']}")
    logger.info(f"  Services: {effective_config['services']}")
    logger.info(f"  Storage: {effective_config['storage']}")
    logger.info(f"  Database: {effective_config['database']}")
    logger.info(f"  Redis: {effective_config['redis']}")
    logger.info(f"  Monitoring: {effective_config['monitoring']}")
    
    monitoring.initialize()
    logger.info("API Gateway started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down API Gateway...")


# Create FastAPI application
app = FastAPI(
    title="Legal Simulation Platform API",
    description="API Gateway for Legal Simulation Platform",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add trusted host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]  # Configure appropriately for production
)

# Add correlation middleware (should be first to capture all requests)
app.add_middleware(CorrelationMiddleware)

# Add request context middleware
app.add_middleware(RequestContextMiddleware, service_name="api-gateway")

# Add custom middleware
# app.add_middleware(auth.AuthMiddleware)  # Temporarily disabled for development
# app.add_middleware(PolicyMiddleware)  # Temporarily disabled for development
# app.add_middleware(mode_enforcer.ModeEnforcerMiddleware)  # Temporarily disabled for development
# app.add_middleware(audit.AuditMiddleware)  # Temporarily disabled for development

# Add mock authentication middleware for development
from .middleware import mock_auth
app.add_middleware(mock_auth.MockAuthMiddleware)

# Include routers
app.include_router(health.router, tags=["health"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
app.include_router(cases.router, prefix="/api/v1/cases", tags=["cases"])
app.include_router(evidence.router, prefix="/api/v1/evidence", tags=["evidence"])
app.include_router(storyboards.router, prefix="/api/v1/storyboards", tags=["storyboards"])
app.include_router(renders.router, prefix="/api/v1/renders", tags=["renders"])
app.include_router(export.router, prefix="/api/v1/export", tags=["export"])




@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Legal Simulation Platform API Gateway",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Global HTTP exception handler."""
    metrics.record_error("http_exception", "api-gateway")
    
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
    metrics.record_error("unhandled_exception", "api-gateway")
    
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
        "services.api_gateway.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8000")),
        workers=int(os.getenv("API_WORKERS", "1")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )
