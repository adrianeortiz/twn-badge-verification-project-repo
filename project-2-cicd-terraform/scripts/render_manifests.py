#!/usr/bin/env python3
"""
Kubernetes manifest renderer for CI/CD pipelines.
Templates manifests with image, tag, and namespace values.
"""

import argparse
import os
import sys
from pathlib import Path
import re


def render_manifest(content: str, image: str, tag: str, namespace: str) -> str:
    """Render a manifest template with the provided values."""
    # Replace common placeholders
    content = content.replace('{{IMAGE}}', image)
    content = content.replace('{{TAG}}', tag)
    content = content.replace('{{NAMESPACE}}', namespace)
    content = content.replace('{{IMAGE_TAG}}', f"{image}:{tag}")

    # Handle more complex patterns
    content = re.sub(r'image:\s*\{\{.*\}\}', f'image: {image}:{tag}', content)
    content = re.sub(r'namespace:\s*\{\{.*\}\}',
                     f'namespace: {namespace}', content)

    return content


def main():
    parser = argparse.ArgumentParser(description='Render Kubernetes manifests')
    parser.add_argument('--image', required=True, help='Docker image name')
    parser.add_argument('--tag', required=True, help='Docker image tag')
    parser.add_argument('--namespace', required=True,
                        help='Kubernetes namespace')
    parser.add_argument('--in', dest='input_dir', required=True,
                        help='Input directory with templates')
    parser.add_argument('--out', dest='output_dir', required=True,
                        help='Output directory for rendered manifests')

    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)

    if not input_dir.exists():
        print(f"Input directory {input_dir} does not exist", file=sys.stderr)
        sys.exit(1)

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Process all YAML files in input directory
    yaml_files = list(input_dir.glob('*.yaml')) + list(input_dir.glob('*.yml'))

    if not yaml_files:
        print(f"No YAML files found in {input_dir}", file=sys.stderr)
        sys.exit(1)

    for yaml_file in yaml_files:
        try:
            # Read template
            with open(yaml_file, 'r') as f:
                content = f.read()

            # Render template
            rendered = render_manifest(
                content, args.image, args.tag, args.namespace)

            # Write to output directory
            output_file = output_dir / yaml_file.name
            with open(output_file, 'w') as f:
                f.write(rendered)

            print(f"Rendered {yaml_file} -> {output_file}")

        except Exception as e:
            print(f"Error processing {yaml_file}: {e}", file=sys.stderr)
            sys.exit(1)

    print(
        f"Successfully rendered {len(yaml_files)} manifest(s) to {output_dir}")


if __name__ == "__main__":
    main()


