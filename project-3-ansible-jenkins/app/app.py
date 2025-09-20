#!/usr/bin/env python3
"""
Simple Flask application for CI/CD with Ansible demonstration.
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
        'message': 'Hello from CI/CD with Ansible Demo App',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'configuration': 'ansible-managed'
    })


@app.route('/health')
def health():
    """Health check endpoint for Kubernetes probes."""
    return jsonify({
        'status': 'healthy',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'configuration': 'ansible-managed'
    })


@app.route('/metrics')
def metrics():
    """Basic metrics endpoint for monitoring."""
    return jsonify({
        'requests_total': 1,  # In real app, this would be a counter
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'configuration': 'ansible-managed'
    })


@app.route('/api/info')
def api_info():
    """API information endpoint."""
    return jsonify({
        'service': 'cicd-ansible-demo-app',
        'version': VERSION,
        'environment': os.getenv('ENVIRONMENT', 'development'),
        'hostname': HOSTNAME,
        'configuration': 'ansible-managed',
        'uptime': time.time()  # Simplified uptime
    })


@app.route('/api/echo', methods=['POST'])
def api_echo():
    """Echo endpoint for testing."""
    data = request.get_json() or {}
    return jsonify({
        'echo': data,
        'version': VERSION,
        'timestamp': time.time(),
        'configuration': 'ansible-managed'
    })


@app.route('/api/ansible')
def api_ansible():
    """Ansible-specific endpoint."""
    return jsonify({
        'message': 'This application is managed by Ansible',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'configuration': {
            'manager': 'ansible',
            'playbooks': True,
            'roles': True,
            'templates': True
        }
    })


@app.route('/api/config')
def api_config():
    """Configuration endpoint showing Ansible-managed settings."""
    return jsonify({
        'app_version': VERSION,
        'environment': os.getenv('ENVIRONMENT', 'development'),
        'hostname': HOSTNAME,
        'configuration': {
            'manager': 'ansible',
            'secrets_managed': True,
            'templates_rendered': True,
            'nodes_prepared': True
        },
        'settings': {
            'debug': os.getenv('DEBUG', 'false'),
            'log_level': os.getenv('LOG_LEVEL', 'info'),
            'max_workers': os.getenv('MAX_WORKERS', '2')
        }
    })


if __name__ == '__main__':
    port = int(os.getenv('PORT', 8080))
    debug = os.getenv('DEBUG', 'false').lower() == 'true'

    print(f"Starting Ansible-managed app version {VERSION} on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)


