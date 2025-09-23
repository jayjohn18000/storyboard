"""Service URL configuration with Docker-friendly defaults.

This module provides service discovery configuration that works both
in local development and Docker compose environments.
"""

import os
from typing import Dict


def get_service_urls() -> Dict[str, str]:
    """Get service URLs from environment with Docker-friendly defaults."""
    return {
        "evidence": os.getenv("EVIDENCE_SERVICE_URL", "http://evidence-processor:8001"),
        "storyboard": os.getenv("STORYBOARD_SERVICE_URL", "http://storyboard-service:8002"),
        "timeline": os.getenv("TIMELINE_SERVICE_URL", "http://timeline-compiler:8003"),
        "api_gateway": os.getenv("API_GATEWAY_URL", "http://api-gateway:8000"),
    }


def get_evidence_service_url() -> str:
    """Get evidence processor service URL."""
    return os.getenv("EVIDENCE_SERVICE_URL", "http://evidence-processor:8001")


def get_storyboard_service_url() -> str:
    """Get storyboard service URL."""
    return os.getenv("STORYBOARD_SERVICE_URL", "http://storyboard-service:8002")


def get_timeline_service_url() -> str:
    """Get timeline compiler service URL."""
    return os.getenv("TIMELINE_SERVICE_URL", "http://timeline-compiler:8003")


def get_api_gateway_url() -> str:
    """Get API gateway URL."""
    return os.getenv("API_GATEWAY_URL", "http://api-gateway:8000")


# Legacy compatibility functions
def get_service_url(service_name: str) -> str:
    """Get service URL by name for backward compatibility."""
    urls = get_service_urls()
    if service_name in urls:
        return urls[service_name]
    
    # Fallback to old behavior for unknown services
    default_ports = {
        "evidence": 8001,
        "storyboard": 8002, 
        "timeline": 8003,
        "render": 8004,  # Note: render service doesn't exist yet
        "api_gateway": 8000,
    }
    
    if service_name in default_ports:
        port = default_ports[service_name]
        return f"http://localhost:{port}"
    
    raise ValueError(f"Unknown service: {service_name}")
