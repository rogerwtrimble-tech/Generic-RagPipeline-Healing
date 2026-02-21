"""
ReAct pattern types for agent reasoning and action.
Defines the core data structures for agent decision-making.
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, Optional


class ActionType(Enum):
    """Types of actions the agent can take."""
    ANALYZE = "analyze"
    GENERATE_CODE = "generate_code"
    RUN_TESTS = "run_tests"
    ANALYZE_ERROR = "analyze_error"
    FIX_CODE = "fix_code"
    VALIDATE = "validate"
    COMPLETE = "complete"


@dataclass
class AgentThought:
    """Represents the agent's reasoning process."""
    
    reasoning: str  # LLM's explanation of what it's thinking
    next_action: ActionType  # What action to take next
    confidence: float  # 0-1, how confident is the agent
    context: Dict[str, Any] = None  # Additional context
    
    def __post_init__(self):
        if self.context is None:
            self.context = {}
        
        # Validate confidence
        if not 0 <= self.confidence <= 1:
            raise ValueError(f"Confidence must be between 0 and 1, got {self.confidence}")


@dataclass
class AgentAction:
    """Represents an action the agent will take."""
    
    action_type: ActionType
    params: Dict[str, Any]  # Parameters for the action
    timestamp: Optional[float] = None  # When action was created
    
    def __post_init__(self):
        if self.timestamp is None:
            import time
            self.timestamp = time.time()


@dataclass
class AgentObservation:
    """Represents the result of an action."""
    
    success: bool  # Whether the action succeeded
    output: str  # Output, error message, or result
    metadata: Dict[str, Any] = None  # Additional metadata
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
