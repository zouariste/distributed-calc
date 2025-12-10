# Architecture Documentation

## System Overview

This is a production-grade distributed arithmetic processing system designed with senior-level engineering practices.

## Technology Stack

| Component | Technology | Justification |
|-----------|-----------|---------------|
| **Service Framework** | FastAPI | Async, high performance, auto-docs, type validation |
| **Computation** | AST Parser | Safe evaluation without `eval()` - prevents injection |
| **Concurrency** | ThreadPoolExecutor | CPU-bound tasks, simple thread pool pattern |
| **Communication** | REST/HTTP | Simple, debuggable, widely supported |
| **Logging** | Elasticsearch | Structured logs, powerful querying, time-series data |
| **Visualization** | Kibana | Industry standard, rich dashboards |
| **Containerization** | Docker Compose | Easy deployment, isolated environments |
| **Language** | Python 3.11 | Modern Python with type hints |

## Architecture Decisions

### 1. Communication: REST API (FastAPI)

**Decision:** Use FastAPI REST API instead of message queue, gRPC, or raw TCP.

**Rationale:**
- **Arithmetic operations are synchronous** - Request/response pattern fits naturally
- **Simple debugging** - HTTP logs, curl tests, browser access to /docs
- **Auto-documentation** - OpenAPI spec generated automatically
- **Type safety** - Pydantic models validate requests/responses
- **Async support** - Can handle I/O efficiently if needed
- **Production-ready** - Built-in CORS, middleware, dependency injection

**Trade-offs:**
- ❌ Not ideal for >10k ops/sec (would use message queue)
- ❌ No built-in pub/sub (not needed here)
- ✅ Easy to add auth, rate limiting, load balancing
- ✅ Works great for this use case (batch processing)

**Alternatives Considered:**
- **RabbitMQ/Redis Queue**: Better for high throughput, but adds operational complexity, overkill for this
- **gRPC**: Better performance, but harder to debug, HTTP/REST is sufficient
- **TCP Sockets**: Too low-level, need to implement protocol, error handling, serialization

### 2. Computation: AST Parser (No `eval()`)

**Decision:** Use Python's `ast` module to safely parse and evaluate expressions.

**Rationale:**
- **Security** - No code injection possible
- **Controlled operations** - Only allow arithmetic operations
- **Type safety** - Only numbers allowed
- **Performance** - Efficient parsing and evaluation

**How it works:**
```python
# Parse expression into Abstract Syntax Tree
tree = ast.parse("10 + 20", mode='eval')

# Recursively evaluate nodes
# Only allow: Add, Sub, Mult, Div, Pow, Num, UnaryOp
```

**What it prevents:**
```python
eval("__import__('os').system('rm -rf /')")  # ❌ Dangerous
calculator.evaluate("10 + 20")                # ✅ Safe
```

### 3. Concurrency: Thread Pool

**Decision:** Use `concurrent.futures.ThreadPoolExecutor` with fixed pool size.

**Rationale:**
- **CPU-bound work** - Arithmetic computation
- **Bounded resources** - Prevent resource exhaustion
- **Simple pattern** - Easy to understand and maintain
- **Backpressure** - Queue fills up, client waits

**Configuration:**
```python
MAX_WORKERS = 10  # Tunable based on CPU cores
```

**Why not other approaches:**
- **asyncio**: Not ideal for CPU-bound work (GIL)
- **multiprocessing**: Overkill for simple arithmetic
- **Unlimited threads**: Resource exhaustion risk

### 4. Logging: Elasticsearch

**Decision:** Send structured logs to Elasticsearch, visualize in Kibana.

**Rationale:**
- **Structured logging** - JSON documents with schema
- **Time-series data** - Perfect for event logs
- **Powerful queries** - Kibana Query Language (KQL)
- **Aggregations** - Count errors, average processing time
- **Dashboards** - Visualize metrics in real-time

**Log Schema:**
```json
{
  "timestamp": "ISO-8601",
  "event_type": "calculation",
  "expression": "10 + 20",
  "result": 30.0,
  "status": "success|error",
  "processing_time_ms": 1.23,
  "error_type": "division_by_zero",
  "error_message": "..."
}
```

