#!/usr/bin/env python3
"""
Simple Flask application for CI/CD with Terraform + Ansible demonstration.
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
        'message': 'Hello from CI/CD with Terraform + Ansible Demo App',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'infrastructure': 'terraform-managed',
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
        'infrastructure': 'terraform-managed',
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
        'infrastructure': 'terraform-managed',
        'configuration': 'ansible-managed'
    })


@app.route('/api/info')
def api_info():
    """API information endpoint."""
    return jsonify({
        'service': 'cicd-terraform-ansible-demo-app',
        'version': VERSION,
        'environment': os.getenv('ENVIRONMENT', 'development'),
        'hostname': HOSTNAME,
        'infrastructure': 'terraform-managed',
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
        'infrastructure': 'terraform-managed',
        'configuration': 'ansible-managed'
    })


@app.route('/api/terraform')
def api_terraform():
    """Terraform-specific endpoint."""
    return jsonify({
        'message': 'This application is managed by Terraform',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'infrastructure': {
            'provider': 'terraform',
            'state_managed': True,
            'version_controlled': True
        }
    })


@app.route('/api/ansible')
def api_ansible():
    """Ansible-specific endpoint."""
    return jsonify({
        'message': 'This application is configured by Ansible',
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


@app.route('/api/infrastructure')
def api_infrastructure():
    """Infrastructure information endpoint."""
    return jsonify({
        'message': 'This application uses Terraform + Ansible',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'infrastructure': {
            'provider': 'terraform',
            'state_managed': True,
            'version_controlled': True
        },
        'configuration': {
            'manager': 'ansible',
            'playbooks': True,
            'roles': True,
            'templates': True
        },
        'deployment': {
            'orchestrator': 'jenkins',
            'container_registry': 'ecr',
            'kubernetes': 'eks'
        }
    })


if __name__ == '__main__':
    port = int(os.getenv('PORT', 8080))
    debug = os.getenv('DEBUG', 'false').lower() == 'true'

    print(
        f"Starting Terraform + Ansible managed app version {VERSION} on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)


