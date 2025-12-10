# Quick Start Guide

## Prerequisites

- Docker and Docker Compose installed
- At least 4GB RAM available for containers
- Ports 8000, 9200, 5601 available

## 1. Start the System (30 seconds)

```bash
cd distributed-calc
make up
```

This command will:
1. Build Docker images (~60 seconds first time)
2. Start Elasticsearch (~20 seconds)
3. Start Kibana (~15 seconds)
4. Start processing service (~5 seconds)
5. Run client to process operations.txt

## 2. View Results

The client will automatically process all operations from `operations.txt` and display results:

```
[1/20] 38 - 83 - 52 + 30 - 24 - 89 / 66 + 18 / 7 * 77
  ✓ Result: 126.56515151515152
  ⏱  Processing time: 1.45ms

[2/20] 57 + 87 - 24 * 27 / 8 + 53 - 87 * 6 * 60 - 30
  ✓ Result: -31177.0
  ⏱  Processing time: 0.92ms

...

Summary:
  ✓ Success: 17
  ✗ Errors: 3
```

## 3. Access Services

| Service | URL | Description |
|---------|-----|-------------|
| **API** | http://localhost:8000 | Processing service |
| **API Docs** | http://localhost:8000/docs | Interactive Swagger UI |
| **Elasticsearch** | http://localhost:9200 | Log storage |
| **Kibana** | http://localhost:5601 | Log visualization |

## 4. Test the API Manually

```bash
# Simple calculation
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "10 + 20 * 3"}'

# Result: {"expression":"10 + 20 * 3","result":70.0,"status":"success",...}
```

## 5. View Logs in Kibana

1. Open browser: http://localhost:5601
2. Wait for Kibana to load (~30 seconds)
3. Go to: **Menu → Management → Stack Management → Data Views**
4. Click **Create data view**
5. Enter:
   - Name: `calc-logs`
   - Index pattern: `calc-logs*`
   - Timestamp field: `timestamp`
6. Click **Save**
7. Go to: **Menu → Analytics → Discover**
8. You'll see all calculation logs

**Example queries:**
- All errors: `status:error`
- Division by zero: `error_type:division_by_zero`
- Slow operations: `processing_time_ms>100`

## 6. Run Tests

```bash
cd tests
pip install -r requirements.txt
pytest -v
```

Expected output:
```
======================== 45 passed in 2.34s ========================
```

## 7. Stop the System

```bash
make down
```

## 8. Clean Everything

```bash
make clean
```

This removes all containers, volumes, and built images.

## Common Issues

### Port Already in Use
```
Error: port 8000 already allocated
```
**Solution:** Stop the service using that port or change port in docker-compose.yml

### Elasticsearch Not Starting
```
Error: max virtual memory areas vm.max_map_count too low
```
**Solution (Linux):**
```bash
sudo sysctl -w vm.max_map_count=262144
```

### Client Can't Connect to Service
```
Error: Connection refused
```
**Solution:** Wait for service to be ready (check health):
```bash
curl http://localhost:8000/health
```

## Next Steps

1. **Modify operations.txt** - Add your own arithmetic expressions
2. **Run again** - `make up` processes the file again
3. **Check Kibana** - View logs and create dashboards
4. **Read docs** - See ARCHITECTURE.md for deep dive
5. **Run tests** - See test_*.py files for examples

## Architecture Overview

```
operations.txt → Client → REST API → Service (Thread Pool) → Calculator
                                        ↓
                                   Elasticsearch → Kibana
```

## Files to Edit

- `operations.txt` - Add/modify arithmetic expressions
- `docker-compose.yml` - Change ports or environment variables
- `service/main.py` - Modify API behavior
- `client/main.py` - Modify client behavior

## Performance

- **Throughput**: ~100-500 requests/second
- **Latency**: ~1-2ms per calculation
- **Concurrency**: 10 threads (configurable via MAX_WORKERS)

## Development Mode

To run without Docker (for development):

### Terminal 1: Elasticsearch
```bash
docker run -d -p 9200:9200 -e "discovery.type=single-node" \
  docker.elastic.co/elasticsearch/elasticsearch:8.12.0
```

### Terminal 2: Service
```bash
cd service
pip install -r requirements.txt
ELASTICSEARCH_HOST=http://localhost:9200 python main.py
```

### Terminal 3: Client
```bash
cd client
pip install -r requirements.txt
SERVICE_URL=http://localhost:8000 OPERATIONS_FILE=../operations.txt python main.py
```

That's it! You're up and running.

For more details, see:
- **README.md** - Full documentation
- **ARCHITECTURE.md** - Design decisions
- **EXAMPLES.md** - More usage examples
- **KIBANA_GUIDE.md** - Dashboard setup
