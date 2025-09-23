#!/usr/bin/env python3
"""
Smoke tests for core API endpoints.

Run:
  pytest tests/test_smoke_api.py -v
  pytest tests/test_smoke_api.py::test_health_gateway -v
"""

import asyncio
import httpx
import pytest
from typing import Dict, Any


class TestSmokeAPI:
    """Smoke tests for core API functionality."""
    
    @pytest.fixture
    async def client(self):
        """HTTP client for API calls."""
        async with httpx.AsyncClient(timeout=5.0) as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_health_gateway(self, client: httpx.AsyncClient):
        """Test API Gateway health endpoint."""
        response = await client.get("http://localhost:8000/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert data["status"] in ["ok", "fail"]
        assert "db" in data
        assert "redis" in data
    
    @pytest.mark.asyncio
    async def test_health_evidence(self, client: httpx.AsyncClient):
        """Test Evidence Service health endpoint."""
        response = await client.get("http://localhost:8001/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
    
    @pytest.mark.asyncio
    async def test_health_storyboard(self, client: httpx.AsyncClient):
        """Test Storyboard Service health endpoint."""
        response = await client.get("http://localhost:8002/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
    
    @pytest.mark.asyncio
    async def test_health_timeline(self, client: httpx.AsyncClient):
        """Test Timeline Compiler health endpoint."""
        response = await client.get("http://localhost:8003/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
    
    @pytest.mark.asyncio
    async def test_health_render(self, client: httpx.AsyncClient):
        """Test Render Service health endpoint."""
        response = await client.get("http://localhost:8004/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
    
    @pytest.mark.asyncio
    async def test_metrics_gateway(self, client: httpx.AsyncClient):
        """Test API Gateway metrics endpoint."""
        response = await client.get("http://localhost:8000/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert "service" in data
        assert "uptime_s" in data
        assert "p95_http_ms" in data
        assert "error_rate_1m" in data
    
    @pytest.mark.asyncio
    async def test_openapi_docs(self, client: httpx.AsyncClient):
        """Test OpenAPI documentation is accessible."""
        response = await client.get("http://localhost:8000/docs")
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
    
    @pytest.mark.asyncio
    async def test_evidence_upload_structure(self, client: httpx.AsyncClient):
        """Test evidence upload endpoint structure (without actual file)."""
        # Test with invalid request to check error structure
        response = await client.post("http://localhost:8000/evidence")
        assert response.status_code in [400, 422]  # Validation error expected
        
        data = response.json()
        assert "code" in data or "detail" in data  # Error structure
    
    @pytest.mark.asyncio
    async def test_storyboard_crud_structure(self, client: httpx.AsyncClient):
        """Test storyboard CRUD endpoint structure."""
        # Test GET storyboards
        response = await client.get("http://localhost:8000/storyboards")
        assert response.status_code in [200, 404]  # 404 if no data yet
        
        if response.status_code == 200:
            data = response.json()
            assert isinstance(data, (list, dict))  # Array or paginated response


if __name__ == "__main__":
    # Run smoke tests directly
    pytest.main([__file__, "-v"])
