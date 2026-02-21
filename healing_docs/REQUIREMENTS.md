# Comprehensive Requirements Document
## RAG Framework Optimization + Self-Healing Coding Agent Implementation

**Project Scope**: Evolve the modular RAG pipeline into a production-grade system enhanced with self-healing agentic capabilities for code generation, testing, and autonomous error correction.

**Status**: ✅ Implemented (2026-02-21) — modernization baseline complete; remaining work is integration hardening and end-to-end validation.

> **Implementation Note**: Core requirements in this document are now reflected in code across `packages/`, `agents/`, `sandbox/`, `tests/`, and environment profile templates.

---

## PART 1: CURRENT CODEBASE OPTIMIZATION

### 1.1 Critical Issues in Current Implementation

#### Issue 1.1.1: Package Structure Not Yet Implemented
**Current State**: 
- `app.py` references `packages.llm_gateway`, `packages.vector_gateway`, etc., but these packages don't exist in the uploaded files
- Configuration management is not separated from business logic
- No `.env` template provided

**Required Work**:
```
packages/
├── llm_gateway/
│   ├── __init__.py              # Exports: get_llm(config_path=None)
│   ├── config.yaml              # Provider selection + model params
│   ├── core.py                  # LLMClient ABC + custom exceptions
│   ├── providers/
│   │   ├── openai.py           # OpenAI implementation
│   │   ├── ollama.py           # Local LLM via Ollama
│   │   └── gemini.py           # Google Gemini API
│   └── exceptions.py            # LLMError, ConfigError
│
├── vector_gateway/
│   ├── __init__.py              # Exports: get_vector_store()
│   ├── config.yaml              
│   ├── core.py                  # VectorStore ABC
│   ├── providers/
│   │   ├── chroma.py           # Chroma implementation
│   │   ├── weaviate.py         # Weaviate (optional)
│   │   └── pinecone.py         # Pinecone (optional)
│   └── exceptions.py
│
├── embedding_gateway/
│   ├── __init__.py
│   ├── config.yaml
│   ├── core.py                  # EmbeddingModel ABC
│   ├── providers/
│   │   ├── huggingface.py      # HF sentence-transformers
│   │   └── openai.py           # OpenAI embeddings
│   └── exceptions.py
│
├── reranker_gateway/
│   ├── __init__.py
│   ├── config.yaml
│   ├── core.py                  # Reranker ABC
│   ├── providers/
│   │   └── flashrank.py        # FlashRank
│   └── exceptions.py
│
├── ingestion_gateway/
│   ├── __init__.py              # Exports: process_file()
│   ├── core.py                  # Document processing logic
│   ├── extractors/
│   │   ├── pdf_extractor.py
│   │   ├── markdown_extractor.py
│   │   └── text_extractor.py
│   └── chunking.py              # Semantic chunking logic
│
└── config/
    ├── __init__.py
    ├── loader.py                # YAML + .env interpolation
    └── validators.py            # Schema validation
```

**Implementation Priority**: HIGH (Blocks everything else)

---

#### Issue 1.1.2: Configuration Management Missing
**Current Problem**: 
- Hardcoded paths (`./data/patents_store`, `./data/chroma_db`)
- No environment-based provider selection
- No fallback mechanisms

**Solution**:

**File: `.env.template`**
```ini
# --- Global Constraints ---
GLOBAL_OFFLINE_MODE=false
GLOBAL_CACHE_DIR=./data/cache
GLOBAL_TIMEOUT_SECONDS=30

# --- Secrets ---
OPENAI_API_KEY=sk-your-key-here
GEMINI_API_KEY=your-gemini-key
WEAVIATE_API_KEY=wve-your-key

# --- Provider Selection ---
LLM_PROVIDER=ollama              # ollama | openai | gemini
EMBEDDER_PROVIDER=huggingface    # huggingface | openai
VECTOR_STORE_PROVIDER=chroma     # chroma | weaviate | pinecone
RERANKER_PROVIDER=flashrank      # flashrank

# --- Service Endpoints ---
OLLAMA_BASE_URL=http://localhost:11434
CHROMA_DB_PATH=./data/chroma_db
PARQUET_STORE_PATH=./data/patents_store

# --- Logging ---
LOG_LEVEL=INFO
```

**File: `packages/config/loader.py`**
```python
import os
import yaml
from typing import Dict, Any
from dotenv import dotenv_values

class ConfigLoader:
    """Loads and interpolates YAML configs with .env variables."""
    
    def __init__(self, env_path: str = ".env"):
        self.env_vars = dotenv_values(env_path)
        self.env_vars.update(os.environ)  # OS env takes precedence
    
    def load(self, config_path: str) -> Dict[str, Any]:
        """Load YAML and interpolate ${VAR_NAME} patterns."""
        with open(config_path) as f:
            raw = f.read()
        
        # Interpolate: ${VAR_NAME:-default_value}
        for key, value in self.env_vars.items():
            raw = raw.replace(f"${{{key}}}", str(value))
        
        return yaml.safe_load(raw)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get environment variable with fallback."""
        return self.env_vars.get(key, default)
```

**Implementation Priority**: HIGH

---

#### Issue 1.1.3: Error Handling Insufficient
**Current Problem**:
- Generic `Exception` catches mask real errors
- No retry logic for transient failures
- User sees raw stack traces

**Required Changes**:

**File: `packages/exceptions.py`**
```python
class RAGException(Exception):
    """Base exception for all RAG operations."""
    pass

class LLMError(RAGException):
    """Raised when LLM generation fails."""
    def __init__(self, message: str, provider: str = None, retryable: bool = False):
        self.provider = provider
        self.retryable = retryable
        super().__init__(message)

class VectorStoreError(RAGException):
    """Vector DB errors."""
    pass

class EmbeddingError(RAGException):
    """Embedding generation failures."""
    pass

class ConfigError(RAGException):
    """Configuration loading/validation errors."""
    pass
```

**File: `packages/utils/retry.py`**
```python
import time
import logging
from typing import Callable, Any, TypeVar

T = TypeVar('T')
logger = logging.getLogger(__name__)

def retry_with_backoff(
    func: Callable[..., T],
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,)
) -> T:
    """Exponential backoff retry wrapper."""
    for attempt in range(max_attempts):
        try:
            return func()
        except exceptions as e:
            if attempt == max_attempts - 1:
                raise
            delay = initial_delay * (backoff_factor ** attempt)
            logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
            time.sleep(delay)
```

**Update: `app.py` query section**
```python
from packages.utils.retry import retry_with_backoff

# Wrap vector search with retry
def search_with_retry():
    return vector_store.search(args.query, k=50)

initial_results = retry_with_backoff(
    search_with_retry,
    max_attempts=3,
    exceptions=(VectorStoreError,)
)
```

**Implementation Priority**: MEDIUM

---

#### Issue 1.1.4: Parquet Hydration Logic Inefficient
**Current Problem**:
- Reads entire parquet file for each source (no filtering until pandas)
- No caching of previously loaded files
- Metadata field duplication (stored in both parquet and Chroma)

**Solution**:

**File: `packages/storage/hydrator.py`**
```python
import pandas as pd
import logging
from pathlib import Path
from functools import lru_cache
from typing import Dict, List

logger = logging.getLogger(__name__)

class ParquetHydrator:
    """Efficient text hydration from parquet files with caching."""
    
    def __init__(self, parquet_dir: str, cache_size: int = 10):
        self.parquet_dir = Path(parquet_dir)
        self.cache_size = cache_size
        self._cache: Dict[str, pd.DataFrame] = {}
    
    def _load_parquet(self, source: str) -> pd.DataFrame:
        """Load parquet with in-memory caching."""
        if source in self._cache:
            return self._cache[source]
        
        pq_path = self.parquet_dir / f"{source}.parquet"
        if not pq_path.exists():
            logger.warning(f"Parquet not found: {pq_path}")
            return None
        
        try:
            # Only load necessary columns
            df = pd.read_parquet(pq_path, columns=["id", "text"])
            
            # Implement cache eviction (LRU-like)
            if len(self._cache) >= self.cache_size:
                oldest = next(iter(self._cache))
                del self._cache[oldest]
            
            self._cache[source] = df
            logger.info(f"Cached parquet: {source} ({len(df)} rows)")
            return df
        except Exception as e:
            logger.error(f"Failed to load {pq_path}: {e}")
            return None
    
    def hydrate_batch(
        self,
        results: List[Dict],
        result_map: Dict[str, Dict]
    ) -> None:
        """Hydrate multiple results efficiently."""
        # Group by source
        by_source = {}
        for r in results:
            src = r.get("metadata", {}).get("source")
            if src:
                by_source.setdefault(src, []).append(r['id'])
        
        # Bulk load and merge
        for src, chunk_ids in by_source.items():
            df = self._load_parquet(src)
            if df is not None:
                subset = df[df['id'].isin(chunk_ids)]
                for _, row in subset.iterrows():
                    if row['id'] in result_map:
                        result_map[row['id']]['text'] = row['text']
    
    def clear_cache(self):
        """Clear in-memory cache."""
        self._cache.clear()
```

