from datetime import date
from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from pydantic import ValidationError
from src.backend.api.errors import APIError
from src.backend.schemas.matches import (
    ErrorResponse, MatchesQueryParams, MatchesResponse, PredictionResponse
)

router = APIRouter(prefix="/matches", tags=["Matches"])

def parse_query_params(
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    from_date: Annotated[date | None, Query(alias="from")] = None,
    until: date | None = None,
) -> MatchesQueryParams:
    try:
        return MatchesQueryParams.model_validate({
            "limit": limit, "offset": offset, "from": from_date, "until": until
        })
    except ValidationError as exc:
        raise APIError(400, "INVALID_DATE_RANGE",
                       "'from' must not be later than 'until'.") from exc

@router.get(
    "",
    response_model=MatchesResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Получить список ближайших футбольных матчей",
)
async def get_matches(params: Annotated[MatchesQueryParams, Depends(parse_query_params)]) -> MatchesResponse:
    return MatchesResponse(matches=[], total=0)

@router.get(
    "/{matchId}/prediction",
    response_model=PredictionResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Получить прогноз на конкретный матч",
)
async def get_match_prediction(matchId: UUID):
    raise APIError(404, "MATCH_NOT_FOUND", f"Match {matchId} was not found.")
