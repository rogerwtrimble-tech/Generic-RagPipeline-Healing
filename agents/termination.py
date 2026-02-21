"""
Termination conditions for self-healing agent.
Defines when the agent should stop trying.
"""

import time
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Tuple

logger = logging.getLogger(__name__)


class TerminationReason(Enum):
    """Reasons why agent terminated."""
    SUCCESS = "success"
    MAX_ITERATIONS = "max_iterations_reached"
    TIMEOUT = "timeout_exceeded"
    LOW_CONFIDENCE = "confidence_too_low"
    REPEATED_ERROR = "repeated_error_detected"
    MANUAL_STOP = "manual_stop"


@dataclass
class TerminationCondition:
    """Configuration for termination conditions."""
    
    max_iterations: int = 10
    max_time_seconds: int = 300
    min_confidence: float = 0.1
    allow_repeated_errors: int = 3


class TerminationChecker:
    """Check if agent should terminate."""
    
    def __init__(self, conditions: TerminationCondition):
        """
        Initialize termination checker.
        
        Args:
            conditions: Termination condition configuration
        """
        self.conditions = conditions
        self.start_time = time.time()
    
    def check(
        self,
        success: bool,
        iteration: int,
        confidence: float,
        is_stuck: bool = False
    ) -> Tuple[bool, TerminationReason]:
        """
        Check if agent should terminate.
        
        Args:
            success: Whether task completed successfully
            iteration: Current iteration number
            confidence: Agent's confidence level (0-1)
            is_stuck: Whether agent is stuck in a loop
            
        Returns:
            Tuple of (should_terminate, reason)
        """
        # Check for success
        if success:
            logger.info("Terminating: Task completed successfully")
            return True, TerminationReason.SUCCESS
        
        # Check max iterations
        if iteration >= self.conditions.max_iterations:
            logger.warning(f"Terminating: Max iterations ({self.conditions.max_iterations}) reached")
            return True, TerminationReason.MAX_ITERATIONS
        
        # Check timeout
        elapsed = time.time() - self.start_time
        if elapsed >= self.conditions.max_time_seconds:
            logger.warning(f"Terminating: Timeout ({self.conditions.max_time_seconds}s) exceeded")
            return True, TerminationReason.TIMEOUT
        
        # Check confidence
        if confidence < self.conditions.min_confidence:
            logger.warning(f"Terminating: Confidence ({confidence:.2f}) below threshold ({self.conditions.min_confidence})")
            return True, TerminationReason.LOW_CONFIDENCE
        
        # Check if stuck in loop
        if is_stuck:
            logger.warning("Terminating: Agent stuck in error loop")
            return True, TerminationReason.REPEATED_ERROR
        
        # Continue
        return False, None
    
    def get_elapsed_time(self) -> float:
        """
        Get elapsed time since start.
        
        Returns:
            Elapsed time in seconds
        """
        return time.time() - self.start_time
    
    def get_remaining_time(self) -> float:
        """
        Get remaining time before timeout.
        
        Returns:
            Remaining time in seconds
        """
        elapsed = self.get_elapsed_time()
        return max(0, self.conditions.max_time_seconds - elapsed)
    
    def reset(self):
        """Reset the start time."""
        self.start_time = time.time()
        logger.info("Termination checker reset")
