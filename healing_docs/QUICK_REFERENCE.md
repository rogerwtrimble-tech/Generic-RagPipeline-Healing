# Quick Reference Guide
## RAG + Self-Healing Agent Architecture

---

## Quick Start (Local Development)

### 1. Setup Environment
```bash
# Clone repository
git clone <repo>
cd project

# Create Python venv
python3.11 -m venv venv
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.template .env
# Edit .env with your API keys

# Build Docker image
docker build -t sandbox-python:latest -f Dockerfile.sandbox .
```

### 2. Test Setup
```bash
# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_config_loader.py -v

# With coverage
pytest tests/ --cov=packages --cov=agents --cov-report=html
open htmlcov/index.html
```

### 3. Run RAG Application
```bash
# Ingest documents
python app.py ingest --file ./data/sample.pdf

# Query documents
python app.py query --query "What is the main topic?"

# With debug logging
python app.py query --query "What is the main topic?" --log-level DEBUG
```

### 4. Run Agent
```bash
# Generate and fix code automatically
python self_healing_agent.py --requirements "Write a function that adds two numbers" --max-iterations 10
```

---

## Architecture Quick Reference

### Package Imports

```python
# Configuration
from packages.config.loader import ConfigLoader
config = ConfigLoader().load("config.yaml")

# LLM
from packages.llm_gateway import get_llm
llm = get_llm()
response = llm.generate("Hello", system_prompt="You are helpful")

# Vector DB
from packages.vector_gateway import get_vector_store
vector_store = get_vector_store(embedding_model=embedder)
results = vector_store.search("query", k=10)

# Embedding
from packages.embedding_gateway import get_embedding_model
embedder = get_embedding_model()
vec = embedder.embed_text("sample text")

# Reranker
from packages.reranker_gateway import get_reranker
reranker = get_reranker()
top_docs = reranker.rerank("query", documents, top_k=5)

# Security
from packages.security import QueryValidator
is_valid, sanitized = QueryValidator.validate(user_query)

# Observability
from packages.observability import StructuredLogger
logger = StructuredLogger("my_module")
with logger.timing("operation"):
    do_work()

# Retry
from packages.utils.retry import retry_with_backoff
result = retry_with_backoff(
    lambda: risky_operation(),
    max_attempts=3,
    exceptions=(ConnectionError,)
)

# Storage/Hydration
from packages.storage.hydrator import ParquetHydrator
hydrator = ParquetHydrator("./data/parquet")
hydrator.hydrate_batch(results, result_map)
```

### Agent Imports

```python
# Graph builder
from agents.graph_builder import build_agent_graph
graph = build_agent_graph()
final_state = graph.invoke(initial_state)

# Error analysis
from agents.error_analyzer import ErrorAnalyzer
prompt = ErrorAnalyzer.create_error_analysis_prompt(code, error_msg, error_type)
analysis = ErrorAnalyzer.parse_llm_response(llm_response)

# Failure tracking
from agents.failure_tracker import FailureTracker
tracker = FailureTracker()
tracker.record(iteration, error_type, error_msg, code, fix)
if tracker.has_repeated_error(error_type):
    print("Stuck in loop!")

# Termination
from agents.termination import TerminationCondition, TerminationChecker
conditions = TerminationCondition(max_iterations=10, max_time_seconds=300)
checker = TerminationChecker(conditions)
should_stop, reason = checker.check(success, elapsed_time, confidence)

# Test execution
from agents.test_executor import AgentTestExecutor
executor = AgentTestExecutor(sandbox, "tests/test_solution.py")
test_result = executor.execute_tests(generated_code)
```

### Sandbox Imports

