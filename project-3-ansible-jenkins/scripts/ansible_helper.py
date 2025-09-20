#!/usr/bin/env python3
"""
Ansible helper utility for CI/CD pipelines.
Manages Ansible playbook execution and inventory management.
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


def ansible_galaxy_install(requirements_file: str) -> bool:
    """Install Ansible requirements from galaxy."""
    try:
        print(f"Installing Ansible requirements from {requirements_file}")
        cmd = ['ansible-galaxy', 'install', '-r', requirements_file]
        run_command(cmd)
        print("Ansible requirements installed successfully")
        return True
    except Exception as e:
        print(f"Failed to install Ansible requirements: {e}", file=sys.stderr)
        return False


def ansible_playbook_run(playbook: str, inventory: str = None, extra_vars: Dict[str, Any] = None,
                         vault_password_file: str = None, tags: List[str] = None) -> bool:
    """Run an Ansible playbook."""
    try:
        print(f"Running Ansible playbook: {playbook}")

        cmd = ['ansible-playbook', playbook]

        if inventory:
            cmd.extend(['-i', inventory])

        if extra_vars:
            # Convert dict to key=value format
            vars_str = ' '.join([f"{k}={v}" for k, v in extra_vars.items()])
            cmd.extend(['-e', vars_str])

        if vault_password_file:
            cmd.extend(['--vault-password-file', vault_password_file])

        if tags:
            cmd.extend(['--tags', ','.join(tags)])

        # Add verbose output
        cmd.append('-v')

        run_command(cmd)
        print(f"Playbook {playbook} completed successfully")
        return True

    except Exception as e:
        print(f"Playbook {playbook} failed: {e}", file=sys.stderr)
        return False


def ansible_inventory_list(inventory: str) -> List[Dict[str, Any]]:
    """List Ansible inventory hosts."""
    try:
        cmd = ['ansible-inventory', '-i', inventory, '--list']
        result = run_command(cmd)

        inventory_data = json.loads(result.stdout)
        return inventory_data

    except Exception as e:
        print(f"Failed to list inventory: {e}", file=sys.stderr)
        return {}


def ansible_vault_encrypt(file_path: str, vault_password_file: str) -> bool:
    """Encrypt a file with Ansible Vault."""
    try:
        print(f"Encrypting file: {file_path}")
        cmd = ['ansible-vault', 'encrypt', file_path,
               '--vault-password-file', vault_password_file]
        run_command(cmd)
        print(f"File {file_path} encrypted successfully")
        return True

    except Exception as e:
        print(f"Failed to encrypt file {file_path}: {e}", file=sys.stderr)
        return False


def ansible_vault_decrypt(file_path: str, vault_password_file: str) -> bool:
    """Decrypt a file with Ansible Vault."""
    try:
        print(f"Decrypting file: {file_path}")
        cmd = ['ansible-vault', 'decrypt', file_path,
               '--vault-password-file', vault_password_file]
        run_command(cmd)
        print(f"File {file_path} decrypted successfully")
        return True

    except Exception as e:
        print(f"Failed to decrypt file {file_path}: {e}", file=sys.stderr)
        return False


def create_dynamic_inventory(hosts: List[str], groups: Dict[str, List[str]] = None) -> str:
    """Create a dynamic inventory file."""
    inventory_data = {
        "_meta": {
            "hostvars": {}
        },
        "all": {
            "hosts": hosts,
            "children": groups or {}
        }
    }

    inventory_file = "/tmp/ansible_inventory.json"
    with open(inventory_file, 'w') as f:
        json.dump(inventory_data, f, indent=2)

    return inventory_file


def main():
    parser = argparse.ArgumentParser(
        description='Ansible helper for CI/CD pipelines')
    parser.add_argument('--action', required=True,
                        choices=['galaxy-install', 'playbook', 'inventory-list',
                                 'vault-encrypt', 'vault-decrypt', 'create-inventory'],
                        help='Ansible action to perform')
    parser.add_argument('--playbook', help='Ansible playbook to run')
    parser.add_argument('--inventory', help='Ansible inventory file')
    parser.add_argument('--requirements', help='Ansible requirements file')
    parser.add_argument(
        '--extra-vars', help='Extra variables for playbook (JSON string)')
    parser.add_argument('--vault-password-file', help='Vault password file')
    parser.add_argument('--tags', nargs='+', help='Tags to run')
    parser.add_argument('--file', help='File to encrypt/decrypt')
    parser.add_argument('--hosts', nargs='+',
                        help='Hosts for dynamic inventory')
    parser.add_argument(
        '--groups', help='Groups for dynamic inventory (JSON string)')

    args = parser.parse_args()

    success = False

    if args.action == 'galaxy-install':
        if not args.requirements:
            print("Requirements file is required for galaxy-install", file=sys.stderr)
            sys.exit(1)
        success = ansible_galaxy_install(args.requirements)

    elif args.action == 'playbook':
        if not args.playbook:
            print("Playbook is required for playbook action", file=sys.stderr)
            sys.exit(1)

        extra_vars = {}
        if args.extra_vars:
            try:
                extra_vars = json.loads(args.extra_vars)
            except json.JSONDecodeError as e:
                print(f"Invalid JSON in extra-vars: {e}", file=sys.stderr)
                sys.exit(1)

        success = ansible_playbook_run(
            args.playbook,
            args.inventory,
            extra_vars,
            args.vault_password_file,
            args.tags
        )

    elif args.action == 'inventory-list':
        if not args.inventory:
            print("Inventory is required for inventory-list action", file=sys.stderr)
            sys.exit(1)
        inventory_data = ansible_inventory_list(args.inventory)
        print(json.dumps(inventory_data, indent=2))
        success = bool(inventory_data)

    elif args.action == 'vault-encrypt':
        if not args.file or not args.vault_password_file:
            print(
                "File and vault-password-file are required for vault-encrypt", file=sys.stderr)
            sys.exit(1)
        success = ansible_vault_encrypt(args.file, args.vault_password_file)

    elif args.action == 'vault-decrypt':
        if not args.file or not args.vault_password_file:
            print(
                "File and vault-password-file are required for vault-decrypt", file=sys.stderr)
            sys.exit(1)
        success = ansible_vault_decrypt(args.file, args.vault_password_file)

    elif args.action == 'create-inventory':
        if not args.hosts:
            print("Hosts are required for create-inventory action", file=sys.stderr)
            sys.exit(1)

        groups = {}
        if args.groups:
            try:
                groups = json.loads(args.groups)
            except json.JSONDecodeError as e:
                print(f"Invalid JSON in groups: {e}", file=sys.stderr)
                sys.exit(1)

        inventory_file = create_dynamic_inventory(args.hosts, groups)
        print(f"Dynamic inventory created: {inventory_file}")
        success = True

    if not success:
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()


