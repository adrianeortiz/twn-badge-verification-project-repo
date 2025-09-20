#!/usr/bin/env python3
"""
API microservice for microservices demonstration.
Provides REST API endpoints with authentication and rate limiting.
"""

from flask import Flask, jsonify, request, g
import os
import time
import socket
import jwt
from functools import wraps
from collections import defaultdict
import threading

app = Flask(__name__)

# Configuration
VERSION = os.getenv('APP_VERSION', '1.0.0')
HOSTNAME = socket.gethostname()
JWT_SECRET = os.getenv('JWT_SECRET', 'your-secret-key')
RATE_LIMIT_REQUESTS = int(os.getenv('RATE_LIMIT_REQUESTS', '100'))
RATE_LIMIT_WINDOW = int(os.getenv('RATE_LIMIT_WINDOW', '3600'))  # 1 hour

# Rate limiting storage
rate_limit_storage = defaultdict(list)
rate_limit_lock = threading.Lock()


def rate_limit(max_requests, window_seconds):
    """Rate limiting decorator."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = request.remote_addr
            current_time = time.time()

            with rate_limit_lock:
                # Clean old requests
                rate_limit_storage[client_ip] = [
                    req_time for req_time in rate_limit_storage[client_ip]
                    if current_time - req_time < window_seconds
                ]

                # Check if limit exceeded
                if len(rate_limit_storage[client_ip]) >= max_requests:
                    return jsonify({
                        'error': 'Rate limit exceeded',
                        'retry_after': window_seconds
                    }), 429

                # Add current request
                rate_limit_storage[client_ip].append(current_time)

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def require_auth(f):
    """JWT authentication decorator."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'error': 'No token provided'}), 401

        try:
            if token.startswith('Bearer '):
                token = token[7:]
            data = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
            g.user = data
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401

        return f(*args, **kwargs)
    return decorated_function


@app.route('/')
def root():
    """Root endpoint with basic information."""
    return jsonify({
        'message': 'Microservices API Service',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'service': 'api',
        'architecture': 'microservices'
    })


@app.route('/health')
def health():
    """Health check endpoint for Kubernetes probes."""
    return jsonify({
        'status': 'healthy',
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'service': 'api',
        'checks': {
            'database': 'ok',
            'cache': 'ok',
            'external_apis': 'ok'
        }
    })


@app.route('/metrics')
def metrics():
    """Metrics endpoint for monitoring."""
    total_requests = sum(len(requests)
                         for requests in rate_limit_storage.values())

    return jsonify({
        'requests_total': total_requests,
        'active_connections': len(rate_limit_storage),
        'version': VERSION,
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'service': 'api'
    })


@app.route('/api/info')
def api_info():
    """API information endpoint."""
    return jsonify({
        'service': 'microservices-api',
        'version': VERSION,
        'environment': os.getenv('ENVIRONMENT', 'production'),
        'hostname': HOSTNAME,
        'architecture': 'microservices',
        'features': {
            'authentication': True,
            'rate_limiting': True,
            'monitoring': True
        },
        'uptime': time.time()
    })


@app.route('/api/auth/login', methods=['POST'])
@rate_limit(10, 300)  # 10 requests per 5 minutes
def login():
    """Login endpoint to get JWT token."""
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')

    # Simple authentication (in production, use proper auth)
    if username == 'admin' and password == 'password':
        token = jwt.encode({
            'username': username,
            'exp': time.time() + 3600  # 1 hour
        }, JWT_SECRET, algorithm='HS256')

        return jsonify({
            'token': token,
            'expires_in': 3600,
            'token_type': 'Bearer'
        })

    return jsonify({'error': 'Invalid credentials'}), 401


@app.route('/api/users', methods=['GET'])
@require_auth
@rate_limit(50, 300)  # 50 requests per 5 minutes
def get_users():
    """Get users endpoint (requires authentication)."""
    return jsonify({
        'users': [
            {'id': 1, 'username': 'admin', 'email': 'admin@example.com'},
            {'id': 2, 'username': 'user1', 'email': 'user1@example.com'},
            {'id': 3, 'username': 'user2', 'email': 'user2@example.com'}
        ],
        'total': 3,
        'service': 'api',
        'version': VERSION
    })


@app.route('/api/tasks', methods=['POST'])
@require_auth
@rate_limit(20, 300)  # 20 requests per 5 minutes
def create_task():
    """Create task endpoint (requires authentication)."""
    data = request.get_json() or {}
    task_name = data.get('name')

    if not task_name:
        return jsonify({'error': 'Task name is required'}), 400

    # In a real application, this would create a task in the database
    # and send it to the worker service via a queue

    return jsonify({
        'id': int(time.time()),
        'name': task_name,
        'status': 'pending',
        'created_by': g.user.get('username'),
        'created_at': time.time(),
        'service': 'api'
    })


@app.route('/api/status')
def status():
    """Service status endpoint."""
    return jsonify({
        'service': 'api',
        'version': VERSION,
        'status': 'running',
        'hostname': HOSTNAME,
        'timestamp': time.time(),
        'rate_limits': {
            'max_requests': RATE_LIMIT_REQUESTS,
            'window_seconds': RATE_LIMIT_WINDOW
        }
    })


if __name__ == '__main__':
    port = int(os.getenv('PORT', 8080))
    debug = os.getenv('DEBUG', 'false').lower() == 'true'

    print(f"Starting API microservice version {VERSION} on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
