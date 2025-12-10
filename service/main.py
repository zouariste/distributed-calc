"""
FastAPI service for distributed arithmetic processing.
"""
import os
import time
from contextlib import asynccontextmanager
from typing import Optional, List
from concurrent.futures import as_completed

from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel, Field

from calculator import calculator, CalculatorError, DivisionByZeroError, MalformedExpressionError
from es_logger import StructuredLogger
from worker_pool import WorkerPool


# Configuration
ES_HOST = os.getenv('ELASTICSEARCH_HOST', 'http://elasticsearch:9200')
MAX_WORKERS = int(os.getenv('MAX_WORKERS', '10'))

# Global instances
worker_pool: Optional[WorkerPool] = None
logger: Optional[StructuredLogger] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    """
    global worker_pool, logger

    # Startup
    worker_pool = WorkerPool(max_workers=MAX_WORKERS)
    logger = StructuredLogger(name='calc-service', es_host=ES_HOST)
    logger.info("Service started", max_workers=MAX_WORKERS)

    yield

    # Shutdown
    logger.info("Service shutting down")
    worker_pool.shutdown(wait=True)


app = FastAPI(
    title="Distributed Arithmetic Service",
    description="Production-grade arithmetic processing service",
    version="1.0.0",
    lifespan=lifespan
)


# Request/Response Models
class CalculateRequest(BaseModel):
    expression: str = Field(..., description="Arithmetic expression to evaluate")


class CalculateResponse(BaseModel):
    expression: str
    result: Optional[float] = None
    status: str  # 'success' or 'error'
    processing_time_ms: float
    error_type: Optional[str] = None
    error_message: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    timestamp: float


class MetricsResponse(BaseModel):
    max_workers: int
    active_tasks: int


class BatchCalculateRequest(BaseModel):
    expressions: List[str] = Field(..., description="List of arithmetic expressions to evaluate")


class BatchCalculateResponse(BaseModel):
    total: int
    success: int
    errors: int
    processing_time_ms: float
    results: List[CalculateResponse]


# Helper function
def _process_expression(expression: str) -> CalculateResponse:
    """
    Process a single expression (internal helper).

    Args:
        expression: Arithmetic expression to evaluate

    Returns:
        CalculateResponse: Result or error details
    """
    start_time = time.time()
    expression = expression.strip()

    try:
        # Submit to thread pool for parallel processing
        future = worker_pool.submit(calculator.evaluate, expression)

        # Wait for result
        result = future.result(timeout=30)
        processing_time_ms = (time.time() - start_time) * 1000

        # Log success
        logger.log_calculation(
            expression=expression,
            result=result,
            status='success',
            processing_time_ms=processing_time_ms
        )

        return CalculateResponse(
            expression=expression,
            result=result,
            status='success',
            processing_time_ms=processing_time_ms
        )

    except DivisionByZeroError as e:
        processing_time_ms = (time.time() - start_time) * 1000
        error_msg = str(e)

        logger.log_calculation(
            expression=expression,
            result=None,
            status='error',
            processing_time_ms=processing_time_ms,
            error_type='division_by_zero',
            error_message=error_msg
        )

        return CalculateResponse(
            expression=expression,
            status='error',
            processing_time_ms=processing_time_ms,
            error_type='division_by_zero',
            error_message=error_msg
        )

    except (MalformedExpressionError, CalculatorError) as e:
        processing_time_ms = (time.time() - start_time) * 1000
        error_msg = str(e)
        error_type = 'malformed_expression' if isinstance(e, MalformedExpressionError) else 'calculator_error'

        logger.log_calculation(
            expression=expression,
            result=None,
            status='error',
            processing_time_ms=processing_time_ms,
            error_type=error_type,
            error_message=error_msg
        )

        return CalculateResponse(
            expression=expression,
            status='error',
            processing_time_ms=processing_time_ms,
            error_type=error_type,
            error_message=error_msg
        )

    except Exception as e:
        processing_time_ms = (time.time() - start_time) * 1000
        error_msg = f"Internal error: {str(e)}"

        logger.log_calculation(
            expression=expression,
            result=None,
            status='error',
            processing_time_ms=processing_time_ms,
            error_type='internal_error',
            error_message=error_msg
        )

        return CalculateResponse(
            expression=expression,
            status='error',
            processing_time_ms=processing_time_ms,
            error_type='internal_error',
            error_message=error_msg
        )


# Endpoints
@app.post("/calculate", response_model=CalculateResponse)
async def calculate(request: CalculateRequest) -> CalculateResponse:
    """
    Evaluate single arithmetic expression.

    Args:
        request: Calculate request containing expression

    Returns:
        CalculateResponse: Result or error details
    """
    result = _process_expression(request.expression)

    # Raise HTTP exception for malformed expressions (backward compatibility)
    if result.status == 'error' and result.error_type in ['malformed_expression', 'calculator_error']:
        raise HTTPException(status_code=400, detail=result.error_message)

    return result


@app.post("/calculate/batch", response_model=BatchCalculateResponse)
async def calculate_batch(request: BatchCalculateRequest) -> BatchCalculateResponse:
    """
    Evaluate multiple arithmetic expressions in parallel.

    Args:
        request: Batch request containing list of expressions

    Returns:
        BatchCalculateResponse: Results for all expressions
    """
    start_time = time.time()

    if not request.expressions:
        raise HTTPException(status_code=400, detail="No expressions provided")

    if len(request.expressions) > 1000:
        raise HTTPException(status_code=400, detail="Maximum 1000 expressions per batch")

    # Process all expressions in parallel using thread pool
    results = []
    for expression in request.expressions:
        result = _process_expression(expression)
        results.append(result)

    processing_time_ms = (time.time() - start_time) * 1000

    # Count successes and errors
    success_count = sum(1 for r in results if r.status == 'success')
    error_count = len(results) - success_count

    logger.info(
        f"Batch calculation completed",
        total=len(results),
        success=success_count,
        errors=error_count,
        processing_time_ms=processing_time_ms
    )

    return BatchCalculateResponse(
        total=len(results),
        success=success_count,
        errors=error_count,
        processing_time_ms=processing_time_ms,
        results=results
    )


@app.post("/calculate/file", response_model=BatchCalculateResponse)
async def calculate_file(file: UploadFile = File(...)) -> BatchCalculateResponse:
    """
    Evaluate arithmetic expressions from uploaded file.
    File should contain one expression per line.

    Args:
        file: Uploaded text file with expressions

    Returns:
        BatchCalculateResponse: Results for all expressions
    """
    start_time = time.time()

    # Read file content
    try:
        content = await file.read()
        text = content.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded text")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading file: {str(e)}")

    # Parse expressions (one per line)
    expressions = [line.strip() for line in text.split('\n') if line.strip()]

    if not expressions:
        raise HTTPException(status_code=400, detail="No expressions found in file")

    if len(expressions) > 10000:
        raise HTTPException(status_code=400, detail="Maximum 10000 expressions per file")

    logger.info(
        f"Processing file batch",
        filename=file.filename,
        expression_count=len(expressions)
    )

    # Process all expressions
    results = []
    for expression in expressions:
        result = _process_expression(expression)
        results.append(result)

    processing_time_ms = (time.time() - start_time) * 1000

    # Count successes and errors
    success_count = sum(1 for r in results if r.status == 'success')
    error_count = len(results) - success_count

    logger.info(
        f"File batch calculation completed",
        filename=file.filename,
        total=len(results),
        success=success_count,
        errors=error_count,
        processing_time_ms=processing_time_ms
    )

    return BatchCalculateResponse(
        total=len(results),
        success=success_count,
        errors=error_count,
        processing_time_ms=processing_time_ms,
        results=results
    )


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """
    Health check endpoint.

    Returns:
        HealthResponse: Service health status
    """
    return HealthResponse(
        status="healthy",
        timestamp=time.time()
    )


@app.get("/metrics", response_model=MetricsResponse)
async def metrics() -> MetricsResponse:
    """
    Get service metrics.

    Returns:
        MetricsResponse: Worker pool metrics
    """
    stats = worker_pool.get_stats()
    return MetricsResponse(
        max_workers=stats['max_workers'],
        active_tasks=stats['active_tasks']
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
