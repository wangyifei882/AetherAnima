from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

import aiomysql

from ..storage.config import Settings

logger = logging.getLogger(__name__)

_pool: aiomysql.Pool | None = None


async def init_db(settings: Settings):
    global _pool
    _pool = await aiomysql.create_pool(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        db=settings.mysql_database,
        charset="utf8mb4",
        autocommit=True,
        minsize=2,
        maxsize=10,
    )
    logger.info(f"MySQL 连接池已建立: {settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}")


async def close_db():
    global _pool
    if _pool:
        _pool.close()
        await _pool.wait_closed()
        _pool = None
        logger.info("MySQL 连接池已关闭")


def get_pool() -> aiomysql.Pool:
    if _pool is None:
        raise RuntimeError("数据库未初始化，请先调用 init_db()")
    return _pool


@asynccontextmanager
async def get_conn() -> AsyncIterator[aiomysql.Connection]:
    pool = get_pool()
    async with pool.acquire() as conn:
        yield conn


@asynccontextmanager
async def get_cursor() -> AsyncIterator[aiomysql.DictCursor]:
    async with get_conn() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            yield cur
