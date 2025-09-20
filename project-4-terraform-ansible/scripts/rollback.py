#!/usr/bin/env python3
"""
Rollback utility for Kubernetes deployments.
Supports both Helm and kubectl rollback strategies.
"""

import argparse
import subprocess
import sys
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


def helm_rollback(release_name: str, namespace: str) -> bool:
    """Perform Helm rollback."""
    try:
        print(
            f"Performing Helm rollback for release {release_name} in namespace {namespace}")

        # Get current revision
        cmd = ['helm', 'history', release_name, '-n', namespace, '--max', '1']
        result = run_command(cmd)
        current_revision = result.stdout.strip().split('\n')[-1].split('\t')[0]

        if current_revision == '1':
            print("No previous revision to rollback to")
            return False

        # Rollback to previous revision
        cmd = ['helm', 'rollback', release_name, str(
            int(current_revision) - 1), '-n', namespace]
        run_command(cmd)

        print(
            f"Successfully rolled back to revision {int(current_revision) - 1}")
        return True

    except Exception as e:
        print(f"Helm rollback failed: {e}", file=sys.stderr)
        return False


def kubectl_rollback(namespace: str, deployment_name: str) -> bool:
    """Perform kubectl rollback."""
    try:
        print(
            f"Performing kubectl rollback for deployment {deployment_name} in namespace {namespace}")

        # Rollback deployment
        cmd = ['kubectl', 'rollout', 'undo', 'deployment',
               deployment_name, '-n', namespace]
        run_command(cmd)

        # Wait for rollback to complete
        cmd = ['kubectl', 'rollout', 'status',
               'deployment', deployment_name, '-n', namespace]
        run_command(cmd)

        print("Successfully rolled back deployment")
        return True

    except Exception as e:
        print(f"Kubectl rollback failed: {e}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Rollback Kubernetes deployments')
    parser.add_argument('--namespace', required=True,
                        help='Kubernetes namespace')
    parser.add_argument('--deployment', default='app',
                        help='Deployment name (default: app)')
    parser.add_argument(
        '--release', help='Helm release name (for Helm rollback)')
    parser.add_argument('--strategy', choices=['helm', 'kubectl'], default='kubectl',
                        help='Rollback strategy (default: kubectl)')

    args = parser.parse_args()

    success = False

    if args.strategy == 'helm' and args.release:
        success = helm_rollback(args.release, args.namespace)
    else:
        success = kubectl_rollback(args.namespace, args.deployment)

    if not success:
        print("Rollback failed", file=sys.stderr)
        sys.exit(1)

    print("Rollback completed successfully")
    sys.exit(0)


if __name__ == "__main__":
    main()