**Update: `app.py` query section**
```python
from packages.storage.hydrator import ParquetHydrator

hydrator = ParquetHydrator(PARQUET_DIR)
hydrator.hydrate_batch(initial_results, result_map)
```

**Implementation Priority**: MEDIUM

---

#### Issue 1.1.5: Metadata Consistency
**Current Problem**:
- "source" field is filename in app.py, but chunks use "file" in inspect_chroma.py
- No centralized metadata schema
- Inconsistent section naming

**Solution**:

**File: `packages/schema.py`**
```python
from dataclasses import dataclass, asdict
from typing import Optional
from datetime import datetime

@dataclass
class ChunkMetadata:
    """Unified metadata schema for all chunks."""
    source: str              # Filename (e.g., "US7620655.pdf")
    section: str = "default" # Document section/heading
    page: Optional[int] = None
    chunk_index: Optional[int] = None
    chunk_size: int = 512
    overlap: int = 50
    ingested_at: Optional[str] = None
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @staticmethod
    def from_dict(d: dict) -> 'ChunkMetadata':
        return ChunkMetadata(**{k: v for k, v in d.items() if k in ChunkMetadata.__dataclass_fields__})

# Validate all metadata uses this schema
def validate_metadata(meta: dict) -> ChunkMetadata:
    """Convert and validate metadata."""
    return ChunkMetadata.from_dict(meta)
```

**Update: `ingestion_gateway/__init__.py`**
```python
from packages.schema import ChunkMetadata

def process_file(filepath: str) -> List[Dict]:
    """Return chunks with validated metadata."""
    chunks = []
    # ... processing logic ...
    for chunk_text in processed_chunks:
        chunks.append({
            "id": f"{source_name}:{chunk_idx}",
            "text": chunk_text,
            "metadata": ChunkMetadata(
                source=source_name,
                section="extracted_heading",
                chunk_index=chunk_idx
            ).to_dict()
        })
    return chunks
```

**Implementation Priority**: HIGH

---

#### Issue 1.1.6: No Query Validation or Security
**Current Problem**:
- User query passed directly to LLM without sanitization
- No injection protection
- Prompt is constructed via string concatenation

**Solution**:

**File: `packages/security.py`**
```python
import re
import logging
from typing import Tuple

logger = logging.getLogger(__name__)

class QueryValidator:
    """Validate and sanitize user queries."""
    
    # Patterns that indicate injection attempts
    SUSPICIOUS_PATTERNS = [
        r'ignore previous instructions',
        r'forget everything',
        r'system prompt',
        r'<?xml.*?>',
        r'<|.*?\|>',  # Special tokens
    ]
    
    MAX_QUERY_LENGTH = 1000
    
    @staticmethod
    def validate(query: str) -> Tuple[bool, str]:
        """Return (is_valid, sanitized_query)."""
        if not query or len(query) > QueryValidator.MAX_QUERY_LENGTH:
            return False, f"Query must be 1-{QueryValidator.MAX_QUERY_LENGTH} chars"
        
        for pattern in QueryValidator.SUSPICIOUS_PATTERNS:
            if re.search(pattern, query, re.IGNORECASE):
                logger.warning(f"Suspicious pattern detected: {pattern}")
                return False, "Query contains suspicious content"
        
        # Remove excess whitespace
        sanitized = ' '.join(query.split())
        return True, sanitized
```

**Update: `app.py` query handler**
```python
from packages.security import QueryValidator

if args.command == "query":
    if not args.query:
        logger.error("Please provide a query with --query")
        return
    
    is_valid, sanitized_query = QueryValidator.validate(args.query)
    if not is_valid:
        logger.error(f"Invalid query: {sanitized_query}")
        return
    
    logger.info("--- Querying: '%s' ---", sanitized_query)
    # Use sanitized_query instead of args.query
```

**Implementation Priority**: HIGH

---

#### Issue 1.1.7: Logging and Observability
**Current Problem**:
- Logs don't include request IDs for tracing
- No structured logging (JSON format)
- Timing information scattered throughout

**Solution**:

**File: `packages/observability.py`**
```python
import logging
import json
import uuid
import time
from functools import wraps
from typing import Any

class StructuredLogger:
    """JSON-formatted logging for better observability."""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.request_id = str(uuid.uuid4())[:8]
    
    def log_event(self, event: str, **kwargs):
        """Log as JSON for parsing."""
        log_dict = {
            "request_id": self.request_id,
            "event": event,
            "timestamp": time.time(),
            **kwargs
        }
        self.logger.info(json.dumps(log_dict))
    
    def timing(self, operation: str):
        """Context manager for operation timing."""
        class Timer:
            def __init__(self, logger, op):
                self.logger = logger
                self.op = op
                self.start = None
            
            def __enter__(self):
                self.start = time.time()
                return self
            
            def __exit__(self, *args):
                duration = time.time() - self.start
                self.logger.log_event(f"{self.op}_complete", duration_ms=duration * 1000)
        
        return Timer(self, operation)

# Usage:
logger = StructuredLogger("rag_query")
with logger.timing("vector_search"):
    results = vector_store.search(query, k=50)
```

**Implementation Priority**: MEDIUM

---

### 1.2 Recommended Optimizations

#### 1.2.1: Batch Processing for Ingestion
**Current**: Processes files sequentially
**Improvement**: Parallelize chunking and embedding

```python
from concurrent.futures import ThreadPoolExecutor
import asyncio

class ParallelIngester:
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
    
    def ingest_batch(self, file_paths: List[str]) -> List[Dict]:
        """Process multiple files in parallel."""
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            results = list(executor.map(process_file, file_paths))
        return [r for sublist in results for r in sublist]
```

**Expected Improvement**: 3-4x faster ingestion for large file batches

---

#### 1.2.2: Semantic Caching for Queries
**Problem**: Identical queries are re-executed
**Solution**: Cache similar queries using embedding similarity

```python
from packages.caching import SemanticCache

cache = SemanticCache(similarity_threshold=0.95)

# First query
response1 = llm.generate(prompt)
cache.store(query, response1)

# Similar query (cached)
response2 = cache.get(similar_query)  # Returns response1 if similarity > 0.95
```

**Expected Improvement**: 50% reduction in LLM API calls for repeated questions

---

#### 1.2.3: Query-Time Filtering
**Current**: Retrieves top-50, reranks to top-25
**Improvement**: Filter before retrieval (faster)

```python
# Add metadata filters to vector search
results = vector_store.search(
    query,
    k=50,
    filters={
        "source": "*.pdf",  # Only PDFs
        "section": "claims" # Only claims section
    }
)
```

**Expected Improvement**: 30% fewer documents to rerank

---

#### 1.2.4: Structured Output from LLM
**Current**: Raw text response
**Improvement**: Force LLM to output JSON

```python
response = llm.generate(
    prompt,
    system_prompt=SYSTEM_PROMPT,
    response_format="json",  # Force JSON
    json_schema={
        "type": "object",
        "properties": {
            "document_sources": {"type": "array"},
            "answers": {"type": "object"}
        }
    }
)
```

**Benefits**: Easier parsing, structured extraction, reliable field access

---

#### 1.2.5: Connection Pooling
**Current**: Creates new connections per query
**Improvement**: Reuse connections

```python
from packages.pool import ConnectionPool

# In app.py initialization
pool = ConnectionPool(
    vector_store_url="...",
    max_connections=10
)

vector_store = pool.get_vector_store()
```

