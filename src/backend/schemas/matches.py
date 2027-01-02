from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

MatchStatus = Literal["SCHEDULED", "LIVE", "FINISHED", "CANCELLED"]


class MatchesQueryParams(BaseModel):
    limit: int = Field(default=10, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    from_date: date | None = Field(default=None, alias="from")
    until: date | None = None

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.from_date and self.until and self.from_date > self.until:
            raise ValueError("'from' must not be later than 'until'")
        return self


class MatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    home_team: str = Field(serialization_alias="homeTeam")
    away_team: str = Field(serialization_alias="awayTeam")
    start_time: datetime = Field(serialization_alias="startTime")
    status: MatchStatus


class MatchesResponse(BaseModel):
    matches: list[MatchResponse]
    total: int = Field(ge=0)


class Probabilities(BaseModel):
    home_win: float = Field(ge=0, le=1, serialization_alias="homeWin")
    draw: float = Field(ge=0, le=1)
    away_win: float = Field(ge=0, le=1, serialization_alias="awayWin")


class PredictionResponse(BaseModel):
    match_id: UUID = Field(serialization_alias="matchId")
    probabilities: Probabilities
    confidence: float = Field(ge=0, le=1)
    comment: str
    unaccounted_sourses: list[str] = Field(serialization_alias="unaccountedSourses")


class ErrorResponse(BaseModel):
    code: str
    message: str
