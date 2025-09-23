#!/usr/bin/env python3
"""
Run database migrations using alembic.

This script can be run both locally and in Docker containers.
"""

import os
import sys
import logging
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from alembic.config import Config
    from alembic import command
    
    # Set up alembic config
    alembic_cfg = Config(str(project_root / "alembic.ini"))
    
    # Set the script location relative to project root
    alembic_cfg.set_main_option("script_location", str(project_root / "alembic"))
    
    # Get database URL from environment
    database_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://legal_sim:password@postgres:5432/legal_sim")
    
    # Convert asyncpg URL to regular postgresql for alembic
    if "postgresql+asyncpg://" in database_url:
        database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
    
    alembic_cfg.set_main_option("sqlalchemy.url", database_url)
    
    logger.info(f"Running migrations with database URL: {database_url.split('@')[0]}@***")
    
    # Run the migration
    command.upgrade(alembic_cfg, "head")
    
    logger.info("✅ Database migrations completed successfully")
    
except ImportError as e:
    logger.error(f"Missing required packages: {e}")
    logger.error("Please install alembic: pip install alembic")
    sys.exit(1)
except Exception as e:
    logger.error(f"❌ Migration failed: {e}")
    sys.exit(1)
