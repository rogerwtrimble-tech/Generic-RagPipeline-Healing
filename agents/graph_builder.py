"""
LangGraph state machine for self-healing agent.
Defines the workflow graph with nodes and conditional edges.
"""

from typing import TypedDict, List, Optional, Literal
from langgraph.graph import StateGraph, END
import logging

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    """Persistent state across all nodes in the agent workflow."""
    
    requirements: str  # User's requirements/task description
    code: Optional[str]  # Generated code
    errors: List[str]  # List of errors encountered
    fixes_attempted: int  # Number of fix attempts
    test_results: Optional[dict]  # Latest test results
    success: bool  # Whether solution is complete
    iteration: int  # Current iteration number
    confidence: float  # Agent's confidence in solution (0-1)
    previous_code_versions: List[str]  # History of code versions


def analyze_requirements_node(state: AgentState) -> AgentState:
    """
    Analyze user requirements and prepare for code generation.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state
    """
    logger.info(f"Analyzing requirements: {state['requirements'][:100]}...")
    
    # In full implementation, this would use LLM to analyze requirements
    # For now, just mark as analyzed
    state['iteration'] = state.get('iteration', 0) + 1
    
    return state


def generate_code_node(state: AgentState) -> AgentState:
    """
    Generate code based on requirements.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with generated code
    """
    logger.info("Generating code...")
    
    # In full implementation, this would use LLM to generate code
    # For now, placeholder
    if state.get('code') is None:
        state['code'] = "# Generated code placeholder\npass"
        state['confidence'] = 0.5
    
    return state


def test_node(state: AgentState) -> AgentState:
    """
    Run tests on generated code.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with test results
    """
    logger.info("Running tests...")
    
    # In full implementation, this would execute tests in Docker sandbox
    # For now, simulate test results
    state['test_results'] = {
        'passed': False,
        'output': 'Placeholder test results'
    }
    
    return state


def analyze_error_node(state: AgentState) -> AgentState:
    """
    Analyze test failures and errors.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with error analysis
    """
    logger.info("Analyzing errors...")
    
    # In full implementation, this would use LLM to analyze errors
    if state.get('test_results'):
        error_msg = state['test_results'].get('output', 'Unknown error')
        state['errors'].append(error_msg)
    
    return state


def fix_code_node(state: AgentState) -> AgentState:
    """
    Fix code based on error analysis.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with fixed code
    """
    logger.info(f"Fixing code (attempt {state['fixes_attempted'] + 1})...")
    
    # Save previous version
    if state.get('code'):
        state['previous_code_versions'].append(state['code'])
    
    # In full implementation, this would use LLM to fix code
    state['fixes_attempted'] = state.get('fixes_attempted', 0) + 1
    state['confidence'] = max(0.1, state.get('confidence', 0.5) - 0.1)
    
    return state


def should_fix_or_succeed(state: AgentState) -> Literal["fix", "success"]:
    """
    Conditional edge: determine if we should fix code or mark as success.
    
    Args:
        state: Current agent state
        
    Returns:
        "fix" to continue fixing, "success" to end
    """
    # Check if tests passed
    if state.get('test_results', {}).get('passed', False):
        state['success'] = True
        return "success"
    
    # Check if we've exceeded max attempts
    if state.get('fixes_attempted', 0) >= 5:
        logger.warning("Max fix attempts reached, giving up")
        return "success"
    
    # Check if confidence is too low
    if state.get('confidence', 1.0) < 0.1:
        logger.warning("Confidence too low, giving up")
        return "success"
    
    return "fix"


def build_agent_graph() -> StateGraph:
    """
    Build the agent workflow graph.
    
    Returns:
        Compiled StateGraph
    """
    # Create graph
    graph = StateGraph(AgentState)
    
    # Add nodes
    graph.add_node("analyze", analyze_requirements_node)
    graph.add_node("generate", generate_code_node)
    graph.add_node("test", test_node)
    graph.add_node("analyze_error", analyze_error_node)
    graph.add_node("fix", fix_code_node)
    
    # Add edges
    graph.add_edge("analyze", "generate")
    graph.add_edge("generate", "test")
    
    # Conditional edge: test -> fix or success
    graph.add_conditional_edges(
        "test",
        should_fix_or_succeed,
        {
            "fix": "analyze_error",
            "success": END
        }
    )
    
    graph.add_edge("analyze_error", "fix")
    graph.add_edge("fix", "test")
    
    # Set entry point
    graph.set_entry_point("analyze")
    
    return graph.compile()


def create_initial_state(requirements: str) -> AgentState:
    """
    Create initial agent state.
    
    Args:
        requirements: User requirements
        
    Returns:
        Initial AgentState
    """
    return {
        "requirements": requirements,
        "code": None,
        "errors": [],
        "fixes_attempted": 0,
        "test_results": None,
        "success": False,
        "iteration": 0,
        "confidence": 1.0,
        "previous_code_versions": []
    }