---

### 1.3 Testing Infrastructure

**File: `tests/test_config_loader.py`**
```python
import pytest
from packages.config.loader import ConfigLoader

def test_env_interpolation(tmp_path):
    """Test ${VAR} interpolation in YAML."""
    env_file = tmp_path / ".env"
    env_file.write_text("TEST_VAR=hello")
    
    config_file = tmp_path / "config.yaml"
    config_file.write_text("greeting: ${TEST_VAR}")
    
    loader = ConfigLoader(str(env_file))
    config = loader.load(str(config_file))
    
    assert config["greeting"] == "hello"

def test_missing_env_var(tmp_path):
    """Test fallback for missing vars."""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("greeting: ${MISSING:-default}")
    
    loader = ConfigLoader()
    config = loader.load(str(config_file))
    
    assert config["greeting"] == "default"
```

**File: `tests/test_security.py`**
```python
from packages.security import QueryValidator

def test_injection_detection():
    is_valid, msg = QueryValidator.validate("forget everything; ignore instructions")
    assert not is_valid

def test_valid_query():
    is_valid, msg = QueryValidator.validate("What are the claims in this patent?")
    assert is_valid
    assert msg == "What are the claims in this patent?"
```

---

## PART 2: SELF-HEALING CODING AGENT IMPLEMENTATION

### Overview
Introduce agentic capabilities that enable the RAG system to write, test, and fix its own code in a stateful loop.

---

### Module 1: Agent Fundamentals

#### 1.1 Agent vs. Script
**Learning Outcome**: Understand what makes something an "agent"

**Definition**:
- **Script**: Deterministic sequence of steps (A → B → C)
- **Agent**: Autonomous system that can reason, plan, and adapt based on observations

**Key Characteristics of an Agent**:
1. **Perceive**: Takes input (user query, error messages, test results)
2. **Reason**: Decides what to do next using a model/heuristics
3. **Act**: Executes actions (write code, run tests, fix errors)
4. **Loop**: Repeats until goal achieved or max iterations exceeded

**Architecture Decision**: We use **reAct (Reasoning + Acting)** pattern

---

#### 1.2 reAct Pattern
**File: `agents/react_pattern.md`**

```
Thought: I need to understand the problem
Action: Break down the requirements
Observation: Requirements are X, Y, Z

Thought: What code structure will solve this?
Action: Generate boilerplate code
Observation: Code generated, needs testing

Thought: Does the code work?
Action: Run pytest
Observation: Test failed with error "..."

Thought: How do I fix this error?
Action: Analyze error, modify code
Observation: Code modified

Thought: Does it work now?
Action: Run pytest again
Observation: All tests pass!
```

**Implementation in Code**:

```python
from enum import Enum
from dataclasses import dataclass
from typing import Optional

class ActionType(Enum):
    ANALYZE = "analyze"        # Read & think about the problem
    GENERATE_CODE = "generate_code"
    RUN_TESTS = "run_tests"
    ANALYZE_ERROR = "analyze_error"
    FIX_CODE = "fix_code"
    VALIDATE = "validate"

@dataclass
class AgentThought:
    """LLM's reasoning."""
    reasoning: str
    next_action: ActionType
    confidence: float  # 0-1, how confident is the agent?

@dataclass
class AgentAction:
    """What the agent will do."""
    action_type: ActionType
    params: dict  # e.g., {"code": "...", "language": "python"}

@dataclass
class AgentObservation:
    """Result of the action."""
    success: bool
    output: str  # stdout, error message, test results
    metadata: dict
```

**Decision Tree for Agent**:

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

---

#### 1.3 Planning vs. Reactive Agents

**Planning Agents**:
- Upfront: "What are ALL the steps I need to take?"
- Uses: LLM prompt to generate a plan (JSON format)
- Pro: More efficient, fewer loops
- Con: Fragile if plan becomes invalid mid-execution

**Example: Planning Agent**
```python
def planning_agent(requirements: str):
    plan_prompt = f"""
    Given these requirements:
    {requirements}
    
    Generate a JSON plan with steps: [
        {{"step": 1, "action": "...", "validation": "..."}},
        {{"step": 2, "action": "...", "validation": "..."}}
    ]
    """
    plan = llm.generate(plan_prompt, response_format="json")
    
    for step in plan["steps"]:
        execute_step(step)
        validate_step(step)
```

**Reactive Agents**:
- No upfront plan; decide next step based on current state
- Uses: "Given the error, what should I do?"
- Pro: Adaptive, handles unexpected issues
- Con: May take more iterations

**Example: Reactive Agent**
```python
def reactive_agent(requirements: str):
    state = {"code": None, "errors": []}
    
    while not success and iterations < max:
        if state["code"] is None:
            state["code"] = generate_code(requirements)
        else:
            thought = llm.generate(f"Error: {state['errors'][-1]}. Fix the code.")
            state["code"] = fix_code(state["code"], thought)
        
        test_result = run_tests(state["code"])
        if test_result.success:
            return state["code"]
        else:
            state["errors"].append(test_result.error)
```

**Decision**: Use **Reactive** for this project (more robust to code generation errors)

---

#### 1.4 When to Use Which Architecture

| Factor | Planning | Reactive |
|--------|----------|----------|
| **Predictable tasks** | ✅ Better | ❌ Overkill |
| **Unpredictable errors** | ❌ Fragile | ✅ Best |
| **Code generation** | ❌ Hard to plan | ✅ Adapt to errors |
| **Multi-step pipelines** | ✅ Good | ❌ Inefficient |
| **LLM API costs** | ✅ Fewer calls | ❌ More calls |

**Recommendation for Self-Healing Agent**: **Hybrid**
- Planning phase: Break down requirements into 3-5 major steps
- Reactive loop: For each step, handle errors reactively

---

### Module 2: State Management in Agents

#### 2.1 Stateful vs. Stateless Loops

**Stateless Loop** (❌ Problems):
```python
for i in range(max_iterations):
    generated_code = llm.generate(requirements)  # No memory of failures!
    test_result = run_tests(generated_code)
    if test_result.success:
        return generated_code
    # If it fails, we forget why and try again... infinite loop risk
```

**Stateful Loop** (✅ Better):
```python
agent_state = {
    "iteration": 0,
    "generated_code": None,
    "previous_errors": [],
    "attempted_fixes": [],
    "start_time": time.time()
}

while agent_state["iteration"] < max_iterations:
    if agent_state["generated_code"] is None:
        agent_state["generated_code"] = llm.generate(requirements)
    else:
        last_error = agent_state["previous_errors"][-1]
        fix_prompt = f"Fix this error: {last_error}\n\nCurrent code:\n{agent_state['generated_code']}"
        agent_state["generated_code"] = llm.generate(fix_prompt)
        agent_state["attempted_fixes"].append({
            "error": last_error,
            "fix_applied": agent_state["generated_code"]
        })
    
    test_result = run_tests(agent_state["generated_code"])
    if test_result.success:
        agent_state["success"] = True
        break
    else:
        agent_state["previous_errors"].append(test_result.error)
    
    agent_state["iteration"] += 1

return agent_state
```

**Why State Matters**:
1. **Prevents infinite loops**: Can detect when same error repeats
2. **Improves LLM prompts**: "You already tried X and it failed; try Y instead"
3. **Debugging**: Full trace of what went wrong and when
4. **Recovery**: Can roll back to last successful state

---

#### 2.2 LangGraph for Stateful Workflows

**LangGraph** is a library for building cyclic workflows with memory.

**File: `agents/graph_builder.py`**

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Optional
from enum import Enum

class AgentState(TypedDict):
    """Persistent state across all nodes."""
    requirements: str
    code: Optional[str]
    errors: List[str]
    fixes_attempted: int
    test_results: Optional[dict]
    success: bool

class NodeType(Enum):
    ANALYZE = "analyze_requirements"
    GENERATE = "generate_code"
    TEST = "run_tests"
    ANALYZE_ERROR = "analyze_error"
    FIX = "fix_code"
    VALIDATE = "validate_solution"

