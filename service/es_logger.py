"""
Elasticsearch logging handler for structured logging.
"""
import logging
import time
from datetime import datetime
from typing import Optional, Dict, Any
from elasticsearch import Elasticsearch
from elasticsearch.exceptions import (
    ConnectionError as ESConnectionError,
    TransportError,
    NotFoundError,
    RequestError,
)


class ElasticsearchHandler(logging.Handler):
    """
    Custom logging handler that sends logs to Elasticsearch.
    """

    def __init__(self, es_host: str, index_name: str = "calc-logs"):
        """
        Initialize Elasticsearch handler.

        Args:
            es_host: Elasticsearch host URL
            index_name: Index name for logs
        """
        super().__init__()
        self.index_name = index_name
        self.es_client: Optional[Elasticsearch] = None
        self.es_host = es_host
        self._connect()

    def _connect(self):
        """Connect to Elasticsearch with retry logic."""
        max_retries = 5
        for attempt in range(max_retries):
            try:
                self.es_client = Elasticsearch(
                    [self.es_host],
                    max_retries=3,
                    retry_on_timeout=True,
                )
                # Test connection
                if self.es_client.ping():
                    print(f"Connected to Elasticsearch at {self.es_host}")
                    return
            except Exception as e:
                print(f"Attempt {attempt + 1}/{max_retries}: Failed to connect to Elasticsearch: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
        print("WARNING: Could not connect to Elasticsearch. Logs will not be persisted.")

    def emit(self, record: logging.LogRecord):
        """
        Emit log record to Elasticsearch.

        Args:
            record: Log record to emit
        """
        if not self.es_client:
            return

        try:
            # Build document from log record
            doc = {
                'timestamp': datetime.utcnow().isoformat(),
                'level': record.levelname,
                'logger': record.name,
                'message': record.getMessage(),
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno,
            }

            # Add extra fields if present
            if hasattr(record, 'extra_fields'):
                doc.update(record.extra_fields)

            # Index document
            self.es_client.index(
                index=self.index_name,
                document=doc
            )

        except (ESConnectionError, TransportError, RequestError, NotFoundError) as e:
            # Don't fail the application if logging fails
            print(f"Failed to log to Elasticsearch: {e}")
        except Exception as e:
            # Catch any other unexpected errors
            print(f"Unexpected error while logging to Elasticsearch: {e}")


class StructuredLogger:
    """
    Wrapper for structured logging with Elasticsearch.
    """

    def __init__(self, name: str, es_host: str):
        """
        Initialize structured logger.

        Args:
            name: Logger name
            es_host: Elasticsearch host URL
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

        # Elasticsearch handler
        es_handler = ElasticsearchHandler(es_host)
        es_handler.setLevel(logging.INFO)
        self.logger.addHandler(es_handler)

    def log_calculation(
        self,
        expression: str,
        result: Optional[float],
        status: str,
        processing_time_ms: float,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None,
    ):
        """
        Log calculation event with structured data.

        Args:
            expression: The arithmetic expression
            result: Calculation result (None if error)
            status: 'success' or 'error'
            processing_time_ms: Processing time in milliseconds
            error_type: Type of error if any
            error_message: Error message if any
        """
        extra_fields = {
            'event_type': 'calculation',
            'expression': expression,
            'result': result,
            'status': status,
            'processing_time_ms': processing_time_ms,
        }

        if error_type:
            extra_fields['error_type'] = error_type
        if error_message:
            extra_fields['error_message'] = error_message

        # Create log record with extra fields
        record = self.logger.makeRecord(
            self.logger.name,
            logging.INFO if status == 'success' else logging.ERROR,
            '(unknown file)', 0,
            f"Calculation: {expression} -> {status}",
            (),
            None
        )
        record.extra_fields = extra_fields

        self.logger.handle(record)

    def info(self, message: str, **kwargs):
        """Log info message."""
        record = self.logger.makeRecord(
            self.logger.name, logging.INFO,
            '(unknown file)', 0, message, (), None
        )
        if kwargs:
            record.extra_fields = kwargs
        self.logger.handle(record)

    def error(self, message: str, **kwargs):
        """Log error message."""
        record = self.logger.makeRecord(
            self.logger.name, logging.ERROR,
            '(unknown file)', 0, message, (), None
        )
        if kwargs:
            record.extra_fields = kwargs
        self.logger.handle(record)