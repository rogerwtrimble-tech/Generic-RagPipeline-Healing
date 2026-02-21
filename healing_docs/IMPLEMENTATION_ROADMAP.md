# Implementation Roadmap
## RAG Framework + Self-Healing Agent (Phased Delivery)

**Project Duration**: 8-12 weeks (depending on team size and pace)  
**Target**: Production-ready system with full agentic capabilities

**Implementation Update (2026-02-21)**: ✅ Core modernization has been implemented in-repo (configuration system, security, metadata schema, parquet hydrator cache, observability, retry, agent scaffolding, sandbox execution, verification/test infrastructure). Remaining work is primarily end-to-end integration hardening and deeper test coverage.

---

## PHASE 1: Foundation & Optimization (Weeks 1-2)

### Objectives
- Fix critical issues in current RAG codebase
- Establish package structure
- Implement configuration management

### Tasks

#### 1.1 Package Structure Setup
**Owner**: Platform Lead  
**Duration**: 2 days  
**Checklist**:
- [ ] Create `packages/` directory structure
- [ ] Add `__init__.py` files to all packages
- [ ] Create `packages/config/` for ConfigLoader
- [ ] Create `packages/exceptions.py` with unified exception hierarchy
- [ ] Create `.env.template` file
- [ ] Update `.gitignore` (add .env, data/*, venv/)

**Deliverable**: Working package imports, no errors on `from packages.llm_gateway import get_llm`

---

#### 1.2 Configuration Management
**Owner**: DevOps/Platform  
**Duration**: 3 days  
**Checklist**:
- [ ] Implement `packages/config/loader.py`
  - [ ] YAML parsing
  - [ ] `${VAR_NAME:-default}` interpolation
  - [ ] Environment variable override
- [ ] Implement `packages/config/validators.py`
  - [ ] Provider validation (valid choices)
  - [ ] Required fields check
  - [ ] Type checking
- [ ] Create sample configs for each provider
- [ ] Write tests for ConfigLoader

**Deliverable**: All providers configurable via .env + YAML

**Test Command**:
```bash
pytest tests/test_config_loader.py -v
```

---

#### 1.3 Unified Metadata Schema
**Owner**: Data Engineer  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `packages/schema.py`
  - [ ] ChunkMetadata dataclass
  - [ ] to_dict() / from_dict() methods
  - [ ] Validation logic
- [ ] Update `ingestion_gateway/core.py` to use schema
- [ ] Update all chunk creation to validate metadata
- [ ] Add migration script (convert old Chroma to new schema)
- [ ] Test with existing data

**Deliverable**: All chunks have validated metadata with consistent field names

---

#### 1.4 Security & Input Validation
**Owner**: Security/Backend  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `packages/security.py` (QueryValidator)
  - [ ] Injection pattern detection
  - [ ] Length limits
  - [ ] Whitespace normalization
- [ ] Implement `packages/schema.py` (QueryValidator)
- [ ] Update `app.py` query handler to validate input
- [ ] Add security tests
- [ ] Security code review

**Deliverable**: Query validation + prompt injection protection

**Test Command**:
```bash
pytest tests/test_security.py -v
```

---

#### 1.5 Error Handling & Retry Logic
**Owner**: Backend Lead  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `packages/exceptions.py` with custom exceptions
- [ ] Implement `packages/utils/retry.py` with backoff
- [ ] Update all gateway imports to use custom exceptions
- [ ] Wrap API calls with retry_with_backoff
- [ ] Add logging for all retries
- [ ] Test failure scenarios

**Deliverable**: Graceful error handling + automatic retries

---

#### 1.6 Observability & Structured Logging
**Owner**: DevOps/Monitoring  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `packages/observability.py`
  - [ ] StructuredLogger class
  - [ ] JSON formatting
  - [ ] Request ID tracking
  - [ ] Timing context manager
- [ ] Update all major operations to use StructuredLogger
- [ ] Test JSON log output
- [ ] Document log format

**Deliverable**: All logs in JSON format with request IDs

---

### Phase 1 Testing
**Owner**: QA  
**Duration**: 1 day

```bash
# Run all Phase 1 tests
pytest tests/test_config_loader.py \
        tests/test_security.py \
        tests/test_exceptions.py \
        -v --cov=packages

# Manual testing
python app.py ingest --file ./data/sample.pdf
python app.py query --query "What is the main invention?"
```

**Exit Criteria**:
- All package imports work
- Configuration loads from .env
- Query validation prevents injection attacks
- Errors are caught and logged
- All tests passing with >80% coverage

---

## PHASE 2: Retrieval Optimization (Weeks 3-4)

### Objectives
- Optimize ingestion and retrieval pipeline
- Implement efficient hydration from Parquet
- Add semantic caching

### Tasks

#### 2.1 Parquet Hydration with Caching
**Owner**: Data Engineer  
**Duration**: 3 days  
**Checklist**:
- [ ] Implement `packages/storage/hydrator.py`
  - [ ] In-memory LRU cache
  - [ ] Batch loading
  - [ ] Error handling with fallback
- [ ] Replace existing hydration logic in `app.py`
- [ ] Benchmark: measure time improvement
- [ ] Add cache statistics logging
- [ ] Test cache eviction

**Deliverable**: 3x faster hydration for repeated sources

**Benchmark**:
```bash
# Before optimization
time python app.py query --query "test" 

# After optimization
time python app.py query --query "test"
```

---

#### 2.2 Semantic Query Caching
**Owner**: Backend  
**Duration**: 3 days  
**Checklist**:
- [ ] Implement `packages/caching/semantic_cache.py`
  - [ ] Embed query
  - [ ] Store embedding + response
  - [ ] Find similar queries (cosine similarity)
- [ ] Integrate into query pipeline
- [ ] Add cache hit/miss logging
- [ ] Test with real queries
- [ ] Set TTL for cache entries

**Deliverable**: 40%+ reduction in LLM calls

---

#### 2.3 Batch Ingestion
**Owner**: Data Engineer  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `packages/ingestion_gateway/parallel_ingester.py`
  - [ ] ThreadPoolExecutor for parallel processing
  - [ ] Progress tracking
  - [ ] Error isolation (one file's failure doesn't stop others)
- [ ] Update `app.py` to use parallel ingester
- [ ] Test with multiple files
- [ ] Benchmark: measure speedup

**Deliverable**: 3-4x faster ingestion for batches

---

#### 2.4 Query-Time Filtering
**Owner**: Backend  
**Duration**: 2 days  
**Checklist**:
- [ ] Add filter parameter to VectorStore.search()
- [ ] Implement filter logic in Chroma provider
- [ ] Update `app.py` to support --filter flag
- [ ] Test filtering with metadata
- [ ] Document filter syntax

**Deliverable**: Users can filter results by source/section

---

### Phase 2 Testing
**Owner**: QA

```bash
# Performance tests
pytest tests/test_hydrator.py -v -s
pytest tests/test_caching.py -v -s
pytest tests/test_batch_ingest.py -v -s

# Benchmark report
python scripts/benchmark_retrieval.py > report.txt
```

**Exit Criteria**:
- Retrieval 3x faster
- LLM API calls reduced by 40%
- Batch ingestion 4x faster
- All tests passing

---

## PHASE 3: Agent Fundamentals (Weeks 5-6)

### Objectives
- Implement reAct pattern
- Build LangGraph state machine
- Create Docker sandbox

### Tasks

#### 3.1 ReAct Pattern & Decision Logic
**Owner**: Agent Developer  
**Duration**: 3 days  
**Checklist**:
- [ ] Create `agents/react_pattern.md` (documentation)
- [ ] Implement Thought/Action/Observation dataclasses
- [ ] Create decision tree logic
- [ ] Write example agent (simple math generator)
- [ ] Test with toy problem (e.g., "write function that sums two numbers")

**Deliverable**: Working reAct example with trace output

---

#### 3.2 LangGraph State Machine
**Owner**: Agent Developer  
**Duration**: 4 days  
**Checklist**:
- [ ] Implement `agents/graph_builder.py`
  - [ ] AgentState TypedDict
  - [ ] Node functions (analyze, generate, test, etc.)
  - [ ] Conditional edges (should_fix_or_succeed)
- [ ] Implement core nodes
  - [ ] analyze_requirements_node
  - [ ] generate_code_node
  - [ ] test_node
  - [ ] analyze_error_node
  - [ ] fix_code_node
- [ ] Compile and visualize graph
- [ ] Test with simple requirements
- [ ] Add logging to each node

**Deliverable**: Working LangGraph with 5+ nodes

---

#### 3.3 Docker Sandbox Setup
**Owner**: DevOps  
**Duration**: 3 days  
**Checklist**:
- [ ] Create `Dockerfile.sandbox`
  - [ ] Python 3.11 base
  - [ ] pytest installed
  - [ ] Non-root user
  - [ ] Resource limits set
- [ ] Build image: `docker build -t sandbox-python:latest -f Dockerfile.sandbox .`
- [ ] Test image manually
- [ ] Implement `sandbox/docker_executor.py`
  - [ ] Basic code execution
  - [ ] Output capture
  - [ ] Timeout handling
  - [ ] Container cleanup
- [ ] Test execute_code() method

**Deliverable**: Sandbox image + Python code execution works

**Test**:
```bash
docker build -t sandbox-python:latest -f Dockerfile.sandbox .
python -c "from sandbox import DockerSandbox; s = DockerSandbox(); print(s.execute_code('print(1+1)'))"
```

---

#### 3.4 Container Lifecycle Management
**Owner**: DevOps  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `sandbox/container_manager.py`
  - [ ] create_container()
  - [ ] start_container()
  - [ ] stop_container()
  - [ ] remove_container()
  - [ ] cleanup_all()
- [ ] Add resource limits (memory, CPU)
- [ ] Test container pooling
- [ ] Add logging

**Deliverable**: Full container lifecycle management

---

#### 3.5 State Persistence
**Owner**: Backend  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `agents/state_persistor.py` (disk-based)
  - [ ] save() to JSON
  - [ ] load() from JSON
- [ ] Optional: Implement `agents/state_store_db.py` (SQLAlchemy)
- [ ] Test save/load cycle
- [ ] Test recovery from crash

**Deliverable**: Agent state survives process restart

---

### Phase 3 Testing
**Owner**: QA

```bash
# Unit tests
pytest tests/test_react_pattern.py -v
pytest tests/test_graph_builder.py -v
pytest tests/test_docker_executor.py -v

# Integration test: end-to-end agent
python -c "from agents.graph_builder import build_agent_graph; g = build_agent_graph(); print(g.invoke({...}))"
```

**Exit Criteria**:
- reAct pattern implemented
- LangGraph compiles without errors
- Docker sandbox executes code safely
- Agent state persists correctly
- All tests passing

---

## PHASE 4: Code Validation & Error Analysis (Weeks 7-8)

### Objectives
- Implement AST-based code validation
- Build error analyzer with structured outputs
- Add failure tracking

### Tasks

#### 4.1 AST Validator
**Owner**: Backend Developer  
**Duration**: 3 days  
**Checklist**:
- [ ] Implement `sandbox/ast_validator.py`
  - [ ] Syntax checking
  - [ ] Security scanning (dangerous imports/calls)
  - [ ] Function extraction
  - [ ] Import extraction
- [ ] Test with valid code
- [ ] Test with invalid code (syntax errors)
- [ ] Test with dangerous code (eval, exec, etc.)
- [ ] Add comprehensive tests

**Deliverable**: Pre-execution code validation

**Test**:
```bash
pytest tests/test_ast_validator.py -v
```

---

#### 4.2 Error Analyzer with JSON Output
**Owner**: Agent Developer  
**Duration**: 3 days  
**Checklist**:
- [ ] Implement `agents/error_analyzer.py`
  - [ ] create_error_analysis_prompt()
  - [ ] parse_llm_response()
  - [ ] JSON parsing + fallback logic
- [ ] Implement `agents/structured_output.py`
  - [ ] JSON schemas for different operations
  - [ ] Schema validation
- [ ] Test with real error messages
- [ ] Test JSON parsing robustness (broken JSON handling)
- [ ] Add confidence scoring

**Deliverable**: Structured error analysis from LLM

---

#### 4.3 Failure Tracking
**Owner**: Agent Developer  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `agents/failure_tracker.py`
  - [ ] Record failures
  - [ ] Detect repeated errors
  - [ ] Generate summary for LLM
- [ ] Integrate into agent loop
- [ ] Test loop detection (prevent infinite loops)
- [ ] Add logging

**Deliverable**: Agent avoids repeating same mistakes

---

#### 4.4 Termination Conditions
**Owner**: Agent Developer  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `agents/termination.py`
  - [ ] TerminationCondition config
  - [ ] TerminationChecker logic
- [ ] Integrate into graph
- [ ] Test all termination paths
  - [ ] Success
  - [ ] Max iterations
  - [ ] Time limit
  - [ ] Repeated error
  - [ ] Low confidence

**Deliverable**: Agent gracefully stops looping

---

### Phase 4 Testing
**Owner**: QA

```bash
pytest tests/test_ast_validator.py \
        tests/test_error_analyzer.py \
        tests/test_failure_tracker.py \
        tests/test_termination.py \
        -v --cov=agents
```

**Exit Criteria**:
- AST validates code without executing it
- LLM responses parsed into structured JSON
- Failed attempts tracked and logged
- Agent stops before infinite loops

---

## PHASE 5: Testing & Verification (Weeks 9-10)

### Objectives
- Implement pytest infrastructure
- Build test execution in agent
- Create solution verification

### Tasks

#### 5.1 PyTest Infrastructure
**Owner**: QA Lead  
**Duration**: 2 days  
**Checklist**:
- [ ] Set up `tests/` directory structure
- [ ] Create pytest.ini
- [ ] Implement test fixtures
- [ ] Write example tests
- [ ] Document test conventions

**Deliverable**: Team can write tests for generated code

---

#### 5.2 Test Executor
**Owner**: Agent Developer  
**Duration**: 3 days  
**Checklist**:
- [ ] Implement `agents/test_executor.py`
  - [ ] Save generated code
  - [ ] Run pytest in sandbox
  - [ ] Parse results
  - [ ] Extract errors
- [ ] Integrate into agent graph
- [ ] Test with passing tests
- [ ] Test with failing tests
- [ ] Handle pytest failures gracefully

**Deliverable**: Agent can run tests and parse results

---

#### 5.3 Solution Verifier
**Owner**: QA  
**Duration**: 2 days  
**Checklist**:
- [ ] Implement `agents/verifier.py`
  - [ ] verify() method
  - [ ] Syntax check
  - [ ] Requirements check
  - [ ] Warning detection
  - [ ] Confidence scoring
- [ ] Integrate into final graph node
- [ ] Test with valid solutions
- [ ] Test with partial solutions

**Deliverable**: Comprehensive solution validation

---

#### 5.4 Comprehensive Test Suite
**Owner**: QA  
**Duration**: 3 days  
**Checklist**:
- [ ] Unit tests for all modules
  - [ ] packages/* (>80% coverage)
  - [ ] agents/* (>75% coverage)
  - [ ] sandbox/* (>80% coverage)
- [ ] Integration tests
  - [ ] End-to-end RAG pipeline
  - [ ] End-to-end agent loop
- [ ] Performance tests
  - [ ] Retrieval speed
  - [ ] Ingestion speed
  - [ ] Code generation latency
- [ ] Security tests
  - [ ] Injection attempts blocked
  - [ ] Dangerous code caught
- [ ] Docker sandbox tests

**Deliverable**: >80% code coverage overall

---

### Phase 5 Testing
**Owner**: QA

```bash
# Run full test suite
pytest tests/ -v --cov=packages --cov=agents --cov=sandbox --cov-report=html

# Generate coverage report
coverage report -m
```

**Exit Criteria**:
- >80% code coverage
- All tests passing
- Integration tests working
- Performance benchmarks established

---

## PHASE 6: Integration & Optimization (Weeks 11-12)

### Objectives
- Integrate RAG + Agent
- Performance optimization
- Production readiness

### Tasks

#### 6.1 RAG + Agent Integration
**Owner**: Integration Lead  
**Duration**: 2 days  
**Checklist**:
- [ ] Create `integrated_system.py` (example)
- [ ] Document integration patterns
- [ ] Create example: "Self-healing RAG"
- [ ] Create example: "Adaptive retrieval"
- [ ] Test integration

**Deliverable**: Working integrated system

---

#### 6.2 Performance Optimization
**Owner**: Performance Engineer  
**Duration**: 2 days  
**Checklist**:
- [ ] Profile hotspots
- [ ] Optimize vector search
- [ ] Optimize LLM calls (batch, cache)
- [ ] Optimize Parquet I/O
- [ ] Document optimization decisions

**Deliverable**: Latency/throughput benchmarks

---

#### 6.3 Monitoring & Metrics
**Owner**: DevOps  
**Duration**: 2 days  
**Checklist**:
- [ ] Define key metrics
- [ ] Implement metric collection
- [ ] Create dashboards (Grafana template)
- [ ] Set up alerts
- [ ] Document SLAs

**Deliverable**: Full observability

---

#### 6.4 Documentation & Deployment
**Owner**: Technical Writer + DevOps  
**Duration**: 2 days  
**Checklist**:
- [ ] Write ARCHITECTURE.md
- [ ] Write API.md
- [ ] Write SETUP.md
- [ ] Create Docker Compose (local dev)
- [ ] Create Kubernetes manifests (optional)
- [ ] Create deployment runbook

**Deliverable**: Production-ready documentation

---

#### 6.5 Knowledge Transfer
**Owner**: All  
**Duration**: 1 day  
**Checklist**:
- [ ] Team walkthrough of code
- [ ] Document design decisions
- [ ] Create troubleshooting guide
- [ ] Record demo video (optional)

**Deliverable**: Team understands system

---

### Phase 6 Testing & Acceptance
**Owner**: QA + Product  

```bash
# Final integration test
python self_healing_agent.py --requirements "Write a function that returns Fibonacci numbers" --max-iterations 10

# Performance test
python scripts/benchmark_full_system.py > final_report.txt

# Load test
python scripts/load_test.py --concurrent-agents 5 --duration 300
```

**Exit Criteria**:
- All integration tests passing
- Performance meets SLAs
- Documentation complete
- Team trained and confident

---

## Parallel Workstreams

Some tasks can run in parallel:

```
PHASE 1 (Weeks 1-2)
├─ 1.1 Package Structure
├─ 1.2 Configuration (can start day 1)
├─ 1.3 Metadata Schema (can start day 1)
├─ 1.4 Security (can start after 1.1)
├─ 1.5 Error Handling (can start after 1.1)
└─ 1.6 Logging (can start after 1.1)

PHASE 3 (Weeks 5-6)
├─ 3.1 ReAct (independent)
├─ 3.2 LangGraph (depends on 3.1)
├─ 3.3 Docker (independent)
├─ 3.4 Container Manager (depends on 3.3)
└─ 3.5 State Persistence (independent)
```

---

## Success Metrics

### Phase 1: Foundation
- [ ] Zero import errors
- [ ] All configs load from .env
- [ ] Security tests pass

### Phase 2: Optimization
- [ ] Retrieval 3x faster
- [ ] LLM calls reduced 40%
- [ ] Batch ingest 4x faster

### Phase 3: Agent
- [ ] Simple agent solves toy problem
- [ ] LangGraph compiles
- [ ] Docker sandbox executes code

### Phase 4: Validation
- [ ] AST catches syntax errors
- [ ] Error analysis produces JSON
- [ ] Loop detection prevents infinite loops

### Phase 5: Testing
- [ ] >80% code coverage
- [ ] All integration tests pass
- [ ] Performance benchmarks established

### Phase 6: Production
- [ ] Full documentation
- [ ] Team trained
- [ ] SLAs established
- [ ] Monitoring live

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| **Docker complexity** | Build/test early, sandbox tasks in Phase 3 |
| **LLM API costs** | Use local LLM (Ollama) for development, cache queries |
| **State explosion** | Careful AgentState design, persistence strategy |
| **Test flakiness** | Use fixed seeds, timeouts, retry logic |
| **Team knowledge gaps** | Pair programming, knowledge transfer sessions |
| **Scope creep** | Strict phase gates, cut optional features |

---

## Resource Requirements

### Team Composition (Recommended)
- 1 Platform/DevOps Lead (config, Docker, monitoring)
- 2 Backend Developers (packages, optimization)
- 2 Agent Developers (graph, error analysis)
- 1 QA Engineer (tests, verification)
- 1 Technical Writer (documentation)

### Infrastructure
- Dev machine with Docker + GPU (optional)
- Staging environment for integration testing
- API quotas (Gemini, OpenAI)
- Storage for data/cache (5-10GB minimum)

### Tools
- Python 3.11+
- Docker + Docker Compose
- Git
- pytest + coverage
- LLM API credentials (Gemini, OpenAI)
- Code editor (VS Code, PyCharm)

---

## Timeline Summary

```
Week 1-2:  Package structure, config, security          [Foundation]
Week 3-4:  Hydration, caching, batch processing        [Optimization]
Week 5-6:  ReAct, LangGraph, Docker sandbox            [Agent Core]
Week 7-8:  AST validation, error analysis              [Code Validation]
Week 9-10: Testing, verification, test executor        [Quality]
Week 11-12: Integration, optimization, deployment      [Production]
```

**Total**: 12 weeks (4 developers) = ~500 engineer-hours of work

---

## Checkpoints & Approvals

- **End of Phase 1**: Package structure + config working ✅
- **End of Phase 2**: Retrieval optimized, benchmarks pass ✅
- **End of Phase 3**: Agent loop completes with Docker ✅
- **End of Phase 4**: Code validated, errors analyzed ✅
- **End of Phase 5**: Tests comprehensive, >80% coverage ✅
- **End of Phase 6**: Production ready, team trained ✅

Each phase requires stakeholder sign-off before proceeding.

---

## Optional Enhancements (Post-Phase 6)

If time permits:
- Multi-agent collaboration (agents working together)
- Advanced memory systems (semantic search over past attempts)
- Custom reinforcement learning (reward model for agent)
- FastAPI wrapper (expose agent as service)
- Web UI (Streamlit or React frontend)
- Advanced reasoning (chain-of-thought, tree-of-thought)

---

**Next Step**: Start PHASE 1 Week 1 with full team commitment. Good luck! 🚀
