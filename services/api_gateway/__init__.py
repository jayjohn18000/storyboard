"""
API Gateway service initialization.

This module handles the startup logging of effective configuration
for the API Gateway service.
"""

import logging
from ..shared.config import config

logger = logging.getLogger(__name__)

def log_startup_config():
    """Log effective configuration on startup (masks secrets)."""
    effective_config = config.get_effective_config()
    
    logger.info("=== API Gateway Configuration ===")
    logger.info(f"App Environment: {effective_config['app']['env']}")
    logger.info(f"Debug Mode: {effective_config['app']['debug']}")
    logger.info(f"Service URLs:")
    for service, url in effective_config['services'].items():
        logger.info(f"  {service}: {url}")
    logger.info(f"Storage Backend: {effective_config['storage']['backend']}")
    logger.info(f"Database Pool Size: {effective_config['database']['pool_size']}")
    logger.info(f"Log Level: {effective_config['monitoring']['log_level']}")
    logger.info("================================")
