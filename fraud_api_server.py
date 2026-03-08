#!/usr/bin/env python3
"""
Simple HTTP server for fraud detection API testing.
No external dependencies - uses Python's built-in http.server.
"""

import json
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Add src to path for imports
sys.path.insert(0, 'src')

from fraud_detection import create_secure_fraud_detector

# Initialize the fraud detector
print("Initializing fraud detector...")
fraud_detector = create_secure_fraud_detector()
print("Fraud detector ready!")


class FraudDetectionHandler(BaseHTTPRequestHandler):
    """HTTP handler for fraud detection requests."""
    
    def do_GET(self):
        """Handle GET requests - health check."""
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            response = {
                'status': 'healthy',
                'service': 'fraud-detection-api',
                'version': '1.0.0'
            }
            self.wfile.write(json.dumps(response, indent=2).encode())
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            error = {'error': 'Not found', 'message': 'Use POST /detect for fraud detection'}
            self.wfile.write(json.dumps(error).encode())
    
    def do_POST(self):
        """Handle POST requests - fraud detection."""
        if self.path == '/detect':
            try:
                # Read request body
                content_length = int(self.headers['Content-Length'])
                body = self.rfile.read(content_length)
                transaction_data = json.loads(body.decode('utf-8'))
                
                print(f"\n[REQUEST] Analyzing transaction: {transaction_data.get('transaction_id', 'N/A')}")
                
                # Process with fraud detector
                result = fraud_detector.query(transaction_data)
                
                print(f"[RESPONSE] Action: {result['action']}, Score: {result.get('fraud_score', 'N/A'):.2f}")
                
                # Send response
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(result, indent=2).encode())
                
            except json.JSONDecodeError as e:
                self.send_error_response(400, 'Invalid JSON', str(e))
            except Exception as e:
                self.send_error_response(500, 'Internal server error', str(e))
        
        elif self.path == '/metrics':
            try:
                metrics = fraud_detector.get_metrics()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(metrics, indent=2).encode())
            except Exception as e:
                self.send_error_response(500, 'Error getting metrics', str(e))
        
        elif self.path == '/audit-log':
            try:
                audit_entries = fraud_detector.get_audit_log()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(audit_entries, indent=2).encode())
            except Exception as e:
                self.send_error_response(500, 'Error getting audit log', str(e))
        
        else:
            self.send_error_response(404, 'Not found', 'Unknown endpoint')
    
    def send_error_response(self, code, error, message):
        """Send error response."""
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        error_response = {
            'error': error,
            'message': message
        }
        self.wfile.write(json.dumps(error_response).encode())
    
    def log_message(self, format, *args):
        """Suppress default logging."""
        pass  # We do our own logging


def run_server(port=8080):
    """Run the HTTP server."""
    server_address = ('', port)
    httpd = HTTPServer(server_address, FraudDetectionHandler)
    
    print(f"\n{'='*60}")
    print(f"🚀 Fraud Detection API Server")
    print(f"{'='*60}")
    print(f"Server running on http://localhost:{port}")
    print(f"\nAvailable endpoints:")
    print(f"  GET  /health       - Health check")
    print(f"  POST /detect       - Fraud detection")
    print(f"  POST /metrics      - Get metrics")
    print(f"  POST /audit-log    - Get audit log")
    print(f"\nExample cURL command:")
    print(f'''  curl -X POST http://localhost:{port}/detect \\
    -H "Content-Type: application/json" \\
    -d '{{"transaction_id": "TXN001", "amount": 99.99, "merchant": "Amazon"}}'
''')
    print(f"{'='*60}\n")
    print("Press Ctrl+C to stop the server\n")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nShutting down server...")
        httpd.shutdown()
        print("Server stopped.")


if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    run_server(port)

