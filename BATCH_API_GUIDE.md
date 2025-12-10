# Batch API Guide

The service now supports **batch processing** via API endpoints, allowing you to submit multiple expressions or upload files directly through HTTP requests.

---

## 📌 Available Endpoints

| Endpoint | Method | Description | Max Limit |
|----------|--------|-------------|-----------|
| `/calculate` | POST | Single expression | 1 |
| `/calculate/batch` | POST | Array of expressions (JSON) | 1,000 |
| `/calculate/file` | POST | Upload file with expressions | 10,000 |

---

## 1️⃣ Single Expression (Original)

### Request
```bash
curl -X POST http://localhost:8000/calculate \
  -H "Content-Type: application/json" \
  -d '{"expression": "10 + 20 * 3"}'
```

### Response
```json
{
  "expression": "10 + 20 * 3",
  "result": 70.0,
  "status": "success",
  "processing_time_ms": 1.23,
  "error_type": null,
  "error_message": null
}
```

---

## 2️⃣ Batch Array (JSON)

### Request
```bash
curl -X POST http://localhost:8000/calculate/batch \
  -H "Content-Type: application/json" \
  -d '{
    "expressions": [
      "10 + 20",
      "50 * 30 - 10",
      "100 / 0",
      "invalid +++",
      "200 - 50 + 25"
    ]
  }'
```

### Response
```json
{
  "total": 5,
  "success": 3,
  "errors": 2,
  "processing_time_ms": 12.45,
  "results": [
    {
      "expression": "10 + 20",
      "result": 30.0,
      "status": "success",
      "processing_time_ms": 0.82,
      "error_type": null,
      "error_message": null
    },
    {
      "expression": "50 * 30 - 10",
      "result": 1490.0,
      "status": "success",
      "processing_time_ms": 0.91,
      "error_type": null,
      "error_message": null
    },
    {
      "expression": "100 / 0",
      "result": null,
      "status": "error",
      "processing_time_ms": 0.45,
      "error_type": "division_by_zero",
      "error_message": "Division by zero"
    },
    {
      "expression": "invalid +++",
      "result": null,
      "status": "error",
      "processing_time_ms": 0.33,
      "error_type": "malformed_expression",
      "error_message": "Invalid syntax: ..."
    },
    {
      "expression": "200 - 50 + 25",
      "result": 175.0,
      "status": "success",
      "processing_time_ms": 0.88,
      "error_type": null,
      "error_message": null
    }
  ]
}
```

---

## 3️⃣ File Upload

### Request
```bash
curl -X POST http://localhost:8000/calculate/file \
  -F "file=@operations.txt"
```

**operations.txt** (one expression per line):
```
10 + 20
50 * 30 - 10
100 / 5
200 - 100 + 50
999 / 3
```

### Response
```json
{
  "total": 5,
  "success": 5,
  "errors": 0,
  "processing_time_ms": 15.67,
  "results": [
    {
      "expression": "10 + 20",
      "result": 30.0,
      "status": "success",
      "processing_time_ms": 0.82
    },
    {
      "expression": "50 * 30 - 10",
      "result": 1490.0,
      "status": "success",
      "processing_time_ms": 0.91
    },
    ...
  ]
}
```

---

## 🐍 Python Examples

### 1. Batch Array Request

```python
import requests

url = "http://localhost:8000/calculate/batch"

# Prepare batch of expressions
expressions = [
    "10 + 20 * 3",
    "100 + 50 * 2 - 30 / 5",
    "45 * 2 + 18 / 3 - 7",
    "200 + 100 / 0",  # Will error
    "999 - 111 + 222 / 3 * 4"
]

# Send request
response = requests.post(url, json={"expressions": expressions})
data = response.json()

# Process results
print(f"Total: {data['total']}")
print(f"Success: {data['success']}")
print(f"Errors: {data['errors']}")
print(f"Processing time: {data['processing_time_ms']:.2f}ms\n")

for result in data['results']:
    if result['status'] == 'success':
        print(f"✓ {result['expression']} = {result['result']}")
    else:
        print(f"✗ {result['expression']} - {result['error_type']}: {result['error_message']}")
```