```python
# Docker execution
from sandbox.docker_executor import DockerSandbox
sandbox = DockerSandbox()
success, output = sandbox.execute_code(code, timeout=30, memory_limit="512m")

# Container management
from sandbox.container_manager import ContainerManager
manager = ContainerManager()
cid = manager.create_container("sandbox-python:latest", memory_limit="1g")
manager.start_container(cid)
manager.stop_container(cid)
manager.remove_container(cid)

# Resource limits
from sandbox.resource_limiter import ResourceLimits, execute_with_limits
success, output = execute_with_limits(sandbox, code, tier="medium")

# AST validation
from sandbox.ast_validator import CodeValidator
validator = CodeValidator()
is_valid, errors = validator.validate(code)
functions = validator.get_function_names(code)
imports = validator.get_imports(code)
```

---

## Common Patterns

### Pattern 1: Retrieve + Generate RAG Flow
```python
from packages.vector_gateway import get_vector_store
from packages.llm_gateway import get_llm

vector_store = get_vector_store()
llm = get_llm()

# Search
results = vector_store.search("user query", k=25)

# Rerank (optional)
reranked = reranker.rerank("user query", results, top_k=10)

# Generate context
context = "\n---\n".join([r.get("text", "") for r in reranked])

# Generate answer
prompt = f"Context:\n{context}\n\nQuestion: user query\n\nAnswer:"
response = llm.generate(prompt, system_prompt=SYSTEM_PROMPT)

print(response)
```

### Pattern 2: Self-Healing Code Loop
```python
from agents.graph_builder import build_agent_graph
from agents.termination import TerminationCondition, TerminationChecker

agent_graph = build_agent_graph()
terminator = TerminationChecker(TerminationCondition(max_iterations=10))

state = {
    "requirements": "Write a function that sums two numbers",
    "code": None,
    "errors": [],
    "iteration": 0,
    "success": False
}

for i in range(100):
    state["iteration"] = i
    
    # Run agent step
    state = agent_graph.invoke(state)
    
    # Check termination
    should_stop, reason = terminator.check(
        success=state["success"],
        elapsed_time=time.time() - start,
        confidence=state.get("confidence", 0.5)
    )
    
    if should_stop:
        print(f"Stopped: {reason.value}")
        break

print(f"Final code:\n{state['code']}")
```

### Pattern 3: Validate + Execute Code
```python
from sandbox.ast_validator import CodeValidator
from sandbox.docker_executor import DockerSandbox

validator = CodeValidator()
sandbox = DockerSandbox()

# 1. Validate syntax before execution
is_valid, errors = validator.validate(generated_code)
if not is_valid:
    print(f"Syntax errors: {errors}")
    return

# 2. Check for dangerous operations
imports = validator.get_imports(generated_code)
if "os.system" in str(imports):
    print("Dangerous import detected!")
    return

# 3. Execute safely
success, output = sandbox.execute_code(generated_code, timeout=30)
print(f"Execution success: {success}")
print(f"Output: {output}")
```

### Pattern 4: Structured Error Analysis
```python
from agents.error_analyzer import ErrorAnalyzer
from packages.llm_gateway import get_llm

llm = get_llm()
analyzer = ErrorAnalyzer()

# Create analysis prompt
prompt = analyzer.create_error_analysis_prompt(
    code=broken_code,
    error_message="NameError: name 'process' is not defined",
    error_type="NameError",
    previous_attempts=[...]
)

# Get structured response from LLM
response = llm.generate(
    prompt,
    system_prompt="You are a Python expert. Respond in JSON only.",
    response_format="json"
)

# Parse response
analysis = analyzer.parse_llm_response(response)
print(f"Root cause: {analysis['root_cause']}")
print(f"Fix: {analysis['fixed_code']}")
print(f"Confidence: {analysis['confidence']}")
```

---

## Environment Variables

