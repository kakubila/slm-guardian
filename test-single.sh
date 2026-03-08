#!/bin/bash
# Single transaction test - quick test script

BASE_URL="http://localhost:8080"

TRANSACTION_ID="${1:-TXN$(date +%s)}"
AMOUNT="${2:-99.99}"
MERCHANT="${3:-Test Merchant}"

echo "Testing fraud detection..."
echo "Transaction ID: $TRANSACTION_ID"
echo "Amount: \$$AMOUNT"
echo "Merchant: $MERCHANT"
echo ""

curl -X POST "$BASE_URL/detect" \
  -H "Content-Type: application/json" \
  -d "{
    \"transaction_id\": \"$TRANSACTION_ID\",
    \"amount\": $AMOUNT,
    \"merchant\": \"$MERCHANT\",
    \"customer_id\": \"CUST001\"
  }" | python3 -m json.tool

echo ""

