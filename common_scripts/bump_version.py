#!/usr/bin/env python3
"""
Version bumping utility for CI/CD pipelines.
Supports semantic versioning with major, minor, and patch increments.
"""

import sys
import re
import os
from typing import Tuple


def parse_version(version_str: str) -> Tuple[int, int, int]:
    """Parse semantic version string into tuple of integers."""
    pattern = r'^(\d+)\.(\d+)\.(\d+)$'
    match = re.match(pattern, version_str.strip())
    if not match:
        raise ValueError(f"Invalid version format: {version_str}")
    return tuple(int(x) for x in match.groups())


def format_version(major: int, minor: int, patch: int) -> str:
    """Format version tuple back to semantic version string."""
    return f"{major}.{minor}.{patch}"


def bump_version(version_str: str, bump_type: str) -> str:
    """Bump version according to the specified type."""
    major, minor, patch = parse_version(version_str)
    
    if bump_type == "major":
        return format_version(major + 1, 0, 0)
    elif bump_type == "minor":
        return format_version(major, minor + 1, 0)
    elif bump_type == "patch":
        return format_version(major, minor, patch + 1)
    else:
        raise ValueError(f"Invalid bump type: {bump_type}. Use major, minor, or patch")


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 bump_version.py <VERSION_FILE> <bump_type>")
        print("  bump_type: major, minor, or patch")
        sys.exit(1)
    
    version_file = sys.argv[1]
    bump_type = sys.argv[2]
    
    if not os.path.exists(version_file):
        print(f"Version file {version_file} does not exist")
        sys.exit(1)
    
    try:
        # Read current version
        with open(version_file, 'r') as f:
            current_version = f.read().strip()
        
        # Bump version
        new_version = bump_version(current_version, bump_type)
        
        # Write new version
        with open(version_file, 'w') as f:
            f.write(new_version)
        
        print(f"Version bumped from {current_version} to {new_version}")
        print(new_version)  # Print for Jenkins to capture
        
    except Exception as e:
        print(f"Error bumping version: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()


