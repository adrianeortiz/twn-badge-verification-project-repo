#!/usr/bin/env python3
"""
Recovery automation script for website monitoring.
Handles automatic recovery actions when failures are detected.
"""

import subprocess
import sys
import os
import json
import time
from typing import Dict, Any


def run_command(cmd: list, capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run a command and return the result."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=capture_output,
            text=True,
            check=True
        )
        return result
    except subprocess.CalledProcessError as e:
        print(f"Command failed: {' '.join(cmd)}", file=sys.stderr)
        print(f"Error: {e.stderr}", file=sys.stderr)
        raise


def restart_deployment(namespace: str, deployment_name: str) -> bool:
    """Restart a Kubernetes deployment."""
    try:
        print(
            f"Restarting deployment {deployment_name} in namespace {namespace}")

        cmd = ['kubectl', 'rollout', 'restart',
               'deployment', deployment_name, '-n', namespace]
        run_command(cmd)

        # Wait for rollout to complete
        cmd = ['kubectl', 'rollout', 'status',
               'deployment', deployment_name, '-n', namespace]
        run_command(cmd)

        print(f"Deployment {deployment_name} restarted successfully")
        return True

    except Exception as e:
        print(
            f"Failed to restart deployment {deployment_name}: {e}", file=sys.stderr)
        return False


def scale_deployment(namespace: str, deployment_name: str, replicas: int) -> bool:
    """Scale a Kubernetes deployment."""
    try:
        print(f"Scaling deployment {deployment_name} to {replicas} replicas")

        cmd = ['kubectl', 'scale', 'deployment', deployment_name,
               f'--replicas={replicas}', '-n', namespace]
        run_command(cmd)

        print(f"Deployment {deployment_name} scaled to {replicas} replicas")
        return True

    except Exception as e:
        print(
            f"Failed to scale deployment {deployment_name}: {e}", file=sys.stderr)
        return False


def rollback_deployment(namespace: str, deployment_name: str) -> bool:
    """Rollback a Kubernetes deployment."""
    try:
        print(
            f"Rolling back deployment {deployment_name} in namespace {namespace}")

        cmd = ['kubectl', 'rollout', 'undo', 'deployment',
               deployment_name, '-n', namespace]
        run_command(cmd)

        # Wait for rollback to complete
        cmd = ['kubectl', 'rollout', 'status',
               'deployment', deployment_name, '-n', namespace]
        run_command(cmd)

        print(f"Deployment {deployment_name} rolled back successfully")
        return True

    except Exception as e:
        print(
            f"Failed to rollback deployment {deployment_name}: {e}", file=sys.stderr)
        return False


def check_deployment_health(namespace: str, deployment_name: str) -> bool:
    """Check if deployment is healthy."""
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
        print(f"Error checking deployment health: {e}", file=sys.stderr)
        return False


def send_alert(message: str, alert_type: str = "error") -> bool:
    """Send alert notification."""
    try:
        print(f"Sending {alert_type} alert: {message}")

        # In a real implementation, this would send to Slack, email, etc.
        # For now, just log to stdout
        alert_data = {
            'timestamp': time.time(),
            'type': alert_type,
            'message': message
        }

        print(json.dumps(alert_data))
        return True

    except Exception as e:
        print(f"Failed to send alert: {e}", file=sys.stderr)
        return False


def perform_recovery(namespace: str, deployment_name: str, recovery_action: str = "restart") -> bool:
    """Perform recovery action based on the specified strategy."""
    try:
        print(f"Performing recovery action: {recovery_action}")

        if recovery_action == "restart":
            success = restart_deployment(namespace, deployment_name)
        elif recovery_action == "rollback":
            success = rollback_deployment(namespace, deployment_name)
        elif recovery_action == "scale_up":
            success = scale_deployment(
                namespace, deployment_name, 3)  # Scale to 3 replicas
        else:
            print(
                f"Unknown recovery action: {recovery_action}", file=sys.stderr)
            return False

        if success:
            # Wait a bit and check if recovery was successful
            time.sleep(30)
            if check_deployment_health(namespace, deployment_name):
                send_alert(
                    f"Recovery successful for {deployment_name}", "success")
                return True
            else:
                send_alert(f"Recovery failed for {deployment_name}", "error")
                return False
        else:
            send_alert(
                f"Recovery action failed for {deployment_name}", "error")
            return False

    except Exception as e:
        print(f"Recovery failed: {e}", file=sys.stderr)
        send_alert(f"Recovery failed for {deployment_name}: {e}", "error")
        return False


def main():
    namespace = os.getenv('NAMESPACE', 'monitoring')
    deployment_name = os.getenv('DEPLOYMENT_NAME', 'web-app')
    recovery_action = os.getenv('RECOVERY_ACTION', 'restart')

    print(
        f"Starting recovery process for {deployment_name} in namespace {namespace}")
    print(f"Recovery action: {recovery_action}")

    # Check current health
    if check_deployment_health(namespace, deployment_name):
        print(f"Deployment {deployment_name} is already healthy")
        sys.exit(0)

    # Perform recovery
    success = perform_recovery(namespace, deployment_name, recovery_action)

    if success:
        print("Recovery completed successfully")
        sys.exit(0)
    else:
        print("Recovery failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
