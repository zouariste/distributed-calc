# Kibana Dashboard Guide

Access Kibana at: `http://localhost:5601`

## Initial Setup

1. **Create Data View (Index Pattern)**
   - Navigate to: Stack Management → Data Views → Create data view
   - Name: `calc-logs`
   - Index pattern: `calc-logs*`
   - Timestamp field: `timestamp`
   - Click "Save data view to Kibana"

2. **Discover Logs**
   - Navigate to: Analytics → Discover
   - Select `calc-logs` data view

## Example Queries (KQL)

### View All Calculation Events
```
event_type: "calculation"
```

### Failed Operations (Errors)
```
status: "error"
```

### Division by Zero Errors
```
error_type: "division_by_zero"
```

### Malformed Expressions
```
error_type: "malformed_expression"
```

### Successful Operations
```
status: "success"
```

### Slow Operations (>100ms)
```
processing_time_ms > 100
```

### Recent Errors (Last 15 minutes)
```
status: "error" AND @timestamp >= now-15m
```

### Operations with Specific Expression Pattern
```
expression: "*/ 0*"
```

## Example Dashboard Visualizations

### 1. Success/Error Rate (Pie Chart)

**Visualization Type**: Pie Chart

**Configuration**:
- Slice by: `status.keyword`
- Metrics: Count
- Time range: Last 24 hours

**Query**: `event_type: "calculation"`

---

### 2. Processing Time Over Time (Line Chart)

**Visualization Type**: Line Chart

**Configuration**:
- X-axis: `@timestamp` (Date histogram, 1 minute interval)
- Y-axis: Average of `processing_time_ms`
- Split series by: `status.keyword`

**Query**: `event_type: "calculation"`

---

### 3. Error Types Breakdown (Bar Chart)

**Visualization Type**: Bar Chart (Horizontal)

**Configuration**:
- X-axis: Count
- Y-axis: `error_type.keyword` (Top 10)

**Query**: `status: "error"`

---

### 4. Operations per Second (Metric)

**Visualization Type**: Metric

**Configuration**:
- Metric: Count per second
- Custom label: "Operations/sec"

**Query**: `event_type: "calculation"`

---

### 5. Performance Statistics (Data Table)

**Visualization Type**: Table

**Configuration**:
- Rows:
  - `status.keyword`
- Metrics:
  - Count
  - Average `processing_time_ms`
  - Max `processing_time_ms`
  - Min `processing_time_ms`

**Query**: `event_type: "calculation"`

---

### 6. Error Log Table

**Visualization Type**: Table

**Configuration**:
- Columns:
  - `@timestamp`
  - `expression`
  - `error_type`
  - `error_message`
  - `processing_time_ms`
- Sort by: `@timestamp` descending
- Rows per page: 20

**Query**: `status: "error"`

---

## Example Dashboard Layout

Create a dashboard with these panels:

```
┌─────────────────┬─────────────────┬─────────────────┐
│  Success/Error  │  Operations/sec │ Avg Process Time│
│   (Pie Chart)   │    (Metric)     │    (Metric)     │
├─────────────────┴─────────────────┴─────────────────┤
│          Processing Time Over Time                  │
│              (Line Chart)                           │
├─────────────────────────────────────────────────────┤
│  Error Types    │    Performance Statistics         │
│  (Bar Chart)    │       (Data Table)                │
├─────────────────┴─────────────────────────────────┬─┤
│            Recent Error Logs (Table)              │
└───────────────────────────────────────────────────┘
```

## Setting Up Alerts

### Alert for High Error Rate

1. Navigate to: Stack Management → Rules and Connectors → Create rule
2. Rule type: "Elasticsearch query"
3. Configuration:
   - Index: `calc-logs*`
   - Query: `status: "error" AND event_type: "calculation"`
   - Threshold: Count > 10 in last 5 minutes
4. Actions: Send notification (configure webhook/email)

### Alert for Slow Operations

1. Rule type: "Elasticsearch query"
2. Configuration:
   - Index: `calc-logs*`
   - Query: `processing_time_ms > 500`
   - Threshold: Count > 5 in last 10 minutes

## Useful Dev Console Queries

Access Dev Console: Management → Dev Tools

### Get All Logs
```json
GET /calc-logs/_search
{
  "query": {
    "match_all": {}
  },
  "sort": [
    { "@timestamp": "desc" }
  ],
  "size": 100
}
```

### Aggregate Error Types
```json
GET /calc-logs/_search
{
  "size": 0,
  "query": {
    "term": { "status": "error" }
  },
  "aggs": {
    "error_types": {
      "terms": {
        "field": "error_type.keyword",
        "size": 10
      }
    }
  }
}
```

### Calculate Average Processing Time
```json
GET /calc-logs/_search
{
  "size": 0,
  "query": {
    "term": { "event_type": "calculation" }
  },
  "aggs": {
    "avg_processing_time": {
      "avg": {
        "field": "processing_time_ms"
      }
    },
    "by_status": {
      "terms": {
        "field": "status.keyword"
      },
      "aggs": {
        "avg_time": {
          "avg": {
            "field": "processing_time_ms"
          }
        }
      }
    }
  }
}
```

### Get Slowest Operations
```json
GET /calc-logs/_search
{
  "query": {
    "term": { "status": "success" }
  },
  "sort": [
    { "processing_time_ms": "desc" }
  ],
  "size": 10
}
```

## Example Log Document Structure

```json
{
  "@timestamp": "2025-12-09T10:30:45.123Z",
  "level": "INFO",
  "logger": "calc-service",
  "message": "Calculation: 10 + 20 * 3 -> success",
  "module": "main",
  "event_type": "calculation",
  "expression": "10 + 20 * 3",
  "result": 70.0,
  "status": "success",
  "processing_time_ms": 1.23
}
```

## Tips

1. **Refresh Data**: Set auto-refresh to 10s for live monitoring
2. **Time Range**: Adjust time picker (top-right) for historical analysis
3. **Save Searches**: Save commonly used queries for quick access
4. **Export Data**: Use "Download CSV" in Discover for reports
5. **Index Management**: Monitor index size in Stack Management → Index Management
