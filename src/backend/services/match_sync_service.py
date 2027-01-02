import logging
from datetime import UTC, date
from typing import ClassVar

from sqlalchemy.ext.asyncio import AsyncSession

from src.backend.crud.matches import MatchCRUD
from src.backend.services.football_data_client import FootballDataClient

logger = logging.getLogger(__name__)


class MatchSyncService:
    STATUS_MAP: ClassVar[dict[str, str]] = {
        "SCHEDULED": "SCHEDULED",
        "TIMED": "SCHEDULED",
        "IN_PLAY": "LIVE",
        "PAUSED": "LIVE",
        "FINISHED": "FINISHED",
        "AWARDED": "FINISHED",
        "CANCELLED": "CANCELLED",
        "POSTPONED": "SCHEDULED",
        "SUSPENDED": "LIVE",
    }

    def __init__(self, client: FootballDataClient) -> None:
        self.client = client

    async def sync_matches(
        self, session: AsyncSession, *, today: date | None = None
    ) -> int:
        """Получает, валидирует и сохраняет матчи; возвращает число записей."""

        logger.info("Starting matches synchronization: today=%s", today)

        try:
            response = await self.client.fetch_matches(today=today)
            logger.info("External matches loaded: count=%s", len(response.matches))
            records: list[dict[str, object]] = []
            for external_match in response.matches:
                full_time_score = external_match.score.full_time
                records.append(
                    {
                        "external_id": external_match.id,
                        "home_team": external_match.home_team.name,
                        "away_team": external_match.away_team.name,
                        "start_time": external_match.utc_date.astimezone(UTC),
                        "status": self.STATUS_MAP[external_match.status],
                        "home_score": (
                            full_time_score.home
                            if full_time_score is not None
                            else None
                        ),
                        "away_score": (
                            full_time_score.away
                            if full_time_score is not None
                            else None
                        ),
                    }
                )

            processed = await MatchCRUD(session).upsert_many(records)
        except Exception:
            logger.exception("Matches synchronization failed")
            raise

        logger.info(
            "Matches synchronization completed: processed=%s",
            processed,
        )
        return processed