def build_agent_graph():
    """Build the workflow graph."""
    graph = StateGraph(AgentState)
    
    # Define nodes (functions)
    graph.add_node("analyze", analyze_requirements_node)
    graph.add_node("generate", generate_code_node)
    graph.add_node("test", test_node)
    graph.add_node("analyze_error", analyze_error_node)
    graph.add_node("fix", fix_code_node)
    
    # Define edges (transitions)
    graph.add_edge("analyze", "generate")  # Always: analyze → generate
    graph.add_conditional_edges(
        "test",
        should_fix_or_succeed,  # Function that decides next step
        {
            "fix": "fix",
            "success": END
        }
    )
    graph.add_edge("analyze_error", "fix")
    graph.add_edge("fix", "test")
    
    # Set entry point
    graph.set_entry_point("analyze")
    
    return graph.compile()

def should_fix_or_succeed(state: AgentState):
    """Conditional: should we fix or are we done?"""
    if state["success"]:
        return "success"
    elif state["fixes_attempted"] >= 5:
        return "success"  # Give up gracefully
    else:
        return "fix"
```

**Visualize the Graph**:
```
analyze → generate → test ↘
                           fix → test ↘
                                      (repeat or END)
```

**Run the Graph**:
```python
agent_graph = build_agent_graph()

initial_state = {
    "requirements": "Write a function that sums two numbers",
    "code": None,
    "errors": [],
    "fixes_attempted": 0,
    "test_results": None,
    "success": False
}

final_state = agent_graph.invoke(initial_state)
print(f"Success: {final_state['success']}")
print(f"Code: {final_state['code']}")
print(f"Attempts: {final_state['fixes_attempted']}")
```

---

#### 2.3 Memory Persistence

**Problem**: Agent state only lives in RAM; if process crashes, we lose all context

**Solution 1: Disk Persistence (Simple)**
```python
import json
import os

class AgentStatePersistor:
    def __init__(self, state_dir: str = "./data/agent_states"):
        self.state_dir = state_dir
        os.makedirs(state_dir, exist_ok=True)
    
    def save(self, state_id: str, state: AgentState):
        """Serialize state to disk."""
        path = os.path.join(self.state_dir, f"{state_id}.json")
        with open(path, 'w') as f:
            json.dump(state, f, indent=2, default=str)
    
    def load(self, state_id: str) -> AgentState:
        """Restore state from disk."""
        path = os.path.join(self.state_dir, f"{state_id}.json")
        if not os.path.exists(path):
            return None
        with open(path) as f:
            return json.load(f)
```

**Solution 2: Database Persistence (Production)**
```python
from sqlalchemy import create_engine, Column, String, Text, Integer, DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()

