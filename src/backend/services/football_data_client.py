import logging
import os
from datetime import UTC, date, datetime, timedelta
from typing import Final

import httpx
from pydantic import ValidationError

from common.config import config as app_config
from src.backend.schemas.football_data import FootballDataMatchesResponse

logger = logging.getLogger(__name__)


class FootballDataAPIError(RuntimeError):
    pass


class ExternalAPITokenNotConfigured(RuntimeError):
    pass


class FootballDataClient:
    BASE_URL: Final[str] = "https://api.football-data.org/v4"
    WINDOW_DAYS: Final[int] = 10

    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = 20.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.token = token or app_config.EXTERNAL_API_TOKEN
        if not self.token:
            logger.error("FOOTBALL_DATA_TOKEN is not configured")
            raise ExternalAPITokenNotConfigured("FOOTBALL_DATA_TOKEN is not configured")

        self.base_url = (
            base_url or os.getenv("FOOTBALL_DATA_BASE_URL") or self.BASE_URL
        ).rstrip("/")
        self.timeout = timeout
        self._http_client = http_client

    @classmethod
    def get_date_range(cls, today: date | None = None) -> tuple[date, date]:
        start_date = today or datetime.now(UTC).date()
        end_date = start_date + timedelta(days=cls.WINDOW_DAYS - 1)
        return start_date, end_date

    async def fetch_matches(
        self,
        *,
        today: date | None = None,
    ) -> FootballDataMatchesResponse:
        date_from, date_to = self.get_date_range(today)
        params = {
            "dateFrom": date_from.isoformat(),
            "dateTo": date_to.isoformat(),
        }
        headers = {"X-Auth-Token": self.token}
        url = f"{self.base_url}/matches"
        logger.info(
            "Fetching external matches: date_from=%s date_to=%s",
            date_from,
            date_to,
        )
        try:
            if self._http_client is not None:
                response = await self._http_client.get(
                    url, params=params, headers=headers
                )
            else:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            logger.debug(
                "Football API response: status=%s",
                response.status_code,
            )
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(
                "Football API HTTP error: status=%s",
                exc.response.status_code,
            )

            raise FootballDataAPIError(
                f"football-data.org returned HTTP {exc.response.status_code}"
            ) from exc

        except httpx.RequestError as exc:
            logger.error(
                "Football API connection error: %s",
                type(exc).__name__,
            )

            raise FootballDataAPIError(
                f"Could not connect to football-data.org: {exc}"
            ) from exc

        except ValueError as exc:
            logger.error("Football API returned invalid JSON")

            raise FootballDataAPIError(
                "football-data.org returned invalid JSON"
            ) from exc

        try:
            result = FootballDataMatchesResponse.model_validate(payload)
        except ValidationError as exc:
            logger.error(
                "Football API response validation failed: errors=%s",
                exc.error_count(),
            )
            raise FootballDataAPIError(
                "football-data.org response does not match the expected schema"
            ) from exc

        logger.info(
            "External matches received successfully: count=%s",
            len(result.matches),
        )
        return result