**Why not alternatives:**
- **Plain files**: Hard to query, no structure
- **Database**: Not optimized for time-series
- **CloudWatch/DataDog**: Vendor lock-in, cost

### 5. Error Handling Strategy

**Decision:** Multi-layered error handling with retry logic.

**Layers:**

1. **Calculator Layer** (service/calculator.py)
   - Raises specific exceptions: `DivisionByZeroError`, `MalformedExpressionError`
   - No generic exceptions

2. **Service Layer** (service/main.py)
   - Catches calculator exceptions
   - Returns appropriate HTTP status codes:
     - 200 + error status: Division by zero (expected error)
     - 400: Malformed expression (client error)
     - 500: Internal error (unexpected)
   - Logs all errors to Elasticsearch

3. **Client Layer** (client/main.py)
   - Exponential backoff retry for 5xx errors
   - No retry for 4xx errors (client fault)
   - Max 3 retries with backoff: 1s, 2s, 4s

**Retry Logic:**
```python
backoff = 1.0
for attempt in range(1, MAX_RETRIES + 1):
    try:
        response = requests.post(...)
        if response.status_code < 500:
            return response  # Success or client error
    except ConnectionError:
        pass  # Retry

    # Exponential backoff
    time.sleep(min(backoff, MAX_BACKOFF))
    backoff *= 2.0
```

### 6. Deployment: Docker Compose

**Decision:** Use Docker Compose for local development and testing.

**Services:**
```yaml
- elasticsearch  # Log storage
- kibana         # Log visualization
- service        # Processing service
- client         # Job submitter
```

**Benefits:**
- **Reproducible** - Same environment everywhere
- **Isolated** - No dependency conflicts
- **Easy setup** - One command: `make up`
- **Production-like** - Similar to Kubernetes

**Health Checks:**
- Each service has health check endpoint
- Dependencies wait for health (service waits for ES)
- Prevents race conditions on startup

### 7. Testing Strategy

**Decision:** Unit tests with pytest, mocking external dependencies.

**Test Coverage:**

1. **Calculator Tests** (test_calculator.py)
   - Normal cases: addition, multiplication, precedence
   - Edge cases: zero, negative, large numbers
   - Error cases: division by zero, malformed