**Output:**
```
Total: 5
Success: 4
Errors: 1
Processing time: 12.45ms

✓ 10 + 20 * 3 = 70.0
✓ 100 + 50 * 2 - 30 / 5 = 194.0
✓ 45 * 2 + 18 / 3 - 7 = 89.0
✗ 200 + 100 / 0 - division_by_zero: Division by zero
✓ 999 - 111 + 222 / 3 * 4 = 1184.0
```

---

### 2. File Upload Request

```python
import requests

url = "http://localhost:8000/calculate/file"

# Upload file
with open('operations.txt', 'rb') as f:
    files = {'file': ('operations.txt', f, 'text/plain')}
    response = requests.post(url, files=files)

data = response.json()

# Process results
print(f"Processed {data['total']} expressions from file")
print(f"Success: {data['success']}, Errors: {data['errors']}")
print(f"Total processing time: {data['processing_time_ms']:.2f}ms\n")

# Show first 5 results
for result in data['results'][:5]:
    status_symbol = "✓" if result['status'] == 'success' else "✗"
    if result['status'] == 'success':
        print(f"{status_symbol} {result['expression']} = {result['result']}")
    else:
        print(f"{status_symbol} {result['expression']} - ERROR: {result['error_message']}")
```

---

### 3. Large Batch Processing (with Progress)

```python
import requests
from tqdm import tqdm  # pip install tqdm

url = "http://localhost:8000/calculate/batch"

# Generate large batch
expressions = [f"{i} + {i*2} - {i//2}" for i in range(1, 1001)]

# Split into chunks (API limit: 1000 per batch)
chunk_size = 1000
total_success = 0
total_errors = 0

for i in tqdm(range(0, len(expressions), chunk_size), desc="Processing batches"):
    chunk = expressions[i:i+chunk_size]

    response = requests.post(url, json={"expressions": chunk})
    data = response.json()

    total_success += data['success']
    total_errors += data['errors']

print(f"\nTotal Success: {total_success}")
print(f"Total Errors: {total_errors}")
```

---

## 🌐 JavaScript/Node.js Examples

### 1. Batch Array (axios)

```javascript
const axios = require('axios');

const url = 'http://localhost:8000/calculate/batch';

const expressions = [
  '10 + 20 * 3',
  '100 + 50 * 2 - 30 / 5',
  '45 * 2 + 18 / 3 - 7'
];

axios.post(url, { expressions })
  .then(response => {
    const data = response.data;
    console.log(`Total: ${data.total}`);
    console.log(`Success: ${data.success}`);
    console.log(`Errors: ${data.errors}\n`);

    data.results.forEach(result => {
      if (result.status === 'success') {
        console.log(`✓ ${result.expression} = ${result.result}`);
      } else {
        console.log(`✗ ${result.expression} - ${result.error_message}`);
      }
    });
  })
  .catch(error => console.error('Error:', error));
```

---

### 2. File Upload (FormData)

```javascript
const axios = require('axios');
const FormData = require('form-data');
const fs = require('fs');

const url = 'http://localhost:8000/calculate/file';
const form = new FormData();

form.append('file', fs.createReadStream('operations.txt'));

axios.post(url, form, {
  headers: form.getHeaders()
})
  .then(response => {
    const data = response.data;
    console.log(`Processed ${data.total} expressions`);
    console.log(`Success: ${data.success}, Errors: ${data.errors}`);
  })
  .catch(error => console.error('Error:', error));
```

---

## 💡 Use Cases

### 1. Bulk Processing
Process large batches of calculations efficiently:
```bash
# Upload file with 10,000 expressions
curl -X POST http://localhost:8000/calculate/file \
  -F "file=@large_operations.txt"
```

### 2. API Integration
Integrate with other services:
```python
# Fetch expressions from database
expressions = db.query("SELECT expression FROM calculations WHERE status='pending'")

# Process in batch
response = requests.post(
    "http://localhost:8000/calculate/batch",
    json={"expressions": [e.expression for e in expressions]}
)

# Update database with results
for expr, result in zip(expressions, response.json()['results']):
    db.update(expr.id, result=result['result'], status=result['status'])
```