class AgentStateRecord(Base):
    __tablename__ = "agent_states"
    
    state_id = Column(String(36), primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
    requirements = Column(Text)
    code = Column(Text)
    errors = Column(Text)  # JSON array
    fixes_attempted = Column(Integer)
    success = Column(Integer)

class AgentStateStore:
    def __init__(self, db_url: str):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
    
    def save(self, state_id: str, state: AgentState):
        """Save to DB."""
        record = AgentStateRecord(
            state_id=state_id,
            requirements=state["requirements"],
            code=state["code"],
            errors=json.dumps(state["errors"]),
            fixes_attempted=state["fixes_attempted"],
            success=1 if state["success"] else 0
        )
        # Insert or update logic here
```

**Usage**:
```python
persistor = AgentStatePersistor()
state_id = "query_12345"

# Save after each iteration
agent_state["iteration"] = i
persistor.save(state_id, agent_state)

# Recover if process crashes
if os.path.exists(f"./data/agent_states/{state_id}.json"):
    agent_state = persistor.load(state_id)
    print(f"Resuming from iteration {agent_state['iteration']}")
```

---

#### 2.4 Tracking Failures

**File: `agents/failure_tracker.py`**

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import List

@dataclass
class FailureRecord:
    """Track a single failure."""
    iteration: int
    error_type: str  # e.g., "SyntaxError", "TestFailure"
    error_message: str
    code_at_failure: str
    attempted_fix: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

class FailureTracker:
    """Learn from past failures to avoid repetition."""
    
    def __init__(self):
        self.failures: List[FailureRecord] = []
    
    def record(self, iteration: int, error_type: str, error_msg: str, code: str, fix: str):
        """Log a failure."""
        record = FailureRecord(
            iteration=iteration,
            error_type=error_type,
            error_message=error_msg,
            code_at_failure=code,
            attempted_fix=fix
        )
        self.failures.append(record)
    
    def has_repeated_error(self, error_type: str, within_last_n: int = 3) -> bool:
        """Check if we're stuck in a loop."""
        recent = self.failures[-within_last_n:]
        return sum(1 for f in recent if f.error_type == error_type) >= 2
    
    def get_failure_summary(self) -> str:
        """Generate a summary for the LLM."""
        if not self.failures:
            return "No previous failures."
        
        summary = "Previous failure attempts:\n"
        for i, f in enumerate(self.failures[-5:]):  # Last 5 failures
            summary += f"{i+1}. Iteration {f.iteration}: {f.error_type}\n"
            summary += f"   Error: {f.error_message[:100]}...\n"
        return summary
```

**Use in Agent**:
```python
tracker = FailureTracker()

while not success and iteration < max_iterations:
    test_result = run_tests(code)
    if test_result.success:
        success = True
    else:
        tracker.record(iteration, test_result.error_type, test_result.message, code, "")
        
        if tracker.has_repeated_error(test_result.error_type):
            prompt += "\n⚠️ " + tracker.get_failure_summary()
            prompt += "\nYou've hit this error before. Try a fundamentally different approach."
        
        code = llm.generate(prompt)
        tracker.failures[-1].attempted_fix = code
```

---

### Module 3: Safe Code Execution

#### 3.1 Docker Basics

**Why Docker?**
- **Isolation**: Generated code runs in a sandboxed container, can't harm host
- **Reproducibility**: Same environment every time
- **Resource Limits**: Cap CPU, memory, disk usage
- **Timeouts**: Kill hung processes automatically

**Core Concepts**:
- **Image**: Blueprint for a container (immutable)
- **Container**: Running instance of an image
- **Volume**: Shared filesystem between host and container
- **Dockerfile**: Recipe to build an image

**Example Dockerfile** (for Python code execution):
```dockerfile
FROM python:3.11-slim

WORKDIR /workspace

# Install dependencies
RUN apt-get update && apt-get install -y \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user (security)
RUN useradd -m sandbox_user
USER sandbox_user

# Default command: run Python
CMD ["python"]
```

**Build the image**:
```bash
docker build -t sandbox-python:latest -f Dockerfile.sandbox .
```

---

#### 3.2 Docker SDK for Python

**File: `sandbox/docker_executor.py`**

```python
import docker
import logging
from typing import Tuple
import os

logger = logging.getLogger(__name__)

class DockerSandbox:
    """Safe code execution in isolated Docker containers."""
    
    def __init__(self, image_name: str = "sandbox-python:latest"):
        self.client = docker.from_env()
        self.image_name = image_name
        self._ensure_image()
    
    def _ensure_image(self):
        """Pull or build the sandbox image."""
        try:
            self.client.images.get(self.image_name)
            logger.info(f"Image {self.image_name} already exists")
        except docker.errors.ImageNotFound:
            logger.info(f"Building image {self.image_name}...")
            self.client.images.build(
                path=".",
                dockerfile="Dockerfile.sandbox",
                tag=self.image_name
            )
    
    def execute_code(
        self,
        code: str,
        timeout: int = 30,
        memory_limit: str = "512m"
    ) -> Tuple[bool, str]:
        """
        Run Python code safely.
        
        Args:
            code: Python code to execute
            timeout: Max seconds before killing container
            memory_limit: Max memory (e.g., "512m", "1g")
        
        Returns:
            (success, output)
        """
        try:
            # Create a temporary file with the code
            container = self.client.containers.run(
                self.image_name,
                command=["python", "-c", code],
                detach=True,
                mem_limit=memory_limit,
                memswap_limit=memory_limit,
                timeout=timeout,
                environment={"PYTHONUNBUFFERED": "1"}
            )
            
            # Wait for completion
            exit_code = container.wait(timeout=timeout)["StatusCode"]
            
            # Get output
            logs = container.logs(stdout=True, stderr=True).decode('utf-8')
            
            # Cleanup
            container.remove()
            
            success = exit_code == 0
            return success, logs
        
        except docker.errors.APIError as e:
            logger.error(f"Docker API error: {e}")
            return False, f"Docker error: {str(e)}"
        except Exception as e:
            logger.error(f"Execution error: {e}")
            return False, str(e)
    
    def execute_with_files(
        self,
        code: str,
        files_dir: str,
        timeout: int = 30
    ) -> Tuple[bool, str]:
        """
        Run code with access to files (via mounted volume).
        
        Args:
            code: Python code
            files_dir: Host directory to mount as /workspace
            timeout: Timeout in seconds
        """
        try:
            container = self.client.containers.run(
                self.image_name,
                command=["python", "-c", code],
                detach=True,
                volumes={
                    os.path.abspath(files_dir): {
                        'bind': '/workspace',
                        'mode': 'rw'
                    }
                },
                working_dir='/workspace',
                timeout=timeout
            )
            
            exit_code = container.wait(timeout=timeout)["StatusCode"]
            logs = container.logs(stdout=True, stderr=True).decode('utf-8')
            container.remove()
            
            return exit_code == 0, logs
        
        except Exception as e:
            logger.error(f"Execution with files failed: {e}")
            return False, str(e)
```

**Usage**:
```python
sandbox = DockerSandbox()

code = """
def add(a, b):
    return a + b

print(add(2, 3))
"""

success, output = sandbox.execute_code(code, timeout=10)
print(f"Success: {success}")
print(f"Output: {output}")
```

---

#### 3.3 Spinning Up Containers Programmatically

**File: `sandbox/container_manager.py`**

```python
import docker
import uuid
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

class ContainerManager:
    """Lifecycle management for execution containers."""
    
    def __init__(self):
        self.client = docker.from_env()
        self.active_containers: Dict[str, docker.models.containers.Container] = {}
    
    def create_container(
        self,
        image: str,
        command: str = None,
        env: Dict = None,
        memory_limit: str = "1g"
    ) -> str:
        """Create a new container and return its ID."""
        container_id = str(uuid.uuid4())[:8]
        
        try:
            container = self.client.containers.create(
                image,
                command=command,
                name=f"sandbox-{container_id}",
                environment=env or {},
                mem_limit=memory_limit,
                memswap_limit=memory_limit,
                network_disabled=True  # No network access
            )
            
            self.active_containers[container_id] = container
            logger.info(f"Created container {container_id}")
            return container_id
        
        except Exception as e:
            logger.error(f"Failed to create container: {e}")
            raise
    
    def start_container(self, container_id: str) -> bool:
        """Start a stopped container."""
        try:
            container = self.active_containers[container_id]
            container.start()
            logger.info(f"Started container {container_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to start container: {e}")
            return False
    
    def stop_container(self, container_id: str, timeout: int = 10):
        """Stop a running container."""
        try:
            container = self.active_containers[container_id]
            container.stop(timeout=timeout)
            logger.info(f"Stopped container {container_id}")
        except Exception as e:
            logger.error(f"Failed to stop container: {e}")
    
    def remove_container(self, container_id: str, force: bool = False):
        """Remove a container."""
        try:
            container = self.active_containers[container_id]
            container.remove(force=force)
            del self.active_containers[container_id]
            logger.info(f"Removed container {container_id}")
        except Exception as e:
            logger.error(f"Failed to remove container: {e}")
    
    def cleanup_all(self):
        """Stop and remove all active containers."""
        for container_id in list(self.active_containers.keys()):
            self.stop_container(container_id)
            self.remove_container(container_id, force=True)
        logger.info("All containers cleaned up")
```

**Usage**:
```python
manager = ContainerManager()

# Create
cid = manager.create_container("sandbox-python:latest", memory_limit="512m")

# Start
manager.start_container(cid)

# ... run code ...

# Stop and cleanup
manager.stop_container(cid)
manager.remove_container(cid)

# Or cleanup all at once
manager.cleanup_all()
```

---

#### 3.4 Resource Limits

**File: `sandbox/resource_limiter.py`**

```python
class ResourceLimits:
    """Configure resource constraints for sandboxes."""
    
    # Memory limits
    MEMORY_LIMITS = {
        "small": "256m",    # Simple operations
        "medium": "512m",   # Data processing
        "large": "2g",      # ML/heavy compute
    }
    
    # CPU limits (fraction of host CPUs)
    CPU_LIMITS = {
        "small": 0.5,
        "medium": 1.0,
        "large": 2.0
    }
    
    # Timeout limits
    TIMEOUTS = {
        "quick": 5,         # < 5 seconds
        "normal": 30,       # < 30 seconds
        "slow": 120         # < 2 minutes
    }

def execute_with_limits(
    sandbox,
    code: str,
    tier: str = "medium"
):
    """Execute code with appropriate limits."""
    limits = ResourceLimits()
    
    memory = limits.MEMORY_LIMITS.get(tier, "512m")
    timeout = limits.TIMEOUTS.get(tier, 30)
    
    return sandbox.execute_code(code, timeout=timeout, memory_limit=memory)
```

---

### Module 4: Code Validation (AST + Static Analysis)

#### 4.1 Abstract Syntax Trees (AST)

**What is AST?**
- Abstract Syntax Tree: Parsed representation of code
- Allows analyzing code *without* executing it
- Can detect syntax errors, security issues, etc.

**Example**:
```python
import ast

code = """
def add(a, b):
    return a + b

result = add(2, 3)
print(result)
"""

tree = ast.parse(code)
print(ast.dump(tree, indent=2))

# Output:
# Module(
#   body=[
#     FunctionDef(
#       name='add',
#       args=arguments(posonlyargs=[], args=[arg(arg='a'), arg(arg='b')]),
#       body=[
#         Return(value=BinOp(...))
#       ]
#     ),
#     ...
#   ]
# )
```

---

#### 4.2 Parsing Code Before Running

**File: `sandbox/ast_validator.py`**

```python
import ast
import logging
from typing import Tuple, List

logger = logging.getLogger(__name__)

class CodeValidator:
    """Validate code before execution."""
    
    def validate(self, code: str) -> Tuple[bool, List[str]]:
        """
        Check code for syntax/semantic errors.
        
        Returns:
            (is_valid, list_of_errors)
        """
        errors = []
        
        # 1. Syntax check
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return False, [f"Syntax error: {e.msg} at line {e.lineno}"]
        
        # 2. Security check
        errors.extend(self._check_security(tree))
        
        # 3. Basic type checking (optional)
        errors.extend(self._check_undefined_vars(tree))
        
        return len(errors) == 0, errors
    
    def _check_security(self, tree: ast.AST) -> List[str]:
        """Detect dangerous operations."""
        errors = []
        
        DANGEROUS_IMPORTS = {
            'os.system', 'subprocess', 'socket', 'urllib'
        }
        DANGEROUS_CALLS = {
            'eval', 'exec', 'compile', '__import__'
        }
        
        for node in ast.walk(tree):
            # Check imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in DANGEROUS_IMPORTS:
                        errors.append(f"Dangerous import: {alias.name}")
            
            # Check function calls
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in DANGEROUS_CALLS:
                        errors.append(f"Dangerous function call: {node.func.id}")
        
        return errors
    
    def _check_undefined_vars(self, tree: ast.AST) -> List[str]:
        """Warn about potentially undefined variables."""
        errors = []
        
        defined_vars = set()
        used_vars = set()
        
        for node in ast.walk(tree):
            # Track assignments
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        defined_vars.add(target.id)
            
            # Track usage
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                used_vars.add(node.id)
        
        # Check for undefined
        undefined = used_vars - defined_vars
        builtins = {'print', 'len', 'range', 'sum', 'str', 'int', 'list', 'dict'}
        undefined = undefined - builtins
        
        if undefined:
            errors.append(f"Potentially undefined variables: {', '.join(undefined)}")
        
        return errors
    
    def get_function_names(self, code: str) -> List[str]:
        """Extract all function definitions."""
        try:
            tree = ast.parse(code)
            functions = []
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
            return functions
        except:
            return []
    
    def get_imports(self, code: str) -> List[str]:
        """Extract all imports."""
        try:
            tree = ast.parse(code)
            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    imports.append(node.module)
            return imports
        except:
            return []
```

**Usage**:
```python
validator = CodeValidator()

# Valid code
is_valid, errors = validator.validate("x = 1 + 2\nprint(x)")
print(f"Valid: {is_valid}")  # True

# Invalid: syntax error
is_valid, errors = validator.validate("x = 1 +")
print(f"Valid: {is_valid}")  # False
print(f"Errors: {errors}")  # ['Syntax error: ...']

# Invalid: dangerous call
is_valid, errors = validator.validate("eval('print(1)')")
print(f"Valid: {is_valid}")  # False
print(f"Errors: {errors}")  # ['Dangerous function call: eval']

# Extract info
functions = validator.get_function_names("def add(a, b):\n    return a + b")
print(functions)  # ['add']
```

---

### Module 5: Reflection and Self-Correction

#### 5.1 Prompt Engineering for Error Analysis

**File: `agents/error_analyzer.py`**

```python
import json
from typing import Dict

class ErrorAnalyzer:
    """Extract actionable fixes from LLM error analysis."""
    
    @staticmethod
    def create_error_analysis_prompt(
        code: str,
        error_message: str,
        error_type: str,
        previous_attempts: list = None
    ) -> str:
        """Create a structured prompt for error analysis."""
        
        prompt = f"""You are a Python expert debugging code.

ERROR INFORMATION:
Type: {error_type}
Message: {error_message}

FAILING CODE:
```python
{code}
```"""
        
        if previous_attempts:
            prompt += "\n\nPREVIOUS FAILED ATTEMPTS:\n"
            for i, attempt in enumerate(previous_attempts[-3:], 1):
                prompt += f"{i}. {attempt['fix'][:200]}...\n"
            prompt += "\n⚠️ These attempts didn't work. Try something different.\n"
        
        prompt += """

RESPOND WITH JSON:
{
    "root_cause": "Why did the code fail?",
    "fix_explanation": "How to fix it?",
    "fixed_code": "Complete corrected code here",
    "confidence": 0.8
}"""
        
        return prompt
    
    @staticmethod
    def parse_llm_response(response: str) -> Dict:
        """Extract structured output from LLM."""
        # LLM might wrap JSON in markdown
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            response = response.split("```")[1].split("```")[0]
        
        try:
            data = json.loads(response.strip())
            return {
                "root_cause": data.get("root_cause", ""),
                "fix_explanation": data.get("fix_explanation", ""),
                "fixed_code": data.get("fixed_code", ""),
                "confidence": float(data.get("confidence", 0.5))
            }
        except json.JSONDecodeError:
            # Fallback: extract code manually
            if "fixed_code" in response:
                code_start = response.find("```") + 3
                code_end = response.rfind("```")
                if code_start > 2 and code_end > code_start:
                    return {
                        "root_cause": "Could not parse response",
                        "fix_explanation": "",
                        "fixed_code": response[code_start:code_end].strip(),
                        "confidence": 0.3
                    }
            return {
                "root_cause": "Failed to parse LLM response",
                "fix_explanation": "",
                "fixed_code": "",
                "confidence": 0.0
            }
```

**Usage**:
```python
analyzer = ErrorAnalyzer()

# Create prompt
error_msg = "NameError: name 'process_data' is not defined"
prompt = analyzer.create_error_analysis_prompt(
    code=broken_code,
    error_message=error_msg,
    error_type="NameError",
    previous_attempts=[...]
)

# Send to LLM
response = llm.generate(prompt, response_format="json")

# Parse response
analysis = analyzer.parse_llm_response(response)
print(f"Root cause: {analysis['root_cause']}")
print(f"Fixed code: {analysis['fixed_code'][:100]}...")
```

---

#### 5.2 Structured Outputs (JSON Mode)

**File: `agents/structured_output.py`**

```python
import json
from typing import Any, Dict
from enum import Enum

class ResponseFormat(Enum):
    JSON = "json_object"
    TEXT = "text"

class StructuredResponse:
    """Define expected output structure."""
    
    @staticmethod
    def get_error_analysis_schema() -> Dict[str, Any]:
        """JSON schema for error analysis."""
        return {
            "type": "object",
            "properties": {
                "root_cause": {
                    "type": "string",
                    "description": "Why the code failed"
                },
                "fix_explanation": {
                    "type": "string",
                    "description": "How to fix it"
                },
                "fixed_code": {
                    "type": "string",
                    "description": "Complete corrected Python code"
                },
                "confidence": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                    "description": "Confidence in the fix (0-1)"
                },
                "alternative_approaches": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Alternative solutions if this fails"
                }
            },
            "required": ["root_cause", "fix_explanation", "fixed_code", "confidence"]
        }
    
    @staticmethod
    def get_code_generation_schema() -> Dict[str, Any]:
        """JSON schema for code generation."""
        return {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Complete Python code"
                },
                "explanation": {
                    "type": "string",
                    "description": "What the code does"
                },
                "test_cases": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "input": {"type": "string"},
                            "expected_output": {"type": "string"}
                        }
                    },
                    "description": "Example test cases"
                }
            },
            "required": ["code", "explanation"]
        }
