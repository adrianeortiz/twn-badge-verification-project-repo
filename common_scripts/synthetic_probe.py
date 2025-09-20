#!/usr/bin/env python3
"""
Synthetic monitoring probe for website health checks.
Tests endpoints and reports results in JSON format.
"""

import argparse
import json
import requests
import sys
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin


class SyntheticProbe:
    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.results = []

    def check_endpoint(self, path: str, expected_status: int = 200) -> Dict:
        """Check a single endpoint and return result."""
        url = urljoin(self.base_url, path)
        start_time = time.time()

        result = {
            'url': url,
            'path': path,
            'timestamp': time.time(),
            'success': False,
            'status_code': None,
            'response_time': 0,
            'error': None
        }

        try:
            response = requests.get(url, timeout=self.timeout)
            result['status_code'] = response.status_code
            result['response_time'] = time.time() - start_time
            result['success'] = response.status_code == expected_status

            if not result['success']:
                result['error'] = f"Expected status {expected_status}, got {response.status_code}"

        except requests.exceptions.Timeout:
            result['error'] = f"Request timeout after {self.timeout}s"
        except requests.exceptions.ConnectionError:
            result['error'] = "Connection error"
        except Exception as e:
            result['error'] = str(e)

        self.results.append(result)
        return result

    def check_health_endpoint(self) -> Dict:
        """Check the health endpoint."""
        return self.check_endpoint('/health', 200)

    def check_root_endpoint(self) -> Dict:
        """Check the root endpoint."""
        return self.check_endpoint('/', 200)

    def check_metrics_endpoint(self) -> Dict:
        """Check the metrics endpoint."""
        return self.check_endpoint('/metrics', 200)

    def run_checks(self, endpoints: List[str] = None) -> Dict:
        """Run all configured checks."""
        if endpoints is None:
            endpoints = ['/', '/health', '/metrics']

        for endpoint in endpoints:
            self.check_endpoint(endpoint)

        # Calculate overall success
        overall_success = all(r['success'] for r in self.results)
        avg_response_time = sum(r['response_time']
                                for r in self.results) / len(self.results)

        summary = {
            'overall_success': overall_success,
            'total_checks': len(self.results),
            'successful_checks': sum(1 for r in self.results if r['success']),
            'average_response_time': avg_response_time,
            'timestamp': time.time(),
            'results': self.results
        }

        return summary


def main():
    parser = argparse.ArgumentParser(description='Synthetic monitoring probe')
    parser.add_argument('--url', required=True, help='Base URL to probe')
    parser.add_argument('--endpoints', nargs='+', default=['/', '/health'],
                        help='Endpoints to check (default: /, /health)')
    parser.add_argument('--timeout', type=int, default=30,
                        help='Request timeout in seconds')
    parser.add_argument('--output', choices=['json', 'text'], default='json',
                        help='Output format')
    parser.add_argument('--exit-on-failure', action='store_true',
                        help='Exit with non-zero code on any failure')

    args = parser.parse_args()

    probe = SyntheticProbe(args.url, args.timeout)
    summary = probe.run_checks(args.endpoints)

    if args.output == 'json':
        print(json.dumps(summary, indent=2))
    else:
        print(f"Probe Results for {args.url}")
        print(f"Overall Success: {summary['overall_success']}")
        print(
            f"Successful Checks: {summary['successful_checks']}/{summary['total_checks']}")
        print(
            f"Average Response Time: {summary['average_response_time']:.3f}s")
        print("\nDetailed Results:")
        for result in summary['results']:
            status = "✓" if result['success'] else "✗"
            print(
                f"  {status} {result['url']} - {result['status_code']} ({result['response_time']:.3f}s)")
            if result['error']:
                print(f"    Error: {result['error']}")

    if args.exit_on_failure and not summary['overall_success']:
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()


