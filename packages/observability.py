"""
Structured logging and observability for RAG pipeline.
Provides JSON-formatted logging with request IDs and timing.
"""

import logging
import json
import uuid
import time
from contextlib import contextmanager


class StructuredLogger:
    """JSON-formatted logging for better observability."""
    
    def __init__(self, name: str, request_id: str = None):
        """
        Initialize StructuredLogger.
        
        Args:
            name: Logger name (typically module name)
            request_id: Optional request ID. If None, generates a new one.
        """
        self.logger = logging.getLogger(name)
        self.request_id = request_id or str(uuid.uuid4())[:8]
    
    def log_event(self, event: str, level: str = "info", **kwargs):
        """
        Log an event as JSON.
        
        Args:
            event: Event name/description
            level: Log level (debug, info, warning, error)
            **kwargs: Additional fields to include in log
        """
        log_dict = {
            "request_id": self.request_id,
            "event": event,
            "timestamp": time.time(),
            **kwargs
        }
        
        log_message = json.dumps(log_dict)
        
        if level == "debug":
            self.logger.debug(log_message)
        elif level == "info":
            self.logger.info(log_message)
        elif level == "warning":
            self.logger.warning(log_message)
        elif level == "error":
            self.logger.error(log_message)
    
    @contextmanager
    def timing(self, operation: str, **extra_fields):
        """
        Context manager for operation timing.
        
        Args:
            operation: Operation name
            **extra_fields: Additional fields to log
            
        Yields:
            Timer context
            
        Example:
            with logger.timing("vector_search", k=50):
                results = vector_store.search(query, k=50)
        """
        start = time.time()
        try:
            yield
        finally:
            duration = time.time() - start
            self.log_event(
                f"{operation}_complete",
                level="info",
                duration_ms=round(duration * 1000, 2),
                **extra_fields
            )
    
    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self.log_event(message, level="debug", **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message."""
        self.log_event(message, level="info", **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self.log_event(message, level="warning", **kwargs)
    
    def error(self, message: str, **kwargs):
        """Log error message."""
        self.log_event(message, level="error", **kwargs)


def get_logger(name: str, request_id: str = None) -> StructuredLogger:
    """
    Get a structured logger instance.
    
    Args:
        name: Logger name
        request_id: Optional request ID
        
    Returns:
        StructuredLogger instance
    """
    return StructuredLogger(name, request_id)