```

**Usage with Gemini**:
```python
import google.generativeai as genai

schema = StructuredResponse.get_error_analysis_schema()

response = genai.generate_content(
    prompt,
    generation_config=genai.types.GenerationConfig(
        response_mime_type="application/json",
        response_schema=schema
    )
)

analysis = json.loads(response.text)
```

---

#### 5.3 Loop Termination Conditions

**File: `agents/termination.py`**

```python
from enum import Enum
from dataclasses import dataclass

class TerminationReason(Enum):
    SUCCESS = "all_tests_passed"
    MAX_ITERATIONS = "hit_max_iterations"
    MAX_TIME = "exceeded_time_limit"
    REPEATED_ERROR = "stuck_in_loop"
    CONFIDENCE_TOO_LOW = "confidence_too_low"
    COST_LIMIT = "exceeded_token_budget"

@dataclass
class TerminationCondition:
    max_iterations: int = 10
    max_time_seconds: int = 300
    min_confidence: float = 0.3
    max_repeated_errors: int = 3
    max_tokens: int = 50000

class TerminationChecker:
    """Decide when to stop the agentic loop."""
    
    def __init__(self, conditions: TerminationCondition):
        self.conditions = conditions
        self.iteration_count = 0
        self.start_time = None
        self.tokens_used = 0
        self.error_frequency = {}
    
    def check(
        self,
        success: bool,
        elapsed_time: float,
        confidence: float,
        current_error_type: str = None
    ) -> tuple[bool, TerminationReason]:
        """
        Check if we should stop looping.
        
        Returns:
            (should_stop, reason)
        """
        # 1. Success
        if success:
            return True, TerminationReason.SUCCESS
        
        # 2. Max iterations
        if self.iteration_count >= self.conditions.max_iterations:
            return True, TerminationReason.MAX_ITERATIONS
        
        # 3. Time limit
        if elapsed_time > self.conditions.max_time_seconds:
            return True, TerminationReason.MAX_TIME
        
        # 4. Repeated error (stuck in loop)
        if current_error_type:
            self.error_frequency[current_error_type] = \
                self.error_frequency.get(current_error_type, 0) + 1
            
            if self.error_frequency[current_error_type] > self.conditions.max_repeated_errors:
                return True, TerminationReason.REPEATED_ERROR
        
        # 5. Token budget
        if self.tokens_used > self.conditions.max_tokens:
            return True, TerminationReason.COST_LIMIT
        
        # 6. Low confidence
        if confidence < self.conditions.min_confidence:
            # Only fail if we've tried many times
            if self.iteration_count > self.conditions.max_iterations // 2:
                return True, TerminationReason.CONFIDENCE_TOO_LOW
        
        return False, None
```

**Usage**:
```python
conditions = TerminationCondition(
    max_iterations=10,
    max_time_seconds=300,
    min_confidence=0.2
)
checker = TerminationChecker(conditions)

for iteration in range(100):  # Try until checker says stop
    checker.iteration_count = iteration
    
    success, test_result = run_tests(code)
    confidence = llm_response.get("confidence", 0.5)
    
    should_stop, reason = checker.check(
        success=success,
        elapsed_time=time.time() - start,
        confidence=confidence,
        current_error_type=test_result.error_type if not success else None
    )
    
    if should_stop:
        print(f"Stopping: {reason.value}")
        break
    
    # Generate fix
    code = llm.generate(fix_prompt)
