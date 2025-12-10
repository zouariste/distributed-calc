"""
Unit tests for FastAPI service.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../service'))

import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

# Mock Elasticsearch before importing service modules
sys.modules['elasticsearch'] = Mock()

from main import app


class TestServiceAPI:
    """Test suite for FastAPI service."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)

    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert 'timestamp' in data

    def test_metrics_endpoint(self, client):
        """Test metrics endpoint."""
        response = client.get("/metrics")
        assert response.status_code == 200
        data = response.json()
        assert 'max_workers' in data
        assert 'active_tasks' in data
        assert isinstance(data['max_workers'], int)
        assert isinstance(data['active_tasks'], int)

    def test_calculate_simple_addition(self, client):
        """Test simple addition calculation."""
        response = client.post(
            "/calculate",
            json={"expression": "10 + 20"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'success'
        assert data['result'] == 30.0
        assert data['expression'] == "10 + 20"
        assert 'processing_time_ms' in data

    def test_calculate_complex_expression(self, client):
        """Test complex expression calculation."""
        response = client.post(
            "/calculate",
            json={"expression": "100 + 50 * 2 - 30 / 5"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'success'
        assert data['result'] == 194.0

    def test_calculate_with_parentheses(self, client):
        """Test calculation with parentheses."""
        response = client.post(
            "/calculate",
            json={"expression": "(10 + 20) * 3"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'success'
        assert data['result'] == 90.0

    def test_calculate_negative_result(self, client):
        """Test calculation resulting in negative number."""
        response = client.post(
            "/calculate",
            json={"expression": "10 - 50"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'success'
        assert data['result'] == -40.0

    def test_calculate_float_result(self, client):
        """Test calculation with float result."""
        response = client.post(
            "/calculate",
            json={"expression": "10 / 3"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'success'
        assert abs(data['result'] - 3.333333) < 0.00001

    def test_calculate_division_by_zero(self, client):
        """Test division by zero error handling."""
        response = client.post(
            "/calculate",
            json={"expression": "10 / 0"}
        )
        assert response.status_code == 200  # Returns 200 with error status
        data = response.json()
        assert data['status'] == 'error'
        assert data['error_type'] == 'division_by_zero'
        assert data['result'] is None

    def test_calculate_malformed_expression(self, client):
        """Test malformed expression error handling."""
        response = client.post(
            "/calculate",
            json={"expression": "10 ++ 20"}
        )
        assert response.status_code == 400
        assert 'detail' in response.json()

    def test_calculate_invalid_syntax(self, client):
        """Test invalid syntax error handling."""
        response = client.post(
            "/calculate",
            json={"expression": "10 + "}
        )
        assert response.status_code == 400

    def test_calculate_empty_expression(self, client):
        """Test empty expression error handling."""
        response = client.post(
            "/calculate",
            json={"expression": ""}
        )
        assert response.status_code == 400

    def test_calculate_with_letters(self, client):
        """Test expression with letters error handling."""
        response = client.post(
            "/calculate",
            json={"expression": "10 + abc"}
        )
        assert response.status_code == 400

    def test_calculate_code_injection(self, client):
        """Test code injection prevention."""
        response = client.post(
            "/calculate",
            json={"expression": "__import__('os').system('ls')"}
        )
        assert response.status_code == 400

    def test_calculate_whitespace_expression(self, client):
        """Test expression with whitespace."""
        response = client.post(
            "/calculate",
            json={"expression": "  10 + 20  "}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['result'] == 30.0

    def test_calculate_missing_expression(self, client):
        """Test missing expression field."""
        response = client.post(
            "/calculate",
            json={}
        )
        assert response.status_code == 422  # Validation error

    def test_calculate_invalid_json(self, client):
        """Test invalid JSON payload."""
        response = client.post(
            "/calculate",
            data="not json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_api_docs_available(self, client):
        """Test that API documentation is available."""
        response = client.get("/docs")
        assert response.status_code == 200

    def test_openapi_schema_available(self, client):
        """Test that OpenAPI schema is available."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert 'openapi' in schema
        assert 'paths' in schema
        assert '/calculate' in schema['paths']
        assert '/health' in schema['paths']
        assert '/metrics' in schema['paths']

    # Batch endpoint tests
    def test_batch_calculate_success(self, client):
        """Test batch calculation with multiple expressions."""
        response = client.post(
            "/calculate/batch",
            json={
                "expressions": [
                    "10 + 20",
                    "50 * 2",
                    "100 - 30"
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 3
        assert data['success'] == 3
        assert data['errors'] == 0
        assert len(data['results']) == 3
        assert data['results'][0]['result'] == 30.0
        assert data['results'][1]['result'] == 100.0
        assert data['results'][2]['result'] == 70.0

    def test_batch_calculate_with_errors(self, client):
        """Test batch calculation with some errors."""
        response = client.post(
            "/calculate/batch",
            json={
                "expressions": [
                    "10 + 20",
                    "100 / 0",
                    "invalid +++",
                    "50 * 2"
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 4
        assert data['success'] == 2
        assert data['errors'] == 2
        assert len(data['results']) == 4

        # Check success
        assert data['results'][0]['status'] == 'success'
        assert data['results'][0]['result'] == 30.0

        # Check division by zero
        assert data['results'][1]['status'] == 'error'
        assert data['results'][1]['error_type'] == 'division_by_zero'

        # Check malformed
        assert data['results'][2]['status'] == 'error'
        assert data['results'][2]['error_type'] == 'malformed_expression'

        # Check success
        assert data['results'][3]['status'] == 'success'
        assert data['results'][3]['result'] == 100.0

    def test_batch_calculate_empty(self, client):
        """Test batch calculation with empty array."""
        response = client.post(
            "/calculate/batch",
            json={"expressions": []}
        )
        assert response.status_code == 400

    def test_batch_calculate_large_batch(self, client):
        """Test batch calculation with many expressions."""
        expressions = [f"{i} + {i*2}" for i in range(100)]
        response = client.post(
            "/calculate/batch",
            json={"expressions": expressions}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 100
        assert data['success'] == 100
        assert data['errors'] == 0

    def test_batch_calculate_too_large(self, client):
        """Test batch calculation exceeding limit."""
        expressions = [f"{i} + {i}" for i in range(1001)]
        response = client.post(
            "/calculate/batch",
            json={"expressions": expressions}
        )
        assert response.status_code == 400

    def test_file_upload_calculate(self, client):
        """Test file upload calculation."""
        from io import BytesIO

        # Create test file content
        file_content = "10 + 20\n50 * 2\n100 - 30\n"
        file = BytesIO(file_content.encode('utf-8'))

        response = client.post(
            "/calculate/file",
            files={"file": ("test.txt", file, "text/plain")}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 3
        assert data['success'] == 3
        assert data['errors'] == 0
        assert len(data['results']) == 3

    def test_file_upload_with_errors(self, client):
        """Test file upload with some errors."""
        from io import BytesIO

        file_content = "10 + 20\n100 / 0\ninvalid +++\n50 * 2\n"
        file = BytesIO(file_content.encode('utf-8'))

        response = client.post(
            "/calculate/file",
            files={"file": ("test.txt", file, "text/plain")}
        )
        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 4
        assert data['success'] == 2
        assert data['errors'] == 2

    def test_file_upload_empty(self, client):
        """Test file upload with empty file."""
        from io import BytesIO

        file_content = "\n\n\n"
        file = BytesIO(file_content.encode('utf-8'))

        response = client.post(
            "/calculate/file",
            files={"file": ("test.txt", file, "text/plain")}
        )
        assert response.status_code == 400
