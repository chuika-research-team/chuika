import os
from datetime import date, datetime, timedelta, timezone
from typing import Final

import httpx
from pydantic import ValidationError

from src.backend.schemas.football_data import FootballDataMatchesResponse


class FootballDataAPIError(RuntimeError):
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
        self.token = token or os.getenv("FOOTBALL_DATA_TOKEN")
        if not self.token:
            raise ValueError("FOOTBALL_DATA_TOKEN is not configured")

        self.base_url = (
            base_url or os.getenv("FOOTBALL_DATA_BASE_URL") or self.BASE_URL
        ).rstrip("/")
        self.timeout = timeout
        self._http_client = http_client

    @classmethod
    def get_date_range(cls, today: date | None = None) -> tuple[date, date]:
        start_date = today or datetime.now(timezone.utc).date()
        end_date = start_date + timedelta(days=cls.WINDOW_DAYS - 1)
        return start_date, end_date

    async def fetch_matches(
        self, *, today: date | None = None
    ) -> FootballDataMatchesResponse:
        date_from, date_to = self.get_date_range(today)
        params = {
            "dateFrom": date_from.isoformat(),
            "dateTo": date_to.isoformat(),
        }
        headers = {"X-Auth-Token": self.token}
        url = f"{self.base_url}/matches"

        try:
            if self._http_client is not None:
                response = await self._http_client.get(
                    url, params=params, headers=headers
                )
            else:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            raise FootballDataAPIError(
                f"football-data.org returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.RequestError as exc:
            raise FootballDataAPIError(
                f"Could not connect to football-data.org: {exc}"
            ) from exc
        except ValueError as exc:
            raise FootballDataAPIError(
                "football-data.org returned invalid JSON"
            ) from exc

        try:
            return FootballDataMatchesResponse.model_validate(payload)
        except ValidationError as exc:
            raise FootballDataAPIError(
                "football-data.org response does not match the expected schema"
            ) from exc
