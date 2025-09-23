"""Structured logging configuration and utilities."""

import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict, Optional
from contextvars import ContextVar

from .middleware.correlation import get_correlation_id

# Context variable for service name
service_name_var: ContextVar[str] = ContextVar("service_name", default="unknown")


class StructuredFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "message": record.getMessage(),
            "service": getattr(record, "service", service_name_var.get("unknown")),
            "correlation_id": getattr(record, "correlation_id", get_correlation_id()),
        }
        
        # Add extra fields from record
        for key, value in record.__dict__.items():
            if key not in ("name", "msg", "args", "levelname", "levelno", "pathname", 
                          "filename", "module", "lineno", "funcName", "created", 
                          "msecs", "relativeCreated", "thread", "threadName", 
                          "processName", "process", "getMessage", "exc_info", 
                          "exc_text", "stack_info", "service", "correlation_id"):
                log_data[key] = value
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, default=str)


class ServiceLogger:
    """Service-specific logger with structured logging."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = logging.getLogger(service_name)
        service_name_var.set(service_name)
    
    def _log_with_context(self, level: int, message: str, **kwargs):
        """Log message with service context."""
        # Separate logging parameters from extra context
        log_params = {}
        extra_context = {}
        
        # Known logging parameters that shouldn't go in extra
        log_param_names = {'exc_info', 'stack_info', 'stacklevel', 'extra'}
        
        for key, value in kwargs.items():
            if key in log_param_names:
                log_params[key] = value
            else:
                extra_context[key] = value
        
        extra = {
            "service": self.service_name,
            "correlation_id": get_correlation_id(),
            **extra_context
        }
        
        self.logger.log(level, message, extra=extra, **log_params)
    
    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self._log_with_context(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message."""
        self._log_with_context(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self._log_with_context(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message."""
        self._log_with_context(logging.ERROR, message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Log critical message."""
        self._log_with_context(logging.CRITICAL, message, **kwargs)


def setup_structured_logging(
    service_name: str,
    log_level: str = "INFO",
    use_json: bool = True
) -> ServiceLogger:
    """
    Setup structured logging for a service.
    
    Args:
        service_name: Name of the service
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        use_json: Whether to use JSON formatting
        
    Returns:
        Configured service logger
    """
    # Get root logger
    logger = logging.getLogger()
    
    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Create console handler
    handler = logging.StreamHandler(sys.stdout)
    
    # Set formatter
    if use_json:
        formatter = StructuredFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
    
    handler.setFormatter(formatter)
    
    # Add handler to logger
    logger.addHandler(handler)
    
    # Set log level
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Create service logger
    service_logger = ServiceLogger(service_name)
    
    return service_logger


def log_external_call(
    service: str,
    method: str,
    url: str,
    status_code: Optional[int] = None,
    latency_ms: Optional[float] = None,
    error: Optional[str] = None,
    **kwargs
):
    """
    Log external service call.
    
    Args:
        service: Target service name
        method: HTTP method
        url: Request URL
        status_code: Response status code
        latency_ms: Request latency in milliseconds
        error: Error message if call failed
        **kwargs: Additional log fields
    """
    logger = logging.getLogger("external_calls")
    
    log_data = {
        "service": service,
        "method": method,
        "url": url,
        "correlation_id": get_correlation_id(),
        **kwargs
    }
    
    if status_code is not None:
        log_data["status_code"] = status_code
    
    if latency_ms is not None:
        log_data["latency_ms"] = latency_ms
    
    if error:
        log_data["error"] = error
        logger.error(f"External call failed: {service} {method} {url}", extra=log_data)
    else:
        logger.info(f"External call successful: {service} {method} {url}", extra=log_data)


def log_database_operation(
    operation: str,
    table: str,
    latency_ms: Optional[float] = None,
    error: Optional[str] = None,
    **kwargs
):
    """
    Log database operation.
    
    Args:
        operation: Database operation (SELECT, INSERT, UPDATE, DELETE)
        table: Table name
        latency_ms: Operation latency in milliseconds
        error: Error message if operation failed
        **kwargs: Additional log fields
    """
    logger = logging.getLogger("database")
    
    log_data = {
        "operation": operation,
        "table": table,
        "correlation_id": get_correlation_id(),
        **kwargs
    }
    
    if latency_ms is not None:
        log_data["latency_ms"] = latency_ms
    
    if error:
        log_data["error"] = error
        logger.error(f"Database operation failed: {operation} {table}", extra=log_data)
    else:
        logger.info(f"Database operation: {operation} {table}", extra=log_data)


def log_storage_operation(
    operation: str,
    object_id: str,
    latency_ms: Optional[float] = None,
    error: Optional[str] = None,
    **kwargs
):
    """
    Log storage operation.
    
    Args:
        operation: Storage operation (GET, PUT, DELETE)
        object_id: Object identifier
        latency_ms: Operation latency in milliseconds
        error: Error message if operation failed
        **kwargs: Additional log fields
    """
    logger = logging.getLogger("storage")
    
    log_data = {
        "operation": operation,
        "object_id": object_id,
        "correlation_id": get_correlation_id(),
        **kwargs
    }
    
    if latency_ms is not None:
        log_data["latency_ms"] = latency_ms
    
    if error:
        log_data["error"] = error
        logger.error(f"Storage operation failed: {operation} {object_id}", extra=log_data)
    else:
        logger.info(f"Storage operation: {operation} {object_id}", extra=log_data)