```ini
# Global
GLOBAL_OFFLINE_MODE=false
GLOBAL_CACHE_DIR=./data/cache
GLOBAL_TIMEOUT_SECONDS=30

# API Keys
GEMINI_API_KEY=<your-key>
OPENAI_API_KEY=<your-key>

# Services
OLLAMA_BASE_URL=http://localhost:11434
CHROMA_DB_PATH=./data/chroma_db
PARQUET_STORE_PATH=./data/patents_store

# Providers
LLM_PROVIDER=gemini              # gemini | openai | ollama
EMBEDDER_PROVIDER=huggingface
VECTOR_STORE_PROVIDER=chroma
RERANKER_PROVIDER=flashrank

# Agent
AGENT_MAX_ITERATIONS=10
AGENT_TIMEOUT_SECONDS=300
AGENT_MIN_CONFIDENCE=0.2
AGENT_SANDBOX_MEMORY=1g

# Logging
LOG_LEVEL=INFO
STRUCTURED_LOGGING=false
```

---

## Debugging Tips

### 1. Enable Debug Logging
```bash
python app.py query --query "test" --log-level DEBUG
```

### 2. Inspect Chroma DB
```bash
python scripts/inspect_chroma.py
python scripts/inspect_metadata.py
python scripts/inspect_db.py
```

### 3. Validate Configuration
```python
from packages.config.loader import ConfigLoader
loader = ConfigLoader()
config = loader.load("packages/llm_gateway/config.yaml")
print(config)
```

### 4. Test AST Validator
```python
from sandbox.ast_validator import CodeValidator
v = CodeValidator()
is_valid, errors = v.validate("x = 1 +")  # Invalid syntax
print(f"Valid: {is_valid}, Errors: {errors}")
```

### 5. Manual Docker Test
```bash
# Build sandbox
docker build -t sandbox-python:latest -f Dockerfile.sandbox .

# Run a command
docker run --rm sandbox-python:latest python -c "print('hello')"

# Run with volume
docker run --rm -v $(pwd)/data:/workspace sandbox-python:latest python -c "import os; print(os.listdir('/workspace'))"
```

### 6. Pytest with Verbose Output
```bash
# Show all output (print statements, etc.)
pytest tests/test_example.py -v -s

# Stop on first failure
pytest tests/ -x

# Run only failed tests
pytest tests/ --lf

# Run tests matching pattern
pytest tests/ -k "test_config"
```

### 7. Profile Code Performance
```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Run your code
result = vector_store.search("query", k=50)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats("cumtime")
stats.print_stats(10)  # Top 10
```

---

## Common Errors & Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `ModuleNotFoundError: packages` | Package not installed | `pip install -e .` or check PYTHONPATH |
| `KeyError: 'GEMINI_API_KEY'` | Missing .env file | Copy .env.template to .env and fill in keys |
| `docker.errors.ImageNotFound` | Sandbox image not built | `docker build -t sandbox-python:latest -f Dockerfile.sandbox .` |
| `TimeoutError in sandbox` | Code took too long | Increase timeout: `sandbox.execute_code(code, timeout=60)` |
| `chromadb.errors.InvalidCollectionName` | Chroma DB corrupted | Delete `./data/chroma_db` and re-ingest |
| `SyntaxError in generated code` | LLM hallucination | More specific requirements or better prompt engineering |
| `assertion Error in tests` | Generated code logic wrong | LLM needs more context or better test cases |

---

## Key Files & Locations

```
.env                                 # Environment config (create from .env.template)
requirements.txt                     # Python dependencies
Dockerfile.sandbox                   # Docker sandbox image

packages/
  config/loader.py                   # Config loading & interpolation
  exceptions.py                      # Custom exceptions
  security.py                        # Query validation
  observability.py                   # Structured logging
  utils/retry.py                     # Retry with backoff
  storage/hydrator.py                # Parquet hydration
  llm_gateway/                       # LLM abstraction
  vector_gateway/                    # Vector DB abstraction
  embedding_gateway/                 # Embedding models
  reranker_gateway/                  # Reranking

agents/
  graph_builder.py                   # LangGraph state machine
  error_analyzer.py                  # LLM error analysis
  failure_tracker.py                 # Loop detection
  termination.py                     # Stop conditions
  test_executor.py                   # Run tests in sandbox
  verifier.py                        # Solution verification

sandbox/
  docker_executor.py                 # Code execution
  container_manager.py               # Container lifecycle
  resource_limiter.py                # Resource constraints
  ast_validator.py                   # Code validation

data/
  chroma_db/                         # Vector store
  patents_store/                     # Parquet files
  cache/                             # Embeddings cache
  agent_states/                      # Agent state persistence

tests/
  test_config_loader.py
  test_security.py
  test_ast_validator.py
  test_*.py                          # All test modules

app.py                               # Main RAG application
self_healing_agent.py                # Main agent application
```

