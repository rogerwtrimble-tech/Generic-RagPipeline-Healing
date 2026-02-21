# ReAct Pattern for Self-Healing Agent

## Overview

The **reAct (Reasoning + Acting)** pattern enables agents to think through problems step-by-step and take actions based on observations.

## Pattern Flow

```
Thought: I need to understand the problem
Action: Analyze requirements
Observation: Requirements are X, Y, Z

Thought: What code structure will solve this?
Action: Generate boilerplate code
Observation: Code generated, needs testing

Thought: Does the code work?
Action: Run pytest
Observation: Test failed with error "NameError: name 'process' is not defined"

Thought: How do I fix this error?
Action: Analyze error and modify code
Observation: Code modified with import added

Thought: Does it work now?
Action: Run pytest again
Observation: All tests pass!

Thought: Solution is complete
Action: Complete
```

## Decision Tree

```
START
  │
  ├─→ Thought: What does the user want?
  │   └─→ Action: ANALYZE (read requirements)
  │
  ├─→ Thought: What code will solve this?
  │   └─→ Action: GENERATE_CODE
  │
  ├─→ Thought: Does the code work?
  │   └─→ Action: RUN_TESTS
  │       │
  │       ├─ YES → Success! Return code
  │       │
  │       └─ NO → Thought: Why did it fail?
  │           └─→ Action: ANALYZE_ERROR
  │               └─→ Action: FIX_CODE
  │               └─→ Loop back to RUN_TESTS
  │
  └─→ Loop counter: if max_iterations exceeded → STOP (partial solution)
```

## Agent vs. Script

### Script (Deterministic)
- Fixed sequence: A → B → C
- No adaptation to errors
- Fails on unexpected input

### Agent (Adaptive)
- Perceives: Takes input and observations
- Reasons: Decides what to do next
- Acts: Executes actions
- Loops: Repeats until goal achieved

## Key Characteristics

1. **Perceive**: Agent receives input (user query, error messages, test results)
2. **Reason**: Agent decides next action using LLM
3. **Act**: Agent executes action (write code, run tests, fix errors)
4. **Loop**: Agent repeats until success or termination condition

## Implementation

See `react_types.py` for the core data structures:
- `ActionType`: Enum of possible actions
- `AgentThought`: Represents reasoning
- `AgentAction`: Represents an action to take
- `AgentObservation`: Represents the result

## Example Usage

```python
from agents import ActionType, AgentThought, AgentAction, AgentObservation

# Agent thinks
thought = AgentThought(
    reasoning="The code needs to import the 'process' function",
    next_action=ActionType.FIX_CODE,
    confidence=0.85
)

# Agent acts
action = AgentAction(
    action_type=ActionType.FIX_CODE,
    params={"code": "import process\n..."}
)

# Agent observes
observation = AgentObservation(
    success=True,
    output="Code fixed successfully"
)
```

## Planning vs. Reactive

### Planning Agent
- Creates full plan upfront
- Executes steps sequentially
- Fragile if plan becomes invalid

### Reactive Agent (Used Here)
- No upfront plan
- Decides next step based on current state
- Adapts to unexpected issues
- Better for code generation with errors

## Termination Conditions

Agent stops when:
1. All tests pass (success)
2. Max iterations reached
3. Time limit exceeded
4. Same error repeats (stuck in loop)
5. Confidence too low