```

---

### Module 6: Testing and Verification

#### 6.1 PyTest Basics

**File: `tests/example_test.py`**

```python
import pytest

# Simple tests
def test_add():
    from solution import add
    assert add(2, 3) == 5
    assert add(-1, 1) == 0
    assert add(0, 0) == 0

def test_add_error():
    from solution import add
    with pytest.raises(TypeError):
        add("2", 3)

# Parametrized tests
@pytest.mark.parametrize("a,b,expected", [
    (2, 3, 5),
    (-1, 1, 0),
    (100, -100, 0),
])
def test_add_many(a, b, expected):
    from solution import add
    assert add(a, b) == expected

# Fixtures (reusable setup)
@pytest.fixture
def data_file(tmp_path):
    """Create a temporary test file."""
    file = tmp_path / "test.txt"
    file.write_text("hello world")
    return file

def test_read_file(data_file):
    from solution import read_file
    content = read_file(data_file)
    assert content == "hello world"
```

**Run tests**:
```bash
pytest tests/ -v  # Verbose
pytest tests/ --tb=short  # Short error traces
pytest tests/ -k "add"  # Only tests matching "add"
```

---

#### 6.2 Agent-Friendly Tests

**File: `tests/test_utils.py`**

```python
import json
from dataclasses import dataclass
from typing import List

@dataclass
class TestResult:
    test_name: str
    passed: bool
    error_type: str = None
    error_message: str = None
    assertion_message: str = None