---

## Learning Resources (By Module)

### Module 1: Agent Fundamentals
- Docs: `agents/react_pattern.md`
- Example: `examples/simple_agent.py` (see REQUIREMENTS.md)
- Video: "LLM Agents Explained" (search YouTube)

### Module 2: State Management
- Docs: `LangGraph` official documentation
- Example: `agents/graph_builder.py`
- Code: Look at `AgentState` TypedDict

### Module 3: Docker
- Docs: Docker official documentation
- Example: `sandbox/docker_executor.py`
- Hands-on: Build and run `Dockerfile.sandbox` locally

### Module 4: Code Validation
- Docs: Python AST documentation
- Example: `sandbox/ast_validator.py`
- Exercise: Run AST validator on broken code

### Module 5: Error Analysis
- Docs: `agents/error_analyzer.py` comments
- Example: `agents/error_analyzer.py`
- Exercise: Parse LLM error analysis JSON

### Module 6: Testing
- Docs: PyTest official documentation
- Example: `tests/test_*.py` files
- Exercise: Write tests for a simple function

---

## Common Commands

```bash
# Setup
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.template .env
# Edit .env with your keys

# Build
docker build -t sandbox-python:latest -f Dockerfile.sandbox .

# Test
pytest tests/ -v --cov=packages --cov=agents
pytest tests/test_config_loader.py -v -s

# Run RAG
python app.py ingest --file ./data/sample.pdf
python app.py query --query "What is the main topic?"

# Run Agent
python self_healing_agent.py --requirements "Write a function that..." --max-iterations 10

# Debug
python app.py query --query "test" --log-level DEBUG
python scripts/inspect_chroma.py

# Performance
python -m cProfile -s cumtime app.py query --query "test"

# Clean
rm -rf .pytest_cache __pycache__ htmlcov
docker system prune -a
```

---

## Important Design Decisions

1. **Packages as Libraries, not Services**
   - Direct import = zero latency
   - Can wrap in FastAPI later if needed

2. **Reactive Agent, not Planning**
   - Adapts better to code generation errors
   - Learns from failures within loop

3. **Docker for Safety**
   - Isolated execution
   - Resource-limited
   - Can timeout hung processes

4. **Parquet as Golden Source**
   - Cheaper than Chroma storage
   - Better for debugging (human-readable)
   - Can rebuild vector DB anytime

5. **Structured Logging**
   - JSON format = machine-parseable
   - Request IDs = traceability
   - Timestamps = debugging timing issues

6. **State Persistence**
   - Recover from crashes
   - Audit trail of decisions
   - Replay for debugging

---

## Performance Targets

| Operation | Target | Current |
|-----------|--------|---------|
| Query latency | <5s | - |
| Ingestion (per doc) | <2s | - |
| Code generation | <30s | - |
| Test execution | <10s | - |
| Hydration (10 docs) | <1s | - |
| Vector search | <500ms | - |
| Reranking | <2s | - |

---

## Getting Help

1. **Check logs**: `--log-level DEBUG`
2. **Read docstrings**: `python -c "from packages.x import y; help(y)"`
3. **Run tests**: `pytest tests/ -v`
4. **Inspect data**: `python scripts/inspect_*.py`
5. **Search codebase**: `grep -r "error" packages/`
6. **Ask in team chat**: Include logs, error message, steps to reproduce

---

**Last Updated**: 2024  
**Version**: 1.0  
**Status**: Production-Ready Reference