### 3. Streaming Large Files
Process very large files in chunks:
```python
def process_large_file(filepath, batch_size=1000):
    with open(filepath, 'r') as f:
        batch = []
        for line in f:
            batch.append(line.strip())

            if len(batch) >= batch_size:
                # Process batch
                response = requests.post(
                    "http://localhost:8000/calculate/batch",
                    json={"expressions": batch}
                )
                yield response.json()
                batch = []

        # Process remaining
        if batch:
            response = requests.post(
                "http://localhost:8000/calculate/batch",
                json={"expressions": batch}
            )
            yield response.json()

# Use it
for batch_result in process_large_file('huge_file.txt'):
    print(f"Batch: {batch_result['success']} success, {batch_result['errors']} errors")
```

---

## ⚙️ Configuration

### Limits

| Setting | Value | Reason |
|---------|-------|--------|
| **Batch JSON limit** | 1,000 expressions | Prevent memory issues, reasonable batch size |
| **File upload limit** | 10,000 expressions | Larger batches via file (more efficient) |
| **Request timeout** | 30s per expression | Prevent hanging |

### Modify Limits

Edit `service/main.py`:
```python
# Line ~229
if len(request.expressions) > 1000:  # Change this
    raise HTTPException(status_code=400, detail="Maximum 1000 expressions per batch")

# Line ~290
if len(expressions) > 10000:  # Change this
    raise HTTPException(status_code=400, detail="Maximum 10000 expressions per file")
```

---

## 🧪 Testing Batch Endpoints

```bash
# Start the service
cd /Users/I566972/p_workspace/claude_test/distributed-calc
make up

# Wait for service to be ready
curl http://localhost:8000/health

# Test batch array
curl -X POST http://localhost:8000/calculate/batch \
  -H "Content-Type: application/json" \
  -d '{"expressions": ["10+20", "30*40", "50/2"]}'

# Test file upload
curl -X POST http://localhost:8000/calculate/file \
  -F "file=@operations.txt"

# View API docs (interactive testing)
open http://localhost:8000/docs
```

---

## 📊 Performance

### Batch Array (1000 expressions)
- **Processing time**: ~5-10 seconds
- **Throughput**: ~100-200 ops/sec
- **Parallel execution**: Thread pool (10 workers)

### File Upload (10,000 expressions)
- **Processing time**: ~50-100 seconds
- **Memory efficient**: Streams file content
- **All results in one response**

### Optimization Tips

1. **Increase worker threads**:
   ```yaml
   # docker-compose.yml
   service:
     environment:
       - MAX_WORKERS=50  # Increase from 10
   ```

2. **Process in chunks** (for >10k):
   ```python
   # Split into 1000-expression batches
   for chunk in chunks(expressions, 1000):
       process_batch(chunk)
   ```

3. **Use async client**:
   ```python
   import asyncio
   import aiohttp

   async def process_batches(batches):
       async with aiohttp.ClientSession() as session:
           tasks = [post_batch(session, batch) for batch in batches]
           results = await asyncio.gather(*tasks)
       return results
   ```

---

## 🔍 API Documentation

**Interactive docs**: http://localhost:8000/docs

Features:
- Try endpoints directly in browser
- See request/response schemas
- View all available endpoints
- Copy curl commands

---

## ✅ Summary

**Three ways to process expressions via API:**

1. **Single** (`/calculate`): One expression at a time
2. **Batch** (`/calculate/batch`): Up to 1,000 expressions as JSON array
3. **File** (`/calculate/file`): Up to 10,000 expressions from uploaded file

All endpoints:
- ✅ Process in parallel (thread pool)
- ✅ Return individual results
- ✅ Handle errors gracefully
- ✅ Log to Elasticsearch
- ✅ Return summary statistics

**Ready to use!** Start the service and access http://localhost:8000/docs for interactive testing.
