import asyncio
import logging
from typing import Callable, Awaitable, Any
from fastapi import HTTPException

logger = logging.getLogger(__name__)


async def retry_with_exponential_backoff(
    func: Callable[[], Awaitable[Any]],
    *,
    max_retries: int = 4,
    base_delay: float = 1.0,
):
    """
    Retries an async function using exponential backoff.

    Delays:
    1s -> 2s -> 4s -> 8s

    Retries only on HTTP 503 errors.
    """
    attempt = 0

    while True:
        try:
            return await func()
        except HTTPException as exc:
            if exc.status_code != 503:
                raise

            if attempt >= max_retries:
                logger.error("Max retries reached. Giving up.")
                raise

            delay = base_delay * (2 ** attempt)
            attempt += 1

            logger.warning(
                f"Retrying after {delay:.1f}s (attempt {attempt}/{max_retries})"
            )

            await asyncio.sleep(delay)
