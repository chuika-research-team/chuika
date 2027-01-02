import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from common.config import config as app_config

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, url: str | None = None, *, echo: bool = False) -> None:
        self.url = url or app_config.POSTGRES_URL
        self.engine = create_async_engine(self.url, echo=echo)
        self.session_factory = async_sessionmaker(
            bind=self.engine, class_=AsyncSession, expire_on_commit=False
        )
        logger.info("Database engine initialized")

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self.session_factory() as session:
            try:
                yield session
            except Exception:
                logger.exception("Database session failed. Rolling back transaction")
                await session.rollback()
                logger.info("Database transaction rolled back")
                raise

    async def close(self) -> None:
        logger.info("Disposing database engine")
        await self.engine.dispose()
        logger.info("Database engine disposed")


database = Database()


async def get_session() -> AsyncIterator[AsyncSession]:
    async with database.session() as session:
        yield session
