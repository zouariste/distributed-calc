# Usage Examples

## Running the System

### Start Everything
```bash
cd distributed-calc
make up
```

This will:
1. Build Docker images for client and service
2. Start Elasticsearch and Kibana
3. Start the processing service
4. Run the client to process operations.txt

### View Logs
```bash
# All services
make logs

# Just the service
make logs-service

# Just the client
make logs-client
```

### Stop Everything
```bash
make down
```

## Example API Calls

### Using curl

#### Simple Calculation
```bash
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "10 + 20 * 3"}'
```

**Response:**
```json
{
  "expression": "10 + 20 * 3",
  "result": 70.0,
  "status": "success",
  "processing_time_ms": 1.23
}
```

#### Complex Expression
```bash
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "100 + 50 * 2 - 30 / 5"}'
```

**Response:**
```json
{
  "expression": "100 + 50 * 2 - 30 / 5",
  "result": 194.0,
  "status": "success",
  "processing_time_ms": 0.85
}
```

#### Division by Zero
```bash
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "10 / 0"}'
```

**Response:**
```json
{
  "expression": "10 / 0",
  "result": null,
  "status": "error",
  "processing_time_ms": 0.45,
  "error_type": "division_by_zero",
  "error_message": "Division by zero"
}
```

#### Malformed Expression
```bash
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "10 ++ 20"}'
```

**Response:**
```json
{
  "detail": "Invalid syntax: ..."
}
```
**Status Code:** 400

### Health Check
```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": 1702123456.789
}
```

### Metrics
```bash
curl http://localhost:8000/metrics
```

**Response:**
```json
{
  "max_workers": 10,
  "active_tasks": 0
}
```

## Using Python Requests

```python
import requests

# Service URL
SERVICE_URL = "http://localhost:8000"

# Calculate
response = requests.post(
    f"{SERVICE_URL}/calculate",
    json={"expression": "10 + 20 * 3"}
)

if response.status_code == 200:
    data = response.json()
    if data['status'] == 'success':
        print(f"Result: {data['result']}")
        print(f"Processing time: {data['processing_time_ms']}ms")
    else:
        print(f"Error: {data['error_message']}")
```

## Example Client Output

```
Arithmetic Processing Client
Service URL: http://service:8000
Operations file: /app/operations.txt
Max retries: 3
------------------------------------------------------------
Waiting for service at http://service:8000...
✓ Service is ready

Processing 20 operations...

[1/20] 38 - 83 - 52 + 30 - 24 - 89 / 66 + 18 / 7 * 77
  ✓ Result: 126.56515151515152
  ⏱  Processing time: 1.45ms

[2/20] 57 + 87 - 24 * 27 / 8 + 53 - 87 * 6 * 60 - 30
  ✓ Result: -31177.0
  ⏱  Processing time: 0.92ms

[3/20] 100 + 50 * 2 - 30 / 5
  ✓ Result: 194.0
  ⏱  Processing time: 0.78ms

...

[7/20] 200 + 100 / 0
  ✗ ERROR (division_by_zero): Division by zero

...

[11/20] invalid expression +++
  ✗ ERROR (malformed_expression): Invalid syntax: ...

...

============================================================
Summary:
  Total: 20
  ✓ Success: 17
  ✗ Errors: 3 (malformed/division by zero)
  ✗ Failed: 0 (service unreachable)
============================================================
```

## Example Elasticsearch Log Document

```json
{
  "@timestamp": "2025-12-09T10:30:45.123Z",
  "level": "INFO",
  "logger": "calc-service",
  "message": "Calculation: 10 + 20 * 3 -> success",
  "module": "main",
  "function": "calculate",
  "line": 98,
  "event_type": "calculation",
  "expression": "10 + 20 * 3",
  "result": 70.0,
  "status": "success",
  "processing_time_ms": 1.23
}
```

## Example Error Log Document

```json
{
  "@timestamp": "2025-12-09T10:31:12.456Z",
  "level": "ERROR",
  "logger": "calc-service",
  "message": "Calculation: 10 / 0 -> error",
  "module": "main",
  "function": "calculate",
  "line": 120,
  "event_type": "calculation",
  "expression": "10 / 0",
  "result": null,
  "status": "error",
  "processing_time_ms": 0.45,
  "error_type": "division_by_zero",
  "error_message": "Division by zero"
}
```

## Testing Locally Without Docker

### Service
```bash
cd service
pip install -r requirements.txt
ELASTICSEARCH_HOST=http://localhost:9200 python main.py
```

### Client
```bash
cd client
pip install -r requirements.txt
SERVICE_URL=http://localhost:8000 OPERATIONS_FILE=../operations.txt python main.py
```

## Running Tests

### All Tests
```bash
cd tests
pip install -r requirements.txt
pytest -v
```

### Specific Test File
```bash
pytest test_calculator.py -v
pytest test_service.py -v
```

### With Coverage
```bash
pytest --cov=../service --cov-report=html
```

### Example Test Output
```
tests/test_calculator.py::TestSafeCalculator::test_simple_addition PASSED
tests/test_calculator.py::TestSafeCalculator::test_simple_subtraction PASSED
tests/test_calculator.py::TestSafeCalculator::test_operator_precedence PASSED
tests/test_calculator.py::TestSafeCalculator::test_division_by_zero PASSED
tests/test_calculator.py::TestSafeCalculator::test_malformed_expression PASSED
tests/test_service.py::TestServiceAPI::test_health_endpoint PASSED
tests/test_service.py::TestServiceAPI::test_calculate_simple_addition PASSED
tests/test_service.py::TestServiceAPI::test_calculate_division_by_zero PASSED
...

======================== 45 passed in 2.34s ========================
```

## Performance Testing

### Load Test with Apache Bench
```bash
# Install Apache Bench (ab)
# macOS: already installed
# Ubuntu: apt-get install apache2-utils

# Test with 1000 requests, 10 concurrent
ab -n 1000 -c 10 -p payload.json -T application/json \
   http://localhost:8000/calculate
```

**payload.json:**
```json
{"expression": "10 + 20 * 3"}
```

### Load Test with Python
```python
import concurrent.futures
import requests
import time

SERVICE_URL = "http://localhost:8000/calculate"
EXPRESSION = "100 + 50 * 2 - 30 / 5"

def send_request(n):
    response = requests.post(
        SERVICE_URL,
        json={"expression": EXPRESSION}
    )
    return response.json()

# Send 100 requests concurrently
start = time.time()
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
    futures = [executor.submit(send_request, i) for i in range(100)]
    results = [f.result() for f in futures]

duration = time.time() - start
print(f"Completed 100 requests in {duration:.2f}s")
print(f"Throughput: {100/duration:.2f} req/s")
```

## Environment Variables

### Service Configuration
```bash
# Elasticsearch connection
ELASTICSEARCH_HOST=http://elasticsearch:9200

# Worker pool size
MAX_WORKERS=10
```

### Client Configuration
```bash
# Service URL
SERVICE_URL=http://service:8000

# Operations file path
OPERATIONS_FILE=/app/operations.txt

# Retry configuration
MAX_RETRIES=3
INITIAL_BACKOFF=1.0
MAX_BACKOFF=30.0
BACKOFF_MULTIPLIER=2.0
REQUEST_TIMEOUT=30
```

## Monitoring in Kibana

1. Open browser: `http://localhost:5601`
2. Navigate to: Analytics → Discover
3. Create data view: `calc-logs*`
4. View logs in real-time
5. Create dashboards (see KIBANA_GUIDE.md)

## API Documentation

Interactive API docs available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI Schema: `http://localhost:8000/openapi.json`
