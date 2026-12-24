from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import os

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.backend.database.base import Base


class Database:
    def __init__(self, url: str | None = None, *, echo: bool = False) -> None:
        self.url = url or os.getenv(
            "DATABASE_URL", "sqlite+aiosqlite:///./matches.db"
        )
        self.engine = create_async_engine(self.url, echo=echo)
        self.session_factory = async_sessionmaker(
            bind=self.engine, class_=AsyncSession, expire_on_commit=False
        )

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self.session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    async def create_tables(self) -> None:
        from src.backend.models import Match, Prediction  # noqa: F401

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def drop_tables(self) -> None:
        from app.models import Match, Prediction  # noqa: F401

        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)

    async def close(self) -> None:
        await self.engine.dispose()


database = Database()


async def get_session() -> AsyncIterator[AsyncSession]:
    async with database.session() as session:
        yield session
