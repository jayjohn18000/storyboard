"""Shared health and readiness checking utilities.

This module provides consistent health and readiness endpoints
across all services with non-fatal startup behavior.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, Callable, Awaitable
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class HealthStatus(str, Enum):
    """Health status values."""
    OK = "ok"
    FAIL = "fail"
    DEGRADED = "degraded"


class ReadinessCache:
    """In-memory cache for dependency readiness status."""
    
    def __init__(self):
        self._status: Dict[str, HealthStatus] = {}
        self._last_check: Dict[str, float] = {}
        self._checking: Dict[str, bool] = {}
    
    def get_status(self, dependency: str) -> HealthStatus:
        """Get cached status for a dependency."""
        return self._status.get(dependency, HealthStatus.FAIL)
    
    def set_status(self, dependency: str, status: HealthStatus):
        """Set status for a dependency."""
        self._status[dependency] = status
        self._last_check[dependency] = time.time()
        self._checking[dependency] = False
    
    def is_checking(self, dependency: str) -> bool:
        """Check if dependency is currently being checked."""
        return self._checking.get(dependency, False)
    
    def set_checking(self, dependency: str, checking: bool = True):
        """Set checking status for a dependency."""
        self._checking[dependency] = checking
    
    def get_last_check(self, dependency: str) -> Optional[float]:
        """Get timestamp of last check."""
        return self._last_check.get(dependency)


class HealthChecker:
    """Health and readiness checker with background monitoring."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.cache = ReadinessCache()
        self.dependency_checkers: Dict[str, Callable[[], Awaitable[bool]]] = {}
        self.upstream_checkers: Dict[str, Callable[[], Awaitable[bool]]] = {}
        self._background_task: Optional[asyncio.Task] = None
        self._check_interval = 30  # seconds
        self._retry_interval = 5   # seconds for failures
    
    def add_dependency_checker(self, name: str, checker: Callable[[], Awaitable[bool]]):
        """Add a dependency checker function."""
        self.dependency_checkers[name] = checker
        # Initialize status as unknown
        self.cache.set_status(name, HealthStatus.FAIL)
    
    def add_upstream_checker(self, name: str, checker: Callable[[], Awaitable[bool]]):
        """Add an upstream service checker function."""
        self.upstream_checkers[name] = checker
        # Initialize status as unknown
        self.cache.set_status(f"upstream_{name}", HealthStatus.FAIL)
    
    async def start_background_monitoring(self):
        """Start background task to monitor dependencies."""
        if self._background_task is None or self._background_task.done():
            self._background_task = asyncio.create_task(self._background_monitor())
            logger.info(f"Started background health monitoring for {self.service_name}")
    
    async def stop_background_monitoring(self):
        """Stop background monitoring."""
        if self._background_task and not self._background_task.done():
            self._background_task.cancel()
            try:
                await self._background_task
            except asyncio.CancelledError:
                pass
            logger.info(f"Stopped background health monitoring for {self.service_name}")
    
    async def _background_monitor(self):
        """Background task to continuously monitor dependencies."""
        while True:
            try:
                # Check all dependencies
                for name, checker in self.dependency_checkers.items():
                    if not self.cache.is_checking(name):
                        asyncio.create_task(self._check_dependency(name, checker))
                
                # Check all upstreams
                for name, checker in self.upstream_checkers.items():
                    upstream_key = f"upstream_{name}"
                    if not self.cache.is_checking(upstream_key):
                        asyncio.create_task(self._check_dependency(upstream_key, checker))
                
                await asyncio.sleep(self._check_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in background health monitoring: {e}")
                await asyncio.sleep(self._retry_interval)
    
    async def _check_dependency(self, name: str, checker: Callable[[], Awaitable[bool]]):
        """Check a single dependency with proper error handling."""
        try:
            self.cache.set_checking(name, True)
            
            # Use a reasonable timeout for dependency checks
            is_healthy = await asyncio.wait_for(checker(), timeout=5.0)
            
            new_status = HealthStatus.OK if is_healthy else HealthStatus.FAIL
            old_status = self.cache.get_status(name)
            
            # Log status changes
            if old_status != new_status:
                logger.info(f"Dependency {name} status changed: {old_status} -> {new_status}")
            
            self.cache.set_status(name, new_status)
            
        except asyncio.TimeoutError:
            logger.warning(f"Timeout checking dependency {name}")
            self.cache.set_status(name, HealthStatus.FAIL)
        except Exception as e:
            logger.warning(f"Error checking dependency {name}: {e}")
            self.cache.set_status(name, HealthStatus.FAIL)
        finally:
            self.cache.set_checking(name, False)
    
    def get_liveness(self) -> Dict[str, Any]:
        """Get liveness status (always OK if service is running)."""
        return {
            "status": HealthStatus.OK,
            "service": self.service_name,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
    
    def get_readiness(self) -> Dict[str, Any]:
        """Get readiness status including all dependencies."""
        dependencies = {}
        upstreams = {}
        
        # Check dependencies
        for name in self.dependency_checkers.keys():
            dependencies[name] = self.cache.get_status(name)
        
        # Check upstreams
        for name in self.upstream_checkers.keys():
            upstream_key = f"upstream_{name}"
            upstreams[name] = self.cache.get_status(upstream_key)
        
        # Determine overall status
        dep_statuses = list(dependencies.values())
        upstream_statuses = list(upstreams.values())
        
        if all(s == HealthStatus.OK for s in dep_statuses + upstream_statuses):
            overall_status = HealthStatus.OK
        elif all(s == HealthStatus.OK for s in dep_statuses):
            # Dependencies OK but upstreams may be down
            overall_status = HealthStatus.DEGRADED
        else:
            # Some dependencies are down
            overall_status = HealthStatus.FAIL
        
        return {
            "status": overall_status,
            "service": self.service_name,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "dependencies": dependencies,
            "upstreams": upstreams,
        }
