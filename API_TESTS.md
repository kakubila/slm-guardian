# Fraud Detection API - Test Scripts

## Overview
Simple HTTP API server for testing the SLM Guardian fraud detection system.

## Server is Running!

The fraud detection API is currently running on **http://localhost:8080**

## Available Scripts

### 1. Start Server
```bash
./start-server.sh [port]
```
Starts the API server (default port: 8080)

### 2. Run Full Test Suite
```bash
./test-api.sh
```
Runs comprehensive tests including:
- Health check
- Low-risk transaction
- High-risk transaction
- Medium-risk transaction
- System metrics

### 3. Test Single Transaction
```bash
./test-single.sh [transaction_id] [amount] [merchant]
```
Example:
```bash
./test-single.sh TXN123 500.00 "Amazon"
```

## API Endpoints

### Health Check
```bash
curl http://localhost:8080/health
```

### Fraud Detection
```bash
curl -X POST http://localhost:8080/detect \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "TXN001",
    "amount": 99.99,
    "merchant": "Amazon",
    "customer_id": "CUST123"
  }'
```

### Get Metrics
```bash
curl -X POST http://localhost:8080/metrics
```

### Get Audit Log
```bash
curl -X POST http://localhost:8080/audit-log
```

## Response Format

Successful fraud detection response:
```json
{
  "fraud_score": 0.62,
  "action": "REVIEW",
  "reasoning": "Transaction for $1500.0 at Suspicious Store analyzed",
  "confidence": 0.75,
  "transaction_id": "TXN999"
}
```

### Action Types
- **APPROVE**: Transaction appears safe
- **REVIEW**: Manual review recommended
- **BLOCK**: High fraud risk, block transaction

### Score Ranges
- `fraud_score`: 0.0 to 1.0 (higher = more suspicious)
- `confidence`: 0.0 to 1.0 (higher = more confident)

## Features

✅ **Input Validation** - Prevents malicious inputs
✅ **Output Validation** - Ensures response integrity  
✅ **Audit Logging** - Tracks all requests
✅ **Performance Metrics** - Monitors latency
✅ **Caching** - Improves performance
✅ **Security Filters** - PII redaction, consistency checks

## Test Results

Recent test run:
- ✅ Health check passed
- ✅ 3 transactions analyzed
- ✅ 0 input rejections
- ✅ 0 output rejections
- ✅ Average latency: <4ms

## Stop Server

Press `Ctrl+C` in the terminal where the server is running, or:
```bash
pkill -f fraud_api_server.py
```

