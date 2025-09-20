#!/usr/bin/env python3
"""
Terraform helper utility for CI/CD pipelines.
Manages Terraform operations with proper state handling.
"""

import argparse
import subprocess
import sys
import os
import json
from pathlib import Path
from typing import Dict, Any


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


def terraform_init(terraform_dir: str, workspace: str = None) -> bool:
    """Initialize Terraform."""
    try:
        print(f"Initializing Terraform in {terraform_dir}")
        cmd = ['terraform', 'init']
        run_command(cmd, cwd=terraform_dir)

        if workspace and workspace != 'default':
            print(f"Creating/selecting workspace: {workspace}")
            cmd = ['terraform', 'workspace', 'select', workspace]
            try:
                run_command(cmd, cwd=terraform_dir)
            except subprocess.CalledProcessError:
                # Workspace doesn't exist, create it
                cmd = ['terraform', 'workspace', 'new', workspace]
                run_command(cmd, cwd=terraform_dir)

        return True
    except Exception as e:
        print(f"Terraform init failed: {e}", file=sys.stderr)
        return False


def terraform_validate(terraform_dir: str) -> bool:
    """Validate Terraform configuration."""
    try:
        print(f"Validating Terraform configuration in {terraform_dir}")
        cmd = ['terraform', 'validate']
        run_command(cmd, cwd=terraform_dir)
        print("Terraform validation passed")
        return True
    except Exception as e:
        print(f"Terraform validation failed: {e}", file=sys.stderr)
        return False


def terraform_plan(terraform_dir: str, var_file: str = None) -> bool:
    """Plan Terraform changes."""
    try:
        print(f"Planning Terraform changes in {terraform_dir}")
        cmd = ['terraform', 'plan', '-out=tfplan']

        if var_file and os.path.exists(var_file):
            cmd.extend(['-var-file', var_file])

        run_command(cmd, cwd=terraform_dir)
        print("Terraform plan completed")
        return True
    except Exception as e:
        print(f"Terraform plan failed: {e}", file=sys.stderr)
        return False


def terraform_apply(terraform_dir: str, auto_approve: bool = True) -> bool:
    """Apply Terraform changes."""
    try:
        print(f"Applying Terraform changes in {terraform_dir}")
        cmd = ['terraform', 'apply']

        if auto_approve:
            cmd.append('-auto-approve')
        else:
            cmd.append('tfplan')

        run_command(cmd, cwd=terraform_dir)
        print("Terraform apply completed")
        return True
    except Exception as e:
        print(f"Terraform apply failed: {e}", file=sys.stderr)
        return False


def terraform_destroy(terraform_dir: str, auto_approve: bool = True) -> bool:
    """Destroy Terraform resources."""
    try:
        print(f"Destroying Terraform resources in {terraform_dir}")
        cmd = ['terraform', 'destroy']

        if auto_approve:
            cmd.append('-auto-approve')

        run_command(cmd, cwd=terraform_dir)
        print("Terraform destroy completed")
        return True
    except Exception as e:
        print(f"Terraform destroy failed: {e}", file=sys.stderr)
        return False


def terraform_output(terraform_dir: str, output_name: str = None) -> Dict[str, Any]:
    """Get Terraform outputs."""
    try:
        cmd = ['terraform', 'output', '-json']
        result = run_command(cmd, cwd=terraform_dir)

        outputs = json.loads(result.stdout)

        if output_name:
            return {output_name: outputs.get(output_name)}

        return outputs
    except Exception as e:
        print(f"Failed to get Terraform outputs: {e}", file=sys.stderr)
        return {}


def main():
    parser = argparse.ArgumentParser(
        description='Terraform helper for CI/CD pipelines')
    parser.add_argument('--action', required=True,
                        choices=['init', 'validate', 'plan',
                                 'apply', 'destroy', 'output'],
                        help='Terraform action to perform')
    parser.add_argument('--terraform-dir', default='terraform',
                        help='Terraform directory (default: terraform)')
    parser.add_argument('--workspace', help='Terraform workspace')
    parser.add_argument('--var-file', help='Terraform variable file')
    parser.add_argument(
        '--output-name', help='Specific output name to retrieve')
    parser.add_argument('--auto-approve', action='store_true',
                        help='Auto-approve apply/destroy operations')

    args = parser.parse_args()

    terraform_dir = Path(args.terraform_dir)
    if not terraform_dir.exists():
        print(
            f"Terraform directory {terraform_dir} does not exist", file=sys.stderr)
        sys.exit(1)

    success = False

    if args.action == 'init':
        success = terraform_init(str(terraform_dir), args.workspace)
    elif args.action == 'validate':
        success = terraform_validate(str(terraform_dir))
    elif args.action == 'plan':
        success = terraform_plan(str(terraform_dir), args.var_file)
    elif args.action == 'apply':
        success = terraform_apply(str(terraform_dir), args.auto_approve)
    elif args.action == 'destroy':
        success = terraform_destroy(str(terraform_dir), args.auto_approve)
    elif args.action == 'output':
        outputs = terraform_output(str(terraform_dir), args.output_name)
        if outputs:
            print(json.dumps(outputs, indent=2))
            success = True
        else:
            success = False

    if not success:
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()


