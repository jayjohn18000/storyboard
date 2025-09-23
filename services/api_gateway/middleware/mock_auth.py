"""Mock authentication for development purposes.

This module provides fake authentication that bypasses real login
while keeping the API structure intact.
"""

import os
from typing import Optional
from fastapi import Request, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class MockAuthMiddleware(BaseHTTPMiddleware):
    """Mock authentication middleware for development."""
    
    def __init__(self, app):
        super().__init__(app)
        self.excluded_paths = {
            "/health",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/",
        }
    
    async def dispatch(self, request: Request, call_next):
        """Process request through mock authentication middleware."""
        # Skip authentication for excluded paths
        if request.url.path in self.excluded_paths:
            return await call_next(request)
        
        # Add mock user info to request state
        request.state.user_id = "550e8400-e29b-41d4-a716-446655440000"  # Valid UUID format
        request.state.user_roles = ["admin"]
        request.state.user_permissions = ["*"]  # All permissions
        request.state.user_email = "jaylen.johnson@gmail.com"
        request.state.user_name = "Jaylen Johnson"
        
        # Add mode enforcement state
        request.state.current_mode = "demonstrative"  # Default mode
        request.state.sandbox_features = ["evidence_upload", "case_creation", "storyboard_editing"]
        
        # Continue to next middleware/handler
        response = await call_next(request)
        return response


# Mock authentication dependency functions
def get_current_user(request: Request) -> str:
    """Get current user from request state (mock)."""
    if hasattr(request.state, "user_id"):
        return request.state.user_id
    # Fallback for development
    return "550e8400-e29b-41d4-a716-446655440000"


def get_user_roles(request: Request) -> list:
    """Get user roles from request state (mock)."""
    if hasattr(request.state, "user_roles"):
        return request.state.user_roles
    return ["admin"]


def get_user_permissions(request: Request) -> list:
    """Get user permissions from request state (mock)."""
    if hasattr(request.state, "user_permissions"):
        return request.state.user_permissions
    return ["*"]


def get_user_email(request: Request) -> str:
    """Get user email from request state (mock)."""
    if hasattr(request.state, "user_email"):
        return request.state.user_email
    return "jaylen.johnson@gmail.com"


def get_user_name(request: Request) -> str:
    """Get user name from request state (mock)."""
    if hasattr(request.state, "user_name"):
        return request.state.user_name
    return "Jaylen Johnson"


def require_role(required_role: str):
    """Decorator to require specific role (mock - always passes)."""
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            # Mock implementation - always allow access
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_permission(required_permission: str):
    """Decorator to require specific permission (mock - always passes)."""
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            # Mock implementation - always allow access
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator


def requires(permission: str):
    """Decorator to require specific permission (mock - always passes)."""
    def decorator(func):
        # For mock auth, just return the original function unchanged
        # This preserves the function signature for FastAPI
        return func
    return decorator


# Mock security scheme for OpenAPI docs
security = HTTPBearer(auto_error=False)

def get_current_user_optional(request: Request, credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Optional[str]:
    """Get current user optionally (mock)."""
    return get_current_user(request)
