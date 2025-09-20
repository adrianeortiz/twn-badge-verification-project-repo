#!/usr/bin/env python3
"""
Worker microservice for microservices demonstration.
Processes background tasks and jobs.
"""

import os
import time
import socket
import json
import threading
from queue import Queue
import requests

# Configuration
VERSION = os.getenv('APP_VERSION', '1.0.0')
HOSTNAME = socket.gethostname()
API_SERVICE_URL = os.getenv('API_SERVICE_URL', 'http://api-service:8080')
WORKER_ID = os.getenv('WORKER_ID', f'worker-{int(time.time())}')

# Task queue
task_queue = Queue()
processed_tasks = []
worker_stats = {
    'tasks_processed': 0,
    'tasks_failed': 0,
    'start_time': time.time()
}


def process_task(task):
    """Process a single task."""
    try:
        print(f"Processing task: {task}")

        # Simulate task processing
        time.sleep(2)

        # Update task status
        task['status'] = 'completed'
        task['completed_at'] = time.time()
        task['worker_id'] = WORKER_ID

        processed_tasks.append(task)
        worker_stats['tasks_processed'] += 1

        print(f"Task completed: {task['id']}")

    except Exception as e:
        print(f"Task failed: {e}")
        task['status'] = 'failed'
        task['error'] = str(e)
        task['failed_at'] = time.time()
        task['worker_id'] = WORKER_ID

        processed_tasks.append(task)
        worker_stats['tasks_failed'] += 1


def worker_loop():
    """Main worker loop."""
    print(f"Worker {WORKER_ID} started")

    while True:
        try:
            # Get task from queue (with timeout)
            task = task_queue.get(timeout=10)
            process_task(task)
            task_queue.task_done()
        except:
            # Timeout or other error, continue
            pass


def add_task(task):
    """Add a task to the queue."""
    task['id'] = int(time.time() * 1000)  # Generate unique ID
    task['status'] = 'queued'
    task['queued_at'] = time.time()
    task_queue.put(task)
    print(f"Task queued: {task['id']}")


def get_health_status():
    """Get worker health status."""
    return {
        'status': 'healthy',
        'version': VERSION,
        'hostname': HOSTNAME,
        'worker_id': WORKER_ID,
        'timestamp': time.time(),
        'service': 'worker',
        'queue_size': task_queue.qsize(),
        'stats': worker_stats
    }


def get_metrics():
    """Get worker metrics."""
    uptime = time.time() - worker_stats['start_time']

    return {
        'tasks_processed_total': worker_stats['tasks_processed'],
        'tasks_failed_total': worker_stats['tasks_failed'],
        'queue_size': task_queue.qsize(),
        'uptime_seconds': uptime,
        'version': VERSION,
        'hostname': HOSTNAME,
        'worker_id': WORKER_ID,
        'timestamp': time.time(),
        'service': 'worker'
    }


def get_status():
    """Get worker status."""
    return {
        'service': 'worker',
        'version': VERSION,
        'status': 'running',
        'hostname': HOSTNAME,
        'worker_id': WORKER_ID,
        'timestamp': time.time(),
        'queue_size': task_queue.qsize(),
        'processed_tasks': len(processed_tasks),
        'stats': worker_stats
    }


def get_processed_tasks():
    """Get list of processed tasks."""
    return {
        'tasks': processed_tasks[-10:],  # Last 10 tasks
        'total': len(processed_tasks),
        'service': 'worker',
        'version': VERSION
    }


# Start worker thread
worker_thread = threading.Thread(target=worker_loop, daemon=True)
worker_thread.start()

# Add some sample tasks
sample_tasks = [
    {'name': 'Process user data', 'type': 'data_processing'},
    {'name': 'Send email notification', 'type': 'notification'},
    {'name': 'Generate report', 'type': 'reporting'},
    {'name': 'Clean up old files', 'type': 'maintenance'},
    {'name': 'Backup database', 'type': 'backup'}
]

for task in sample_tasks:
    add_task(task)

if __name__ == '__main__':
    print(f"Starting Worker microservice version {VERSION}")
    print(f"Worker ID: {WORKER_ID}")
    print(f"API Service URL: {API_SERVICE_URL}")

    # Keep the main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Worker shutting down...")
