#!/bin/bash
# Test the fraud detection API with sample transactions

BASE_URL="http://localhost:8080"

echo "=========================================="
echo "Fraud Detection API - Test Suite"
echo "=========================================="
echo ""

# Health check
echo "1. Health Check"
echo "-------------------"
curl -s "$BASE_URL/health" | python3 -m json.tool
echo -e "\n"

# Test transaction 1: Low amount, known merchant
echo "2. Test Transaction - Low Risk"
echo "-------------------"
curl -s -X POST "$BASE_URL/detect" \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "TXN001",
    "amount": 49.99,
    "merchant": "Amazon",
    "customer_id": "CUST123"
  }' | python3 -m json.tool
echo -e "\n"

# Test transaction 2: High amount, unknown merchant
echo "3. Test Transaction - High Risk"
echo "-------------------"
curl -s -X POST "$BASE_URL/detect" \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "TXN002",
    "amount": 9999.00,
    "merchant": "Unknown Vendor",
    "customer_id": "CUST456"
  }' | python3 -m json.tool
echo -e "\n"

# Test transaction 3: Medium amount
echo "4. Test Transaction - Medium Risk"
echo "-------------------"
curl -s -X POST "$BASE_URL/detect" \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "TXN003",
    "amount": 250.00,
    "merchant": "Best Buy",
    "customer_id": "CUST789"
  }' | python3 -m json.tool
echo -e "\n"

# Get metrics
echo "5. System Metrics"
echo "-------------------"
curl -s -X POST "$BASE_URL/metrics" | python3 -m json.tool
echo -e "\n"

echo "=========================================="
echo "Test Complete!"
echo "=========================================="

