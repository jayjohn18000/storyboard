"""Authentication endpoints for API Gateway."""

from datetime import datetime, timedelta
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel

from ..middleware.mock_auth import get_current_user, get_user_email, get_user_name

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


class User(BaseModel):
    id: str
    email: str
    name: str
    role: str


class LoginResponse(BaseModel):
    user: User
    token: str
    expiresAt: str


class RefreshResponse(BaseModel):
    user: User
    token: str
    expiresAt: str


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Login endpoint - accepts any credentials for development."""
    
    # For development, accept any email/password combination
    # In production, this would validate against the database
    
    # Create a mock user based on the provided email or use default
    user_id = "mock-user-12345"
    user_email = request.email if request.email else "jaylen.johnson@gmail.com"
    user_name = "Jaylen Johnson"
    user_role = "admin"
    
    # Create a mock JWT token (in production, this would be a real JWT)
    mock_token = f"mock-jwt-token-{user_id}-{int(datetime.utcnow().timestamp())}"
    
    # Token expires in 24 hours
    expires_at = datetime.utcnow() + timedelta(hours=24)
    
    return LoginResponse(
        user=User(
            id=user_id,
            email=user_email,
            name=user_name,
            role=user_role
        ),
        token=mock_token,
        expiresAt=expires_at.isoformat()
    )


@router.post("/logout")
async def logout():
    """Logout endpoint - always succeeds."""
    return {"message": "Logged out successfully"}


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_token(current_user: str = Depends(get_current_user)):
    """Refresh token endpoint - returns new mock token."""
    
    # Get user info from mock auth
    user_id = current_user
    user_email = "jaylen.johnson@gmail.com"
    user_name = "Jaylen Johnson"
    user_role = "admin"
    
    # Create a new mock JWT token
    mock_token = f"mock-jwt-token-{user_id}-{int(datetime.utcnow().timestamp())}"
    
    # Token expires in 24 hours
    expires_at = datetime.utcnow() + timedelta(hours=24)
    
    return RefreshResponse(
        user=User(
            id=user_id,
            email=user_email,
            name=user_name,
            role=user_role
        ),
        token=mock_token,
        expiresAt=expires_at.isoformat()
    )


@router.get("/me", response_model=User)
async def get_current_user_info(current_user: str = Depends(get_current_user)):
    """Get current user information."""
    
    return User(
        id=current_user,
        email="jaylen.johnson@gmail.com",
        name="Jaylen Johnson",
        role="admin"
    )
