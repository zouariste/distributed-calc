#!/usr/bin/env python3
"""
Quick test script for batch API endpoints.
Run this after starting the service with `make up`.
"""
import requests
import json

SERVICE_URL = "http://localhost:8000"


def test_single_expression():
    """Test single expression endpoint."""
    print("=" * 60)
    print("TEST 1: Single Expression")
    print("=" * 60)

    response = requests.post(
        f"{SERVICE_URL}/calculate",
        json={"expression": "10 + 20 * 3"}
    )

    data = response.json()
    print(f"Expression: {data['expression']}")
    print(f"Result: {data['result']}")
    print(f"Status: {data['status']}")
    print(f"Processing time: {data['processing_time_ms']:.2f}ms\n")


def test_batch_array():
    """Test batch array endpoint."""
    print("=" * 60)
    print("TEST 2: Batch Array (5 expressions)")
    print("=" * 60)

    expressions = [
        "10 + 20",
        "50 * 30 - 10",
        "100 / 0",  # Division by zero
        "invalid +++",  # Malformed
        "200 - 50 + 25"
    ]

    response = requests.post(
        f"{SERVICE_URL}/calculate/batch",
        json={"expressions": expressions}
    )

    data = response.json()
    print(f"Total: {data['total']}")
    print(f"Success: {data['success']}")
    print(f"Errors: {data['errors']}")
    print(f"Total processing time: {data['processing_time_ms']:.2f}ms\n")

    print("Results:")
    for result in data['results']:
        status_symbol = "✓" if result['status'] == 'success' else "✗"
        if result['status'] == 'success':
            print(f"  {status_symbol} {result['expression']} = {result['result']}")
        else:
            print(f"  {status_symbol} {result['expression']} - {result['error_type']}: {result['error_message']}")
    print()


def test_file_upload():
    """Test file upload endpoint."""
    print("=" * 60)
    print("TEST 3: File Upload")
    print("=" * 60)

    # Use the existing operations.txt file
    with open('operations.txt', 'rb') as f:
        files = {'file': ('operations.txt', f, 'text/plain')}
        response = requests.post(
            f"{SERVICE_URL}/calculate/file",
            files=files
        )

    data = response.json()
    print(f"Total: {data['total']}")
    print(f"Success: {data['success']}")
    print(f"Errors: {data['errors']}")
    print(f"Total processing time: {data['processing_time_ms']:.2f}ms\n")

    print("First 5 results:")
    for result in data['results'][:5]:
        status_symbol = "✓" if result['status'] == 'success' else "✗"
        if result['status'] == 'success':
            print(f"  {status_symbol} {result['expression']} = {result['result']}")
        else:
            print(f"  {status_symbol} {result['expression']} - ERROR")
    print()


def test_large_batch():
    """Test large batch processing."""
    print("=" * 60)
    print("TEST 4: Large Batch (100 expressions)")
    print("=" * 60)

    expressions = [f"{i} + {i*2} - {i//2}" for i in range(1, 101)]

    response = requests.post(
        f"{SERVICE_URL}/calculate/batch",
        json={"expressions": expressions}
    )

    data = response.json()
    print(f"Total: {data['total']}")
    print(f"Success: {data['success']}")
    print(f"Errors: {data['errors']}")
    print(f"Total processing time: {data['processing_time_ms']:.2f}ms")
    print(f"Average time per expression: {data['processing_time_ms']/data['total']:.2f}ms\n")


def main():
    """Run all tests."""
    print("\n🧪 Testing Batch API Endpoints")
    print("Service URL:", SERVICE_URL)
    print()

    # Check if service is running
    try:
        response = requests.get(f"{SERVICE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("❌ Service is not healthy!")
            return
    except requests.exceptions.RequestException:
        print("❌ Cannot connect to service!")
        print("Make sure the service is running: make up")
        return

    print("✅ Service is healthy\n")

    try:
        test_single_expression()
        test_batch_array()
        test_file_upload()
        test_large_batch()

        print("=" * 60)
        print("✅ All tests completed!")
        print("=" * 60)
        print()
        print("Next steps:")
        print("  • View API docs: http://localhost:8000/docs")
        print("  • View logs in Kibana: http://localhost:5601")
        print("  • See BATCH_API_GUIDE.md for more examples")

    except Exception as e:
        print(f"❌ Test failed: {e}")


if __name__ == "__main__":
    main()
