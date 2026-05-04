import asyncio
import functools
import logging
from typing import Any, Callable, TypeVar

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def retry(max_attempts: int = 3, base_delay: float = 1.0):
    """异步指数退避重试装饰器，最多 max_attempts 次（含首次）。"""

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt < max_attempts - 1:
                        wait = base_delay * (2**attempt)
                        logger.warning(
                            f"[{func.__name__}] 第 {attempt + 1} 次失败，"
                            f"{wait:.1f}s 后重试: {e}"
                        )
                        await asyncio.sleep(wait)
            raise last_error  # type: ignore[misc]

        return wrapper  # type: ignore[return-value]

    return decorator
