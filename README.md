# Distributed Arithmetic Processing System - Company Documentation

## Overview

Production-grade distributed Python system for processing arithmetic operations with full observability and batch API support.

**Tech Stack:** FastAPI, Elasticsearch, Kibana, Docker

---

## System Architecture

```
┌─────────┐         HTTP/REST        ┌─────────────┐
│ Client  │ ────────────────────────>│  Service    │
│         │ <────────────────────────│ (FastAPI)   │
└─────────┘         JSON             └─────────────┘
     │                                       │
     │                                       │ Thread Pool
     │                                       │ (Worker Pool)
     │                                       │
     │                                       ▼
     │                              ┌─────────────────┐
     │                              │ Safe Calculator │
     │                              └─────────────────┘
     │                                       │
     │                                       │ Logs
     ▼                                       ▼
┌──────────────────────────────────────────────────┐
│            Elasticsearch                         │
└──────────────────────────────────────────────────┘
                      │
                      │ Visualize
                      ▼
              ┌─────────────┐
              │   Kibana    │
              └─────────────┘
```

**Key Components:**
- **FastAPI Service**: REST API with async support, auto-documentation
- **Thread Pool**: Parallel processing (10 workers, configurable)
- **Safe Calculator**: AST-based parser (no `eval()` - prevents code injection)
- **Elasticsearch**: Structured logging for all operations
- **Kibana**: Real-time monitoring and dashboards

---

## API Endpoints

| Endpoint | Method | Description | Limit |
|----------|--------|-------------|-------|
| `/calculate` | POST | Single expression | 1 |
| `/calculate/batch` | POST | JSON array of expressions | 1,000 |
| `/calculate/file` | POST | Upload file with expressions | 10,000 |
| `/health` | GET | Health check | - |
| `/metrics` | GET | System metrics | - |

**Interactive API Docs:** http://localhost:8000/docs

---

## Quick Start

```bash
# Start entire stack
make up

# Test single calculation
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "10 + 20 * 3"}'

# Batch processing
curl -X POST http://localhost:8000/calculate/batch \
  -H "Content-Type: application/json" \
  -d '{"expressions": ["10+20", "30*40", "50/2"]}'

# File upload
curl -X POST http://localhost:8000/calculate/file \
  -F "file=@operations.txt"

# Access Kibana
open http://localhost:5601
```

---

## Response Format

**Success:**
```json
{
  "expression": "10 + 20 * 3",
  "result": 70.0,
  "status": "success",
  "processing_time_ms": 1.23
}
```

**Error:**
```json
{
  "expression": "10 / 0",
  "result": null,
  "status": "error",
  "error_type": "division_by_zero",
  "error_message": "Division by zero",
  "processing_time_ms": 0.45
}
```

**Batch Response:**
```json
{
  "total": 5,
  "success": 3,
  "errors": 2,
  "processing_time_ms": 12.45,
  "results": [...]
}
```

---

## Key Features

**Security:**
- AST parsing prevents code injection
- Input validation with Pydantic models
- No `eval()` - only arithmetic operations allowed

**Reliability:**
- Client retry with exponential backoff (3 attempts)
- Thread pool prevents resource exhaustion
- 30s request timeout
- Health checks on all services

**Observability:**
- Structured JSON logs to Elasticsearch
- Real-time Kibana dashboards
- Metrics: processing time, success rate, error types
- Query examples: `status:error`, `processing_time_ms>100`

**Performance:**
- Parallel processing (thread pool)
- ~100-500 requests/second
- ~1-2ms latency per calculation
- Horizontal scaling ready

---

## Error Handling

| Error Type | HTTP Code | Description |
|-----------|-----------|-------------|
| Malformed expression | 400 | Invalid syntax (e.g., "10 ++ 20") |
| Division by zero | 200* | Caught and returned as error status |
| Service unavailable | 503 | Client auto-retries 3x |

*Returns 200 with error details in response body to allow batch processing to continue.

---

## Deployment

**Requirements:**
- Docker & Docker Compose
- 4GB RAM minimum
- Ports: 8000 (API), 9200 (Elasticsearch), 5601 (Kibana)

**Commands:**
```bash
make up          # Start all services
make down        # Stop all services
make logs        # View logs
make test        # Run unit tests (50+ tests)
make clean       # Remove all containers/volumes
```

**Environment Variables:**
```bash
# Service
ELASTICSEARCH_HOST=http://elasticsearch:9200
MAX_WORKERS=10

# Client
SERVICE_URL=http://service:8000
MAX_RETRIES=3
REQUEST_TIMEOUT=30
```

---

## Monitoring with Kibana

**Access:** http://localhost:5601

**Setup:**
1. Create data view: `calc-logs*`
2. Set timestamp field: `timestamp`
3. Navigate to Discover

**Example Queries (KQL):**
```
status: "error"                    # All errors
error_type: "division_by_zero"     # Specific error type
processing_time_ms > 100           # Slow operations
status: "error" AND @timestamp >= now-15m  # Recent errors
```

**Dashboard Visualizations:**
- Success/Error rate (Pie chart)
- Processing time over time (Line chart)
- Error types breakdown (Bar chart)
- Operations per second (Metric)

---

## Testing

**Run Tests:**
```bash
cd tests
pip install -r requirements.txt
pytest -v
```

**Coverage:**
- 50+ unit tests
- Calculator tests: normal, edge cases, errors
- Service API tests: endpoints, validation, batch processing
- Security tests: code injection prevention

---

## Scaling Strategies

**Horizontal Scaling:**
```
Load Balancer → [Service 1, Service 2, Service 3] → Elasticsearch
```

**For >10k ops/sec:**
```
Client → Message Queue (Redis/RabbitMQ) → Workers (N) → Elasticsearch
```

**Kubernetes Ready:**
- Stateless service design
- Health check endpoints
- Environment-based configuration
- Container orchestration compatible

---

## Integration Examples

**Python:**
```python
import requests

# Single calculation
response = requests.post(
    "http://localhost:8000/calculate",
    json={"expression": "10 + 20 * 3"}
)
print(response.json()["result"])  # 70.0

# Batch processing
response = requests.post(
    "http://localhost:8000/calculate/batch",
    json={"expressions": ["10+20", "30*40", "50/2"]}
)
results = response.json()
print(f"Success: {results['success']}/{results['total']}")
```
---

## Project Structure

```
distributed-calc/
├── client/          # Client application with retry logic
├── service/         # FastAPI service + calculator + logging
├── tests/           # 50+ unit tests
├── operations.txt   # Sample input file (20 expressions)
├── docker-compose.yml
└── Makefile         # Easy commands
```

---

## Summary

This is a production-grade distributed arithmetic processing system demonstrating:
- Clean architecture with separation of concerns
- Security-first design (AST parsing, input validation)
- Full observability (Elasticsearch + Kibana)
- Comprehensive error handling
- Scalability (horizontal scaling ready)
- Type safety throughout
- Extensive testing (50+ tests)
- Professional documentation

**One command to deploy:** `make up`
