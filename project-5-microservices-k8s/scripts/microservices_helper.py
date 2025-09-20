#!/usr/bin/env python3
"""
Microservices helper utility for CI/CD pipelines.
Manages microservices deployment and validation.
"""

import argparse
import subprocess
import sys
import os
import json
from pathlib import Path
from typing import Dict, Any, List


def run_command(cmd: list, cwd: str = None, capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run a command and return the result."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=capture_output,
            text=True,
            check=True
        )
        return result
    except subprocess.CalledProcessError as e:
        print(f"Command failed: {' '.join(cmd)}", file=sys.stderr)
        print(f"Error: {e.stderr}", file=sys.stderr)
        raise


def helm_install(release_name: str, chart_path: str, namespace: str, values_file: str = None,
                 set_values: Dict[str, str] = None) -> bool:
    """Install or upgrade Helm chart."""
    try:
        print(f"Installing/upgrading Helm chart: {release_name}")

        cmd = [
            'helm', 'upgrade', '--install', release_name, chart_path,
            '--namespace', namespace,
            '--create-namespace'
        ]

        if values_file and os.path.exists(values_file):
            cmd.extend(['--values', values_file])

        if set_values:
            for key, value in set_values.items():
                cmd.extend(['--set', f"{key}={value}"])

        run_command(cmd)
        print(f"Helm chart {release_name} installed/upgraded successfully")
        return True

    except Exception as e:
        print(f"Helm install failed: {e}", file=sys.stderr)
        return False


def helm_uninstall(release_name: str, namespace: str) -> bool:
    """Uninstall Helm chart."""
    try:
        print(f"Uninstalling Helm chart: {release_name}")

        cmd = ['helm', 'uninstall', release_name, '--namespace', namespace]
        run_command(cmd)
        print(f"Helm chart {release_name} uninstalled successfully")
        return True

    except Exception as e:
        print(f"Helm uninstall failed: {e}", file=sys.stderr)
        return False


def validate_helm_chart(chart_path: str) -> bool:
    """Validate Helm chart."""
    try:
        print(f"Validating Helm chart: {chart_path}")

        cmd = ['helm', 'lint', chart_path]
        run_command(cmd)
        print("Helm chart validation passed")
        return True

    except Exception as e:
        print(f"Helm chart validation failed: {e}", file=sys.stderr)
        return False


def get_helm_status(release_name: str, namespace: str) -> Dict[str, Any]:
    """Get Helm release status."""
    try:
        cmd = ['helm', 'status', release_name,
               '--namespace', namespace, '--output', 'json']
        result = run_command(cmd)

        return json.loads(result.stdout)

    except Exception as e:
        print(f"Failed to get Helm status: {e}", file=sys.stderr)
        return {}


def check_microservices_health(namespace: str, services: List[str]) -> bool:
    """Check health of microservices."""
    try:
        print(f"Checking health of microservices: {services}")

        for service in services:
            # Check if deployment exists and is ready
            cmd = [
                'kubectl', 'get', 'deployment', f"microservices-{service}",
                '-n', namespace,
                '-o', 'jsonpath={.status.readyReplicas}'
            ]
            result = run_command(cmd)
            ready_replicas = int(result.stdout.strip() or 0)

            if ready_replicas == 0:
                print(f"Service {service} is not ready")
                return False

            print(f"Service {service} is ready ({ready_replicas} replicas)")

        print("All microservices are healthy")
        return True

    except Exception as e:
        print(f"Health check failed: {e}", file=sys.stderr)
        return False


def create_secrets(namespace: str, secrets: Dict[str, str]) -> bool:
    """Create Kubernetes secrets."""
    try:
        print(f"Creating secrets in namespace: {namespace}")

        # Create namespace if it doesn't exist
        cmd = ['kubectl', 'create', 'namespace',
               namespace, '--dry-run=client', '-o', 'yaml']
        result = run_command(cmd)

        cmd = ['kubectl', 'apply', '-f', '-']
        run_command(cmd, capture_output=False)

        # Create secrets
        for secret_name, secret_data in secrets.items():
            cmd = [
                'kubectl', 'create', 'secret', 'generic', secret_name,
                '-n', namespace,
                '--from-literal', secret_data
            ]
            try:
                run_command(cmd)
                print(f"Secret {secret_name} created successfully")
            except subprocess.CalledProcessError:
                # Secret might already exist, try to update it
                cmd = [
                    'kubectl', 'patch', 'secret', secret_name,
                    '-n', namespace,
                    '--type', 'merge',
                    '-p', f'{{"data":{{"{secret_data.split("=")[0]}":"{secret_data.split("=")[1]}"}}}}'
                ]
                run_command(cmd)
                print(f"Secret {secret_name} updated successfully")

        return True

    except Exception as e:
        print(f"Failed to create secrets: {e}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Microservices helper for CI/CD pipelines')
    parser.add_argument('--action', required=True,
                        choices=['deploy', 'validate', 'status',
                                 'health', 'uninstall', 'create-secrets'],
                        help='Action to perform')
    parser.add_argument('--release', help='Helm release name')
    parser.add_argument('--chart', help='Helm chart path')
    parser.add_argument('--namespace', help='Kubernetes namespace')
    parser.add_argument('--values', help='Helm values file')
    parser.add_argument('--set', nargs='+', help='Set values for Helm chart')
    parser.add_argument('--services', nargs='+', help='Microservices to check')
    parser.add_argument('--secrets', help='Secrets to create (JSON string)')

    args = parser.parse_args()

    success = False

    if args.action == 'deploy':
        if not all([args.release, args.chart, args.namespace]):
            print("Release, chart, and namespace are required for deploy",
                  file=sys.stderr)
            sys.exit(1)

        set_values = {}
        if args.set:
            for item in args.set:
                key, value = item.split('=', 1)
                set_values[key] = value

        success = helm_install(args.release, args.chart,
                               args.namespace, args.values, set_values)

    elif args.action == 'validate':
        if not args.chart:
            print("Chart path is required for validate", file=sys.stderr)
            sys.exit(1)

        success = validate_helm_chart(args.chart)

    elif args.action == 'status':
        if not all([args.release, args.namespace]):
            print("Release and namespace are required for status", file=sys.stderr)
            sys.exit(1)

        status = get_helm_status(args.release, args.namespace)
        if status:
            print(json.dumps(status, indent=2))
            success = True
        else:
            success = False

    elif args.action == 'health':
        if not all([args.namespace, args.services]):
            print("Namespace and services are required for health check",
                  file=sys.stderr)
            sys.exit(1)

        success = check_microservices_health(args.namespace, args.services)

    elif args.action == 'uninstall':
        if not all([args.release, args.namespace]):
            print("Release and namespace are required for uninstall", file=sys.stderr)
            sys.exit(1)

        success = helm_uninstall(args.release, args.namespace)

    elif args.action == 'create-secrets':
        if not all([args.namespace, args.secrets]):
            print("Namespace and secrets are required for create-secrets",
                  file=sys.stderr)
            sys.exit(1)

        try:
            secrets = json.loads(args.secrets)
            success = create_secrets(args.namespace, secrets)
        except json.JSONDecodeError as e:
            print(f"Invalid JSON in secrets: {e}", file=sys.stderr)
            sys.exit(1)

    if not success:
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
