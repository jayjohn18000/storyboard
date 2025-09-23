"""API Gateway module entry point."""

from .main import app

if __name__ == "__main__":
    import uvicorn
    import os
    
    uvicorn.run(
        "services.api_gateway.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8000")),
        workers=int(os.getenv("API_WORKERS", "1")),
        reload=os.getenv("RELOAD", "false").lower() == "true",
        log_level=os.getenv("LOG_LEVEL", "info").lower(),
    )
