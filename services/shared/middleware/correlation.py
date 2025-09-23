"""Correlation ID middleware for request tracing."""

import uuid
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from contextvars import ContextVar

logger = logging.getLogger(__name__)

# Context variable to store correlation ID
correlation_id_var: ContextVar[str] = ContextVar("correlation_id")


class CorrelationMiddleware(BaseHTTPMiddleware):
    """Middleware to inject and propagate correlation IDs."""
    
    def __init__(self, app, header_name: str = "X-Correlation-ID"):
        super().__init__(app)
        self.header_name = header_name
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and inject correlation ID."""
        # Get correlation ID from header or generate new one
        correlation_id = request.headers.get(self.header_name)
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        
        # Set correlation ID in context
        correlation_id_var.set(correlation_id)
        
        # Add correlation ID to request state for logging
        request.state.correlation_id = correlation_id
        
        # Process request
        response = await call_next(request)
        
        # Add correlation ID to response headers
        response.headers[self.header_name] = correlation_id
        
        return response


def get_correlation_id() -> str:
    """Get current correlation ID from context."""
    return correlation_id_var.get("")


def set_correlation_id(correlation_id: str) -> None:
    """Set correlation ID in context."""
    correlation_id_var.set(correlation_id)
