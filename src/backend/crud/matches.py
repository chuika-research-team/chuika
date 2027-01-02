import logging
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.backend.models.match import Match

logger = logging.getLogger(__name__)


class MatchCRUD:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, **data: Any) -> Match:
        match = Match(**data)
        self.session.add(match)
        await self.session.commit()
        await self.session.refresh(match)

        logger.info(
            "Match created: id=%s external_id=%s",
            match.id,
            match.external_id,
        )

        return match

    async def upsert_many(self, records: list[dict[str, Any]]) -> int:
        """Создаёт новые матчи и обновляет существующие по external_id.

        Все изменения фиксируются одной транзакцией. Повторная синхронизация
        не создаёт дубликаты матчей из внешнего источника.
        """
        if not records:
            logger.info("No matches to upsert")
            return 0

        logger.info(
            "Starting matches upsert: records=%s",
            len(records),
        )

        external_ids = {
            data["external_id"]
            for data in records
            if data.get("external_id") is not None
        }
        result = (
            await self.session.execute(
                select(Match).where(Match.external_id.in_(external_ids))
            )
            if external_ids
            else None
        )
        existing_by_external_id = (
            {match.external_id: match for match in result.scalars().all()}
            if result is not None
            else {}
        )

        processed = 0
        for data in records:
            external_id = data.get("external_id")
            if external_id is None:
                continue

            existing = existing_by_external_id.get(external_id)
            if existing is None:
                match = Match(**data)
                self.session.add(match)
                existing_by_external_id[external_id] = match
            else:
                for field, value in data.items():
                    if field not in {"id", "prediction"} and hasattr(Match, field):
                        setattr(existing, field, value)
            processed += 1

        await self.session.commit()
        logger.info(
            "Matches upsert completed: processed=%s",
            processed,
        )
        return processed

    async def get_by_id(self, match_id: UUID) -> Match | None:
        return await self.session.get(Match, match_id)

    async def get_by_external_id(self, external_id: int) -> Match | None:
        result = await self.session.execute(
            select(Match).where(Match.external_id == external_id)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        *,
        from_date: date | None = None,
        until: date | None = None,
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[Match], int]:
        first_day = from_date or datetime.now(UTC).date()
        start_at = datetime.combine(first_day, time.min, tzinfo=UTC)
        statement = select(Match).where(
            Match.start_time >= start_at,
            Match.status.notin_({"FINISHED", "CANCELLED"}),
        )

        if until is not None:
            end_exclusive = datetime.combine(
                until + timedelta(days=1), time.min, tzinfo=UTC
            )
            statement = statement.where(Match.start_time < end_exclusive)

        count_statement = select(func.count()).select_from(
            statement.order_by(None).subquery()
        )
        total = (await self.session.execute(count_statement)).scalar_one()

        statement = (
            statement.order_by(Match.start_time.asc()).offset(offset).limit(limit)
        )
        result = await self.session.execute(statement)
        matches = list(result.scalars().all())

        logger.info(
            "Matches selected from database: count=%s total=%s",
            len(matches),
            total,
        )

        return matches, total

    async def update(self, match_id: UUID, **changes: Any) -> Match | None:
        match = await self.get_by_id(match_id)
        if match is None:
            return None
        for field, value in changes.items():
            if hasattr(Match, field) and field not in {"id", "prediction"}:
                setattr(match, field, value)
        await self.session.commit()
        await self.session.refresh(match)
        logger.info(
            "Match updated: id=%s fields=%s",
            match_id,
            list(changes.keys()),
        )
        return match

    async def delete(self, match_id: UUID) -> bool:
        match = await self.get_by_id(match_id)
        if match is None:
            logger.warning(
                "Cannot delete match: id=%s not found",
                match_id,
            )
            return False

        await self.session.delete(match)
        await self.session.commit()
        logger.info(
            "Match deleted: id=%s",
            match_id,
        )
        return True