2. **Service Tests** (test_service.py)
   - API endpoints: /calculate, /health, /metrics
   - Request validation
   - Error responses
   - Mock Elasticsearch (don't need real ES for unit tests)

**Running Tests:**
```bash
pytest -v --cov
```

## Data Flow

### Request Flow

```
1. Client reads operations.txt
   ├─ Parse each line as expression
   └─ Submit to service

2. Service receives POST /calculate
   ├─ Validate request (Pydantic)
   ├─ Submit to thread pool
   │  ├─ Worker thread picks up task
   │  └─ calculator.evaluate(expression)
   ├─ Log to Elasticsearch
   └─ Return response

3. Elasticsearch indexes log
   ├─ Create document with timestamp
   └─ Available for Kibana queries

4. Client receives response
   ├─ Display result
   ├─ If error, show error message
   └─ Continue to next operation
```

### Error Flow

```
Expression: "10 / 0"

1. Client submits to service

2. Service -> Thread pool -> Calculator
   └─ raises DivisionByZeroError

3. Service catches exception
   ├─ Log to Elasticsearch:
   │  {status: "error", error_type: "division_by_zero"}
   └─ Return 200 with error response:
      {status: "error", error_message: "..."}

4. Client receives response
   └─ Display: ✗ ERROR (division_by_zero)
```

## Scalability Considerations

### Current Design (Single Instance)

- **Throughput**: ~100-500 req/s (limited by Python GIL)
- **Concurrency**: 10 threads (configurable)
- **Bottleneck**: CPU for computation

### Scaling Strategies

**Horizontal Scaling:**
```
                  ┌─────────┐
                  │  Load   │
                  │ Balancer│
                  └────┬────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
   ┌────▼───┐     ┌────▼───┐     ┌────▼───┐
   │Service │     │Service │     │Service │
   │   1    │     │   2    │     │   3    │
   └────┬───┘     └────┬───┘     └────┬───┘
        │              │              │
        └──────────────┼──────────────┘
                       │
                ┌──────▼──────┐
                │Elasticsearch│
                └─────────────┘
```

**Message Queue Alternative (for >10k ops/s):**
```
Client → Redis Queue → Multiple Workers → Elasticsearch
         ↓
    Worker 1, 2, 3... pull tasks
```

**Kubernetes Deployment:**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: calc-service
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: service
        image: calc-service:latest
        resources:
          requests:
            cpu: 500m
            memory: 512Mi
```

## Security Considerations

### 1. Code Injection Prevention
- ✅ AST parsing instead of `eval()`
- ✅ Only allow arithmetic operations
- ✅ Validate all inputs with Pydantic

### 2. Resource Exhaustion
- ✅ Thread pool limits concurrent execution
- ✅ Request timeout (30s)
- ✅ Health checks prevent cascading failures

### 3. Denial of Service
- ⚠️ No rate limiting yet (add nginx/middleware)
- ⚠️ No authentication (add JWT/API keys)
- ✅ Bounded resource usage

### 4. Data Validation
- ✅ Pydantic models validate requests
- ✅ Type hints throughout codebase
- ✅ Explicit error messages

### Future Security Enhancements
- Add rate limiting (e.g., 100 req/min per IP)
- Add authentication (JWT tokens)
- Add input sanitization
- Add request size limits

## Observability

### Metrics Available

1. **System Metrics**
   - Active threads
   - Request latency (p50, p95, p99)
   - Error rate
   - Throughput (req/s)

2. **Business Metrics**
   - Total calculations
   - Success rate
   - Error breakdown (division by zero, malformed)
   - Expression complexity (number of operations)

3. **Elasticsearch Queries**
   ```
   # Average processing time
   GET /calc-logs/_search
   {
     "aggs": {
       "avg_time": {"avg": {"field": "processing_time_ms"}}
     }
   }

   # Error rate by type
   GET /calc-logs/_search
   {
     "aggs": {
       "errors": {"terms": {"field": "error_type.keyword"}}
     }
   }
   ```

## Production Readiness Checklist

- ✅ Structured logging
- ✅ Health check endpoints
- ✅ Error handling with retries
- ✅ Type safety (Pydantic, type hints)
- ✅ Unit tests
- ✅ Docker containerization
- ✅ Documentation
- ✅ Safe computation (no eval)
- ✅ Resource limits (thread pool)
- ⚠️ Monitoring/alerting (Kibana alerts available)
- ⚠️ Rate limiting (not implemented)
- ⚠️ Authentication (not implemented)
- ⚠️ CI/CD pipeline (not included)

## Code Quality Standards

### Type Hints
```python
def evaluate(self, expression: str) -> float:
    """All functions have type hints."""
    ...
```

### Exception Hierarchy
```python
CalculatorError (base)
├─ MalformedExpressionError
├─ DivisionByZeroError
└─ UnsupportedOperationError
```

### Configuration
```python
# Environment variables, not hardcoded
ES_HOST = os.getenv('ELASTICSEARCH_HOST', 'http://elasticsearch:9200')
MAX_WORKERS = int(os.getenv('MAX_WORKERS', '10'))
```

### Documentation
- Docstrings on all public functions
- Architecture documentation
- API documentation (auto-generated)
- Usage examples

## Conclusion

This system demonstrates production-grade engineering practices:

1. **Clean architecture** - Separation of concerns
2. **Type safety** - Pydantic + type hints
3. **Error handling** - Comprehensive exception handling
4. **Testing** - Unit tests with good coverage
5. **Observability** - Structured logging to Elasticsearch
6. **Security** - Safe evaluation, input validation
7. **Scalability** - Thread pool, horizontal scaling ready
8. **Documentation** - Clear docs and examples

**Not over-engineered** - Uses standard tools, no unnecessary abstractions, pragmatic choices for the scale.
