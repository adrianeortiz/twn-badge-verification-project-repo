#!/usr/bin/env python3
"""
Sample web application for monitoring demonstration.
Provides health check and basic API endpoints.
"""

from flask import Flask, jsonify, request
import os
import time
import socket

app = Flask(__name__)

# Get version from environment or default
VERSION = os.getenv('APP_VERSION', '1.0.0')
HOSTNAME = socket.gethostname()


@app.route('/')
def root():
    """Root endpoint with basic information."""
    return jsonify({
        'message': 'Hello from Website Monitoring Demo App',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'monitoring': 'enabled'
    })


@app.route('/health')
def health():
    """Health check endpoint for Kubernetes probes."""
    return jsonify({
        'status': 'healthy',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'monitoring': 'enabled'
    })


@app.route('/metrics')
def metrics():
    """Basic metrics endpoint for monitoring."""
    return jsonify({
        'requests_total': 1,  # In real app, this would be a counter
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'monitoring': 'enabled'
    })


@app.route('/api/info')
def api_info():
    """API information endpoint."""
    return jsonify({
        'service': 'website-monitoring-demo-app',
        'version': VERSION,
        'environment': os.getenv('ENVIRONMENT', 'production'),
        'hostname': HOSTNAME,
        'monitoring': 'enabled',
        'uptime': time.time()
    })


@app.route('/api/echo', methods=['POST'])
def api_echo():
    """Echo endpoint for testing."""
    data = request.get_json() or {}
    return jsonify({
        'echo': data,
        'version': VERSION,
        'timestamp': time.time(),
        'monitoring': 'enabled'
    })


@app.route('/api/simulate-failure')
def simulate_failure():
    """Simulate a failure for testing recovery."""
    return jsonify({
        'message': 'Simulating failure...',
        'status': 'error',
        'timestamp': time.time()
    }), 500


if __name__ == '__main__':
    port = int(os.getenv('PORT', 8080))
    debug = os.getenv('DEBUG', 'false').lower() == 'true'

    print(f"Starting monitoring demo app version {VERSION} on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
