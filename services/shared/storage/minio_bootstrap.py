"""MinIO bootstrap utilities for ensuring required buckets exist.

This module provides functions to initialize MinIO storage with required
buckets and configurations during service startup.
"""

import asyncio
import logging
from typing import List, Optional
from minio import Minio
from minio.error import S3Error

logger = logging.getLogger(__name__)


class MinIOBootstrap:
    """MinIO bootstrap utility for bucket creation and configuration."""
    
    def __init__(self, endpoint: str, access_key: str, secret_key: str, secure: bool = False):
        """
        Initialize MinIO bootstrap.
        
        Args:
            endpoint: MinIO endpoint (e.g., "minio:9000")
            access_key: MinIO access key
            secret_key: MinIO secret key
            secure: Whether to use HTTPS
        """
        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        self.secure = secure
        self.client: Optional[Minio] = None
    
    def _get_client(self) -> Minio:
        """Get or create MinIO client."""
        if self.client is None:
            self.client = Minio(
                endpoint=self.endpoint,
                access_key=self.access_key,
                secret_key=self.secret_key,
                secure=self.secure
            )
        return self.client
    
    async def ensure_bucket_exists(self, bucket_name: str, region: str = "us-east-1") -> bool:
        """
        Ensure a bucket exists, creating it if necessary.
        
        Args:
            bucket_name: Name of the bucket to create
            region: AWS region for the bucket
            
        Returns:
            True if bucket exists or was created successfully
        """
        try:
            client = self._get_client()
            
            # Check if bucket already exists
            if client.bucket_exists(bucket_name):
                logger.info(f"MinIO bucket '{bucket_name}' already exists")
                return True
            
            # Create the bucket
            client.make_bucket(bucket_name, location=region)
            logger.info(f"Created MinIO bucket '{bucket_name}' in region '{region}'")
            return True
            
        except S3Error as e:
            if e.code == "BucketAlreadyOwnedByYou":
                logger.info(f"MinIO bucket '{bucket_name}' already owned")
                return True
            else:
                logger.error(f"Failed to create MinIO bucket '{bucket_name}': {e}")
                return False
        except Exception as e:
            logger.error(f"Error ensuring MinIO bucket '{bucket_name}': {e}")
            return False
    
    async def bootstrap_buckets(self, buckets: List[str], region: str = "us-east-1") -> bool:
        """
        Bootstrap multiple buckets.
        
        Args:
            buckets: List of bucket names to create
            region: AWS region for the buckets
            
        Returns:
            True if all buckets were created successfully
        """
        success = True
        
        for bucket_name in buckets:
            try:
                # Run in thread pool since minio client is synchronous
                result = await asyncio.get_event_loop().run_in_executor(
                    None, 
                    lambda: self.ensure_bucket_exists_sync(bucket_name, region)
                )
                if not result:
                    success = False
            except Exception as e:
                logger.error(f"Failed to bootstrap bucket '{bucket_name}': {e}")
                success = False
        
        return success
    
    def ensure_bucket_exists_sync(self, bucket_name: str, region: str = "us-east-1") -> bool:
        """Synchronous version of ensure_bucket_exists for thread pool execution."""
        try:
            client = self._get_client()
            
            # Check if bucket already exists
            if client.bucket_exists(bucket_name):
                logger.info(f"MinIO bucket '{bucket_name}' already exists")
                return True
            
            # Create the bucket
            client.make_bucket(bucket_name, location=region)
            logger.info(f"Created MinIO bucket '{bucket_name}' in region '{region}'")
            return True
            
        except S3Error as e:
            if e.code == "BucketAlreadyOwnedByYou":
                logger.info(f"MinIO bucket '{bucket_name}' already owned")
                return True
            else:
                logger.error(f"Failed to create MinIO bucket '{bucket_name}': {e}")
                return False
        except Exception as e:
            logger.error(f"Error ensuring MinIO bucket '{bucket_name}': {e}")
            return False
    
    async def test_connection(self) -> bool:
        """Test connection to MinIO server."""
        try:
            client = self._get_client()
            # Try to list buckets as a connection test
            await asyncio.get_event_loop().run_in_executor(
                None, 
                lambda: list(client.list_buckets())
            )
            logger.info("MinIO connection test successful")
            return True
        except Exception as e:
            logger.error(f"MinIO connection test failed: {e}")
            return False


async def bootstrap_evidence_storage(
    endpoint: str, 
    access_key: str, 
    secret_key: str,
    secure: bool = False
) -> bool:
    """
    Bootstrap MinIO storage for evidence service.
    
    Args:
        endpoint: MinIO endpoint
        access_key: MinIO access key  
        secret_key: MinIO secret key
        secure: Whether to use HTTPS
        
    Returns:
        True if bootstrap was successful
    """
    bootstrap = MinIOBootstrap(endpoint, access_key, secret_key, secure)
    
    # Test connection first
    if not await bootstrap.test_connection():
        logger.error("Cannot connect to MinIO - bootstrap failed")
        return False
    
    # Create required buckets for evidence service
    required_buckets = [
        "legal-sim-evidence",
        "legal-sim-temp",
        "legal-sim-cache"
    ]
    
    return await bootstrap.bootstrap_buckets(required_buckets)


async def bootstrap_render_storage(
    endpoint: str, 
    access_key: str, 
    secret_key: str,
    secure: bool = False
) -> bool:
    """
    Bootstrap MinIO storage for render service.
    
    Args:
        endpoint: MinIO endpoint
        access_key: MinIO access key
        secret_key: MinIO secret key
        secure: Whether to use HTTPS
        
    Returns:
        True if bootstrap was successful
    """
    bootstrap = MinIOBootstrap(endpoint, access_key, secret_key, secure)
    
    # Test connection first
    if not await bootstrap.test_connection():
        logger.error("Cannot connect to MinIO - bootstrap failed")
        return False
    
    # Create required buckets for render service
    required_buckets = [
        "legal-sim-renders",
        "legal-sim-assets",
        "legal-sim-exports"
    ]
    
    return await bootstrap.bootstrap_buckets(required_buckets)
