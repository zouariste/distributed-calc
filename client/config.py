"""
Client configuration.
"""
import os

# Service configuration
SERVICE_URL = os.getenv('SERVICE_URL', 'http://service:8000')
OPERATIONS_FILE = os.getenv('OPERATIONS_FILE', '/app/operations.txt')

# Retry configuration
MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
INITIAL_BACKOFF = float(os.getenv('INITIAL_BACKOFF', '1.0'))  # seconds
MAX_BACKOFF = float(os.getenv('MAX_BACKOFF', '30.0'))  # seconds
BACKOFF_MULTIPLIER = float(os.getenv('BACKOFF_MULTIPLIER', '2.0'))

# Request timeout
REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', '30'))  # seconds
