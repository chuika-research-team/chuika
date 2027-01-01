from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ExternalTeam(BaseModel):
    """Минимальная типизированная часть объекта команды."""

    model_config = ConfigDict(extra="ignore")

    id: int | None = None
    name: str
    short_name: str | None = Field(default=None, alias="shortName")
    tla: str | None = None


class ExternalScorePart(BaseModel):
    model_config = ConfigDict(extra="ignore")

    home: int | None = None
    away: int | None = None


class ExternalScore(BaseModel):
    model_config = ConfigDict(extra="ignore")

    winner: str | None = None
    duration: str | None = None
    full_time: ExternalScorePart | None = Field(default=None, alias="fullTime")
    half_time: ExternalScorePart | None = Field(default=None, alias="halfTime")
    extra_time: ExternalScorePart | None = Field(default=None, alias="extraTime")
    penalties: ExternalScorePart | None = None


ExternalMatchStatus = Literal[
    "SCHEDULED",
    "TIMED",
    "IN_PLAY",
    "PAUSED",
    "FINISHED",
    "SUSPENDED",
    "POSTPONED",
    "CANCELLED",
    "AWARDED",
]


class ExternalMatch(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    utc_date: datetime = Field(alias="utcDate")
    status: ExternalMatchStatus
    home_team: ExternalTeam = Field(alias="homeTeam")
    away_team: ExternalTeam = Field(alias="awayTeam")
    score: ExternalScore


class FootballDataMatchesResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    filters: dict[str, Any] = Field(default_factory=dict)
    result_set: dict[str, Any] = Field(default_factory=dict, alias="resultSet")
    matches: list[ExternalMatch]
