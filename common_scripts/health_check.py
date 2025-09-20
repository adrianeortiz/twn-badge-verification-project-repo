#!/usr/bin/env python3
"""
Health check utility for Kubernetes deployments.
Waits for deployment to be ready and optionally checks service endpoints.
"""

import argparse
import subprocess
import sys
import time
import requests
from typing import Optional


def run_command(cmd: list, capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run a command and return the result."""
    try:
        result = subprocess.run(
            cmd, capture_output=capture_output, text=True, check=True)
        return result
    except subprocess.CalledProcessError as e:
        print(f"Command failed: {' '.join(cmd)}", file=sys.stderr)
        print(f"Error: {e.stderr}", file=sys.stderr)
        raise


def check_deployment_ready(namespace: str, deployment_name: str) -> bool:
    """Check if deployment is ready."""
    try:
        cmd = [
            'kubectl', 'get', 'deployment', deployment_name,
            '-n', namespace,
            '-o', 'jsonpath={.status.readyReplicas}'
        ]
        result = run_command(cmd)
        ready_replicas = int(result.stdout.strip() or 0)

        cmd = [
            'kubectl', 'get', 'deployment', deployment_name,
            '-n', namespace,
            '-o', 'jsonpath={.spec.replicas}'
        ]
        result = run_command(cmd)
        desired_replicas = int(result.stdout.strip() or 0)

        return ready_replicas == desired_replicas and ready_replicas > 0

    except Exception as e:
        print(f"Error checking deployment status: {e}", file=sys.stderr)
        return False


def check_service_endpoint(service_url: str, timeout: int = 30) -> bool:
    """Check if service endpoint is responding."""
    try:
        response = requests.get(service_url, timeout=timeout)
        return response.status_code == 200
    except Exception as e:
        print(f"Service endpoint check failed: {e}", file=sys.stderr)
        return False


def wait_for_deployment(namespace: str, deployment_name: str, timeout: int = 120) -> bool:
    """Wait for deployment to be ready with timeout."""
    print(
        f"Waiting for deployment {deployment_name} in namespace {namespace}...")

    start_time = time.time()
    while time.time() - start_time < timeout:
        if check_deployment_ready(namespace, deployment_name):
            print(f"Deployment {deployment_name} is ready!")
            return True

        print(".", end="", flush=True)
        time.sleep(5)

    print(f"\nTimeout waiting for deployment {deployment_name}")
    return False


def main():
    parser = argparse.ArgumentParser(
        description='Health check for Kubernetes deployments')
    parser.add_argument('--namespace', required=True,
                        help='Kubernetes namespace')
    parser.add_argument('--deployment', default='app',
                        help='Deployment name (default: app)')
    parser.add_argument(
        '--service-url', help='Service URL to check (optional)')
    parser.add_argument('--timeout', type=int, default=120,
                        help='Timeout in seconds (default: 120)')

    args = parser.parse_args()

    # Wait for deployment to be ready
    if not wait_for_deployment(args.namespace, args.deployment, args.timeout):
        print(f"Health check failed: deployment not ready", file=sys.stderr)
        sys.exit(1)

    # Check service endpoint if provided
    if args.service_url:
        print(f"Checking service endpoint: {args.service_url}")
        if not check_service_endpoint(args.service_url):
            print(f"Health check failed: service endpoint not responding",
                  file=sys.stderr)
            sys.exit(1)
        print("Service endpoint is healthy!")

    print("Health check passed!")
    sys.exit(0)


if __name__ == "__main__":
    main()


