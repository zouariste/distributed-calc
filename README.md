# Distributed Arithmetic Processing System

A production-grade distributed Python system for processing arithmetic operations with observability.

## Architecture

```
┌─────────┐         HTTP/REST        ┌─────────────┐
│ Client  │ ────────────────────────>│  Service    │
│         │ <────────────────────────│ (FastAPI)   │
└─────────┘         JSON              └─────────────┘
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

## Key Design Decisions

1. **REST API**: FastAPI for async processing, validation, auto-docs
2. **Thread Pool**: `concurrent.futures.ThreadPoolExecutor` for parallel computation
3. **Safe Evaluation**: AST parsing (no `eval()`) to prevent code injection
4. **Logging**: Structured logs to Elasticsearch for observability
5. **Error Handling**: Retries with exponential backoff, circuit breaker pattern
6. **Containerization**: Docker Compose for easy deployment

## Project Structure

```
distributed-calc/
├── client/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py              # Client logic with retry
│   └── config.py            # Configuration
├── service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py              # FastAPI service
│   ├── calculator.py        # Safe expression evaluator
│   ├── worker_pool.py       # Thread pool manager
│   └── es_logger.py         # Elasticsearch logging
├── tests/
│   ├── test_calculator.py
│   └── test_service.py
├── docker-compose.yml
├── Makefile
├── operations.txt           # Input file
└── README.md
```

## Quick Start

```bash
# Build and run everything
make up

# View logs
make logs

# Run tests
make test

# Stop everything
make down
```

## API Endpoints

- `POST /calculate` - Submit single arithmetic expression
- `POST /calculate/batch` - Submit array of expressions (up to 1,000)
- `POST /calculate/file` - Upload file with expressions (up to 10,000)
- `GET /health` - Health check
- `GET /metrics` - Basic metrics

## Example Request

```bash
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "10 + 20 * 3"}'
```

Response:
```json
{
  "expression": "10 + 20 * 3",
  "result": 70.0,
  "status": "success",
  "processing_time_ms": 1.23
}
```

## Batch Processing via API

The service supports batch processing through API endpoints:

### 1. JSON Array (up to 1,000 expressions)
```bash
curl -X POST http://localhost:8000/calculate/batch \
  -H "Content-Type: application/json" \
  -d '{"expressions": ["10+20", "30*40", "50/2"]}'
```

### 2. File Upload (up to 10,000 expressions)
```bash
curl -X POST http://localhost:8000/calculate/file \
  -F "file=@operations.txt"
```

**See [BATCH_API_GUIDE.md](BATCH_API_GUIDE.md) for detailed examples and usage.**

## Kibana Dashboards

Access Kibana at `http://localhost:5601`

Example queries:
- Failed operations: `status:error`
- Slow operations: `processing_time_ms:>100`
- Division by zero: `error_type:division_by_zero`

## Error Handling

- **Malformed expressions**: Returns 400 with error details
- **Division by zero**: Caught and logged, returns error
- **Service down**: Client retries with exponential backoff (3 attempts)
- **Timeout**: 30s timeout per request
