"""
Thread pool worker manager for parallel computation.
"""
from concurrent.futures import ThreadPoolExecutor, Future
from typing import Callable, Any
import time


class WorkerPool:
    """
    Manages thread pool for parallel computation.
    """

    def __init__(self, max_workers: int = 10):
        """
        Initialize worker pool.

        Args:
            max_workers: Maximum number of worker threads
        """
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="calc-worker"
        )
        self.active_tasks = 0

    def submit(self, func: Callable, *args, **kwargs) -> Future:
        """
        Submit task to thread pool.

        Args:
            func: Function to execute
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Future: Future object representing the task
        """
        self.active_tasks += 1

        def wrapper():
            try:
                return func(*args, **kwargs)
            finally:
                self.active_tasks -= 1

        return self.executor.submit(wrapper)

    def shutdown(self, wait: bool = True):
        """
        Shutdown worker pool.

        Args:
            wait: If True, wait for all tasks to complete
        """
        self.executor.shutdown(wait=wait)

    def get_stats(self) -> dict:
        """
        Get worker pool statistics.

        Returns:
            dict: Pool statistics
        """
        return {
            'max_workers': self.max_workers,
            'active_tasks': self.active_tasks,
        }
