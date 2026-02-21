"""
Failure tracking for self-healing agent.
Prevents infinite loops by detecting repeated errors.
"""

import logging
from typing import Dict, List, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class FailureTracker:
    """Track failures and detect repeated errors."""
    
    def __init__(self, max_repeats: int = 3):
        """
        Initialize failure tracker.
        
        Args:
            max_repeats: Maximum times same error can repeat before giving up
        """
        self.max_repeats = max_repeats
        self.failures: List[Dict] = []
        self.error_counts: Dict[str, int] = defaultdict(int)
    
    def record(
        self,
        iteration: int,
        error_type: str,
        error_message: str,
        code: str,
        fix_applied: Optional[str] = None
    ) -> None:
        """
        Record a failure.
        
        Args:
            iteration: Current iteration number
            error_type: Type of error
            error_message: Error message
            code: Code that failed
            fix_applied: Fix that was applied (if any)
        """
        failure = {
            'iteration': iteration,
            'error_type': error_type,
            'error_message': error_message,
            'code_snippet': code[:200],  # First 200 chars
            'fix_applied': fix_applied
        }
        
        self.failures.append(failure)
        
        # Track error type counts
        self.error_counts[error_type] += 1
        
        logger.info(f"Recorded failure #{len(self.failures)}: {error_type}")
    
    def has_repeated_error(self, error_type: str) -> bool:
        """
        Check if an error type has repeated too many times.
        
        Args:
            error_type: Error type to check
            
        Returns:
            True if error has repeated beyond threshold
        """
        count = self.error_counts.get(error_type, 0)
        is_repeated = count >= self.max_repeats
        
        if is_repeated:
            logger.warning(f"Error '{error_type}' has repeated {count} times")
        
        return is_repeated
    
    def get_failure_summary(self) -> str:
        """
        Generate a summary of all failures for LLM context.
        
        Returns:
            Formatted summary string
        """
        if not self.failures:
            return "No failures recorded yet."
        
        summary = f"**Failure History ({len(self.failures)} attempts):**\n\n"
        
        for i, failure in enumerate(self.failures, 1):
            summary += f"{i}. Iteration {failure['iteration']}: {failure['error_type']}\n"
            summary += f"   Error: {failure['error_message'][:100]}...\n"
            if failure.get('fix_applied'):
                summary += f"   Fix: {failure['fix_applied'][:100]}...\n"
            summary += "\n"
        
        # Add error type counts
        summary += "**Error Type Counts:**\n"
        for error_type, count in sorted(self.error_counts.items(), key=lambda x: x[1], reverse=True):
            summary += f"- {error_type}: {count} times\n"
        
        return summary
    
    def get_recent_failures(self, n: int = 3) -> List[Dict]:
        """
        Get the N most recent failures.
        
        Args:
            n: Number of recent failures to return
            
        Returns:
            List of recent failure dictionaries
        """
        return self.failures[-n:] if self.failures else []
    
    def is_stuck_in_loop(self) -> bool:
        """
        Detect if agent is stuck in a loop.
        
        Returns:
            True if stuck in loop
        """
        # Check if any error type has repeated too many times
        for error_type, count in self.error_counts.items():
            if count >= self.max_repeats:
                return True
        
        # Check if last 3 errors are the same
        if len(self.failures) >= 3:
            recent = self.failures[-3:]
            error_types = [f['error_type'] for f in recent]
            if len(set(error_types)) == 1:
                logger.warning("Detected loop: same error 3 times in a row")
                return True
        
        return False
    
    def clear(self):
        """Clear all tracked failures."""
        self.failures.clear()
        self.error_counts.clear()
        logger.info("Cleared failure tracker")
