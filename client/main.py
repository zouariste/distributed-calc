"""
Client for sending arithmetic operations to the processing service.
Includes retry logic with exponential backoff.
"""
import time
import sys
from typing import Optional, Dict, Any
import requests
from requests.exceptions import RequestException, ConnectionError, Timeout

import config


class ServiceClient:
    """
    Client for arithmetic processing service with retry logic.
    """

    def __init__(self, service_url: str):
        """
        Initialize service client.

        Args:
            service_url: Base URL of the service
        """
        self.service_url = service_url
        self.calculate_endpoint = f"{service_url}/calculate"
        self.health_endpoint = f"{service_url}/health"
        self.session = requests.Session()

    def wait_for_service(self, max_wait: int = 60):
        """
        Wait for service to be ready.

        Args:
            max_wait: Maximum time to wait in seconds
        """
        print(f"Waiting for service at {self.service_url}...")
        start_time = time.time()

        while time.time() - start_time < max_wait:
            try:
                response = self.session.get(
                    self.health_endpoint,
                    timeout=5
                )
                if response.status_code == 200:
                    print("✓ Service is ready")
                    return
            except RequestException:
                pass

            time.sleep(2)

        print(f"✗ Service not ready after {max_wait}s", file=sys.stderr)
        sys.exit(1)

    def calculate_with_retry(self, expression: str) -> Optional[Dict[str, Any]]:
        """
        Send calculation request with retry logic.

        Args:
            expression: Arithmetic expression to evaluate

        Returns:
            dict: Response from service or None if all retries failed
        """
        backoff = config.INITIAL_BACKOFF

        for attempt in range(1, config.MAX_RETRIES + 1):
            try:
                response = self.session.post(
                    self.calculate_endpoint,
                    json={'expression': expression},
                    timeout=config.REQUEST_TIMEOUT
                )

                # Success (200) or client error (4xx) - don't retry
                if response.status_code < 500:
                    return response.json()

                # Server error (5xx) - retry
                print(f"  Attempt {attempt}/{config.MAX_RETRIES}: Server error {response.status_code}")

            except ConnectionError as e:
                print(f"  Attempt {attempt}/{config.MAX_RETRIES}: Connection failed - {e}")

            except Timeout as e:
                print(f"  Attempt {attempt}/{config.MAX_RETRIES}: Request timeout - {e}")

            except RequestException as e:
                print(f"  Attempt {attempt}/{config.MAX_RETRIES}: Request failed - {e}")

            # Retry with exponential backoff
            if attempt < config.MAX_RETRIES:
                sleep_time = min(backoff, config.MAX_BACKOFF)
                print(f"  Retrying in {sleep_time:.1f}s...")
                time.sleep(sleep_time)
                backoff *= config.BACKOFF_MULTIPLIER

        print(f"  ✗ Failed after {config.MAX_RETRIES} attempts")
        return None

    def process_operations_file(self, filepath: str):
        """
        Read and process operations from file.

        Args:
            filepath: Path to operations file
        """
        try:
            with open(filepath, 'r') as f:
                operations = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"Error: File not found: {filepath}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error reading file: {e}", file=sys.stderr)
            sys.exit(1)

        print(f"\nProcessing {len(operations)} operations...\n")

        success_count = 0
        error_count = 0
        failed_count = 0

        for i, expression in enumerate(operations, 1):
            print(f"[{i}/{len(operations)}] {expression}")

            result = self.calculate_with_retry(expression)

            if result is None:
                # Complete failure (couldn't reach service)
                failed_count += 1
                print(f"  ✗ FAILED (service unreachable)\n")

            elif result.get('status') == 'success':
                # Successful calculation
                success_count += 1
                print(f"  ✓ Result: {result['result']}")
                print(f"  ⏱  Processing time: {result['processing_time_ms']:.2f}ms\n")

            else:
                # Error from service (malformed, division by zero, etc.)
                error_count += 1
                error_type = result.get('error_type', 'unknown')
                error_msg = result.get('error_message', 'Unknown error')
                print(f"  ✗ ERROR ({error_type}): {error_msg}\n")

        # Summary
        print("=" * 60)
        print(f"Summary:")
        print(f"  Total: {len(operations)}")
        print(f"  ✓ Success: {success_count}")
        print(f"  ✗ Errors: {error_count} (malformed/division by zero)")
        print(f"  ✗ Failed: {failed_count} (service unreachable)")
        print("=" * 60)


def main():
    """
    Main entry point.
    """
    print(f"Arithmetic Processing Client")
    print(f"Service URL: {config.SERVICE_URL}")
    print(f"Operations file: {config.OPERATIONS_FILE}")
    print(f"Max retries: {config.MAX_RETRIES}")
    print("-" * 60)

    # Create client
    client = ServiceClient(config.SERVICE_URL)

    # Wait for service to be ready
    client.wait_for_service()

    # Process operations
    client.process_operations_file(config.OPERATIONS_FILE)


if __name__ == "__main__":
    main()