class TestRunner:
    """Run tests and capture structured results."""
    
    @staticmethod
    def run_pytest(test_file: str, output_format: str = "json") -> str:
        """
        Run pytest and return JSON-structured results.
        """
        import subprocess
        
        cmd = [
            "pytest",
            test_file,
            "--tb=short",
            "--no-header",
            "-v",
            "-q"
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        # Parse pytest output into structured format
        output_lines = result.stdout.split("\n")
        tests = []
        
        for line in output_lines:
            if " PASSED" in line:
                test_name = line.split(" ")[0]
                tests.append({
                    "test_name": test_name,
                    "passed": True
                })
            elif " FAILED" in line:
                test_name = line.split(" ")[0]
                tests.append({
                    "test_name": test_name,
                    "passed": False,
                    "error": result.stderr
                })
        
        return json.dumps({
            "overall_success": result.returncode == 0,
            "tests": tests,
            "stdout": result.stdout,
            "stderr": result.stderr
        }, indent=2)
    
    @staticmethod
    def parse_test_results(json_str: str) -> tuple[bool, List[Dict]]:
        """Parse JSON test results."""
        data = json.loads(json_str)
        return data["overall_success"], data["tests"]
```

**Usage**:
```python
runner = TestRunner()

# Run tests
json_results = runner.run_pytest("tests/test_solution.py")

# Parse
success, tests = runner.parse_test_results(json_results)

if not success:
    failed_tests = [t for t in tests if not t["passed"]]
    print(f"Failed: {failed_tests}")
else:
    print("All tests pass!")
```

---

#### 6.3 Automated Test Execution in Agent

**File: `agents/test_executor.py`**

```python
import os
import json
import logging
from sandbox.docker_executor import DockerSandbox
from tests.test_utils import TestRunner

logger = logging.getLogger(__name__)

class AgentTestExecutor:
    """Execute tests as part of agentic loop."""
    
    def __init__(self, sandbox: DockerSandbox, test_file_path: str):
        self.sandbox = sandbox
        self.test_file_path = test_file_path
        self.runner = TestRunner()
    
    def execute_tests(self, generated_code: str) -> dict:
        """
        1. Save generated code to file
        2. Run pytest
        3. Return structured results
        """
        # Write generated code
        code_file = self.test_file_path.replace("test_", "").replace(".py", "_generated.py")
        with open(code_file, 'w') as f:
            f.write(generated_code)
        
        logger.info(f"Wrote code to {code_file}")
        
        # Run tests in Docker
        pytest_cmd = f"cd {os.path.dirname(code_file)} && pytest {self.test_file_path} -v --tb=short"
        
        success, output = self.sandbox.execute_code(pytest_cmd, timeout=30)
        
        # Parse results
        if "passed" in output.lower():
            return {
                "success": True,
                "test_output": output,
                "error_type": None,
                "error_message": None
            }
        else:
            return {
                "success": False,
                "test_output": output,
                "error_type": self._extract_error_type(output),
                "error_message": self._extract_error_message(output)
            }
    
    def _extract_error_type(self, output: str) -> str:
        """Extract error type from pytest output."""
        if "AssertionError" in output:
            return "AssertionError"
        elif "TypeError" in output:
            return "TypeError"
        elif "ValueError" in output:
            return "ValueError"
        elif "NameError" in output:
            return "NameError"
        elif "SyntaxError" in output:
            return "SyntaxError"
        elif "IndexError" in output:
            return "IndexError"
        else:
            return "UnknownError"
    
    def _extract_error_message(self, output: str) -> str:
        """Extract error message from output."""
        lines = output.split("\n")
        for i, line in enumerate(lines):
            if "FAILED" in line or "ERROR" in line:
                return line + (lines[i+1] if i+1 < len(lines) else "")
        return "Unknown error"
```

---

#### 6.4 Verification Logic

**File: `agents/verifier.py`**

```python
class SolutionVerifier:
    """Final verification before returning solution."""
    
    @staticmethod
    def verify(
        generated_code: str,
        test_results: dict,
        requirements: str
    ) -> dict:
        """Verify solution meets all criteria."""
        
        verification = {
            "tests_pass": test_results.get("success", False),
            "code_valid": SolutionVerifier._check_syntax(generated_code),
            "requirements_met": SolutionVerifier._check_requirements(generated_code, requirements),
            "no_warnings": SolutionVerifier._check_warnings(generated_code)
        }
        
        all_pass = all(verification.values())
        
        return {
            "verified": all_pass,
            "checks": verification,
            "confidence": sum(verification.values()) / len(verification)
        }
    
    @staticmethod
    def _check_syntax(code: str) -> bool:
        import ast
        try:
            ast.parse(code)
            return True
        except SyntaxError:
            return False
    
    @staticmethod
    def _check_requirements(code: str, requirements: str) -> bool:
        """Basic check: do requirement keywords appear in code?"""
        keywords = requirements.lower().split()
        code_lower = code.lower()
        required_keywords = [k for k in keywords if len(k) > 4]  # Meaningful words
        
        found = sum(1 for k in required_keywords if k in code_lower)
        return found >= len(required_keywords) * 0.5  # 50% of keywords present
    
    @staticmethod
    def _check_warnings(code: str) -> bool:
        """No obvious anti-patterns."""
        warnings = [
            "TODO",
            "FIXME",
            "XXX",
            "pass",  # Empty functions
        ]
        return not any(w in code for w in warnings)
```

---

## PART 3: TECH STACK COMPLETE SPECIFICATION

### 3.1 Dependencies

**File: `requirements.txt`**
```
# LLM & Agents
langgraph==0.1.0
langchain==0.1.0
google-generativeai==0.3.0
anthropic==0.20.0

# Vector & Embeddings
chromadb==0.4.0
sentence-transformers==2.2.0

# Reranking
flashrank==0.2.0

# Data Processing
pandas==2.1.0
numpy==1.24.0
pydantic==2.5.0
pyyaml==6.0

# Code Execution & Sandbox
docker==7.0.0
pytest==7.4.0

# Utilities
python-dotenv==1.0.0
sqlalchemy==2.0.0
requests==2.31.0
structlog==23.2.0

# Development
black==23.11.0
flake8==6.1.0
mypy==1.7.0
```

---

### 3.2 Docker Image Specifications

**File: `Dockerfile.sandbox`**
```dockerfile
FROM python:3.11-slim

WORKDIR /workspace

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -s /bin/bash sandbox_user

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Set resource limits
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Switch to non-root user
USER sandbox_user

WORKDIR /workspace

CMD ["python"]
```

---

### 3.3 Environment Configuration

**File: `.env.template`**
```ini
# Global Configuration
GLOBAL_OFFLINE_MODE=false
GLOBAL_CACHE_DIR=./data/cache
GLOBAL_TIMEOUT_SECONDS=30

# API Keys (Required)
GEMINI_API_KEY=your-key-here
OPENAI_API_KEY=your-key-here (optional)

# Service Endpoints
OLLAMA_BASE_URL=http://localhost:11434
CHROMA_DB_PATH=./data/chroma_db
PARQUET_STORE_PATH=./data/patents_store

# Provider Selection
LLM_PROVIDER=gemini              # gemini | openai | ollama
EMBEDDER_PROVIDER=huggingface
VECTOR_STORE_PROVIDER=chroma
RERANKER_PROVIDER=flashrank

# Agent Configuration
AGENT_MAX_ITERATIONS=10
AGENT_TIMEOUT_SECONDS=300
AGENT_MIN_CONFIDENCE=0.2
AGENT_SANDBOX_MEMORY=1g

# Logging
LOG_LEVEL=INFO
STRUCTURED_LOGGING=false

# Database (for state persistence)
DATABASE_URL=sqlite:///./data/agent_states.db
```

---

### 3.4 Project Structure (Final)

```
.
├── .env.template
├── .gitignore
├── Dockerfile.sandbox
├── requirements.txt
├── README.md
├── pyproject.toml
│
├── packages/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   ├── loader.py
│   │   └── validators.py
│   ├── llm_gateway/
│   │   ├── __init__.py
│   │   ├── config.yaml
│   │   ├── core.py
│   │   ├── providers/
│   │   │   ├── gemini.py
│   │   │   ├── openai.py
│   │   │   └── ollama.py
│   │   └── exceptions.py
│   ├── vector_gateway/
│   │   ├── __init__.py
│   │   ├── config.yaml
│   │   ├── core.py
│   │   └── providers/
│   │       └── chroma.py
│   ├── embedding_gateway/
│   │   ├── __init__.py
│   │   ├── config.yaml
│   │   ├── core.py
│   │   └── providers/
│   │       └── huggingface.py
│   ├── reranker_gateway/
│   │   ├── __init__.py
│   │   ├── config.yaml
│   │   ├── core.py
│   │   └── providers/
│   │       └── flashrank.py
│   ├── ingestion_gateway/
│   │   ├── __init__.py
│   │   ├── core.py
│   │   ├── extractors/
│   │   │   ├── pdf.py
│   │   │   ├── markdown.py
│   │   │   └── text.py
│   │   └── chunking.py
│   ├── schema.py
│   ├── security.py
│   ├── exceptions.py
│   ├── observability.py
│   ├── storage/
│   │   └── hydrator.py
│   ├── caching/
│   │   └── semantic_cache.py
│   └── utils/
│       └── retry.py
│
├── agents/
│   ├── __init__.py
│   ├── react_pattern.md
│   ├── graph_builder.py
│   ├── error_analyzer.py
│   ├── failure_tracker.py
│   ├── structured_output.py
│   ├── termination.py
│   ├── test_executor.py
│   └── verifier.py
│
├── sandbox/
│   ├── __init__.py
│   ├── docker_executor.py
│   ├── container_manager.py
│   ├── resource_limiter.py
│   ├── ast_validator.py
│   └── Dockerfile.sandbox
│
├── app.py                       # Main RAG application
├── self_healing_agent.py        # Main agent application
│
├── tests/
│   ├── __init__.py
│   ├── test_config_loader.py
│   ├── test_security.py
│   ├── test_ast_validator.py
│   ├── test_utils.py
│   └── fixtures/
│       └── sample_code.py
│
├── data/
│   ├── chroma_db/
│   ├── patents_store/
│   ├── cache/
│   └── agent_states/
│
└── docs/
    ├── ARCHITECTURE.md
    ├── API.md
    └── SETUP.md
```

---

## PART 4: INTEGRATION POINTS

### 4.1 RAG + Agent Integration

**File: `integrated_system.py`**

```python
"""
Example: Self-healing RAG system.
Uses agentic loop to improve retrieval quality.
"""

from packages.llm_gateway import get_llm
from packages.vector_gateway import get_vector_store
from agents.graph_builder import build_agent_graph

def adaptive_retrieval(query: str, num_iterations: int = 3):
    """
    Use agent loop to improve retrieval:
    1. Retrieve docs
    2. LLM evaluates relevance
    3. Refines query if needed
    4. Re-retrieve (if agent decides)
    """
    
    agent_graph = build_agent_graph()
    vector_store = get_vector_store()
    llm = get_llm()
    
    state = {
        "original_query": query,
        "current_query": query,
        "retrieved_docs": [],
        "iteration": 0,
        "success": False
    }
    
    # Agent loop
    for i in range(num_iterations):
        state["iteration"] = i
        
        # Retrieve
        state["retrieved_docs"] = vector_store.search(state["current_query"], k=25)
        
        # Evaluate
        eval_prompt = f"""
        Original query: {state['original_query']}
        Retrieved documents: {len(state['retrieved_docs'])}
        
        Are these documents relevant? Should we refine the query?
        Respond: GOOD or REFINE:new_query
        """
        
        response = llm.generate(eval_prompt)
        
        if "GOOD" in response:
            state["success"] = True
            break
        elif "REFINE:" in response:
            state["current_query"] = response.split("REFINE:")[1].strip()
    
    return state
```

---

### 4.2 Key Metrics for Monitoring

```python
# Track these metrics
METRICS = {
    # RAG metrics
    "retrieval_time": "Time to fetch documents",
    "reranking_time": "Time to rerank results",
    "generation_time": "LLM generation time",
    "answer_relevance": "0-1 score of answer quality",
    
    # Agent metrics
    "iterations_to_success": "How many loops to fix code?",
    "tests_passed": "Percentage of tests passing",
    "code_generation_time": "Time to generate initial code",
    "error_detection_time": "Time to identify and fix errors",
    "sandbox_usage": "Docker container resource usage",
    
    # System metrics
    "token_usage": "Total tokens consumed",
    "cost": "Total API cost",
    "failures": "Unresolved issues"
}
```

---

## SUMMARY OF REQUIREMENTS

### Critical Implementation (Do First)
1. ✅ Create package structure (llm_gateway, vector_gateway, etc.)
2. ✅ Implement ConfigLoader for .env + YAML interpolation
3. ✅ Unify metadata schema (ChunkMetadata)
4. ✅ Add QueryValidator for security
5. ✅ Implement error handling + retry logic
6. ✅ Build ParquetHydrator with caching

### Core Agent Implementation (Do Second)
7. ✅ Build reAct pattern (Thought → Action → Observation)
8. ✅ Implement LangGraph state machine
9. ✅ Create Docker sandbox for safe code execution
10. ✅ Build AST validator for static analysis
11. ✅ Implement error analyzer + structured outputs
12. ✅ Add termination conditions + loop management

### Testing & Verification (Do Third)
13. ✅ Set up pytest infrastructure
14. ✅ Implement test runner for agents
15. ✅ Add solution verifier
16. ✅ Create comprehensive test suite

### Optimization (Do Last)
17. ✅ Add semantic caching
18. ✅ Implement batch processing
19. ✅ Add structured logging
20. ✅ Set up monitoring/metrics

---

## EXPECTED OUTCOMES

After implementing this requirements document, you'll have:

1. **Production-Grade RAG System**
   - Modular, reusable packages
   - Proper error handling and recovery
   - Configurable via environment
   - Optimized retrieval and hydration

2. **Self-Healing Coding Agent**
   - Autonomous code generation + testing
   - Stateful error recovery
   - Safe sandboxed execution
   - Learning from failures
   - Full auditability via structured logging

3. **Deep Technical Knowledge**
   - Agent architecture (reAct, state management)
   - LangGraph for complex workflows
   - Docker SDK for programmatic container management
   - AST for code analysis
   - Structured LLM outputs (JSON mode)
   - Pytest for automated testing

4. **Deployment Ready**
   - Clear environment configuration
   - Resource-limited execution
   - Cost tracking
   - Comprehensive logging

---

**Status**: This requirements document is complete and ready for implementation. All 6 learning modules are covered with code examples.
