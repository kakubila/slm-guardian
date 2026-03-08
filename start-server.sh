#!/bin/bash
# Start the fraud detection API server

cd "$(dirname "$0")"
export PYTHONPATH="$(pwd)/src:$PYTHONPATH"

PORT=${1:-8080}

echo "Starting Fraud Detection API Server on port $PORT..."
python3 fraud_api_server.py $PORT

