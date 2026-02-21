"""
Retry logic with exponential backoff for transient failures.
"""

import time
import logging
from typing import Callable, TypeVar, Tuple

T = TypeVar('T')
logger = logging.getLogger(__name__)


def retry_with_backoff(
    func: Callable[[], T],
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: Tuple[type, ...] = (Exception,)
) -> T:
    """
    Retry a function with exponential backoff.
    
    Args:
        func: Function to retry (should take no arguments)
        max_attempts: Maximum number of retry attempts
        initial_delay: Initial delay in seconds before first retry
        backoff_factor: Multiplier for delay after each attempt
        exceptions: Tuple of exception types to catch and retry
        
    Returns:
        Result of successful function call
        
    Raises:
        Last exception if all attempts fail
        
    Example:
        result = retry_with_backoff(
            lambda: vector_store.search(query, k=50),
            max_attempts=3,
            exceptions=(VectorStoreError,)
        )
    """
    last_exception = None
    
    for attempt in range(max_attempts):
        try:
            return func()
        except exceptions as e:
            last_exception = e
            
            # Check if this exception is retryable
            if hasattr(e, 'retryable') and not e.retryable:
                logger.warning(f"Non-retryable error encountered: {e}")
                raise
            
            if attempt == max_attempts - 1:
                # Last attempt failed
                logger.error(f"All {max_attempts} attempts failed. Last error: {e}")
                raise
            
            # Calculate delay with exponential backoff
            delay = initial_delay * (backoff_factor ** attempt)
            logger.warning(
                f"Attempt {attempt + 1}/{max_attempts} failed: {e}. "
                f"Retrying in {delay:.2f}s..."
            )
            time.sleep(delay)
    
    # Should never reach here, but just in case
    if last_exception:
        raise last_exception
    raise RuntimeError("Retry logic failed unexpectedly")
