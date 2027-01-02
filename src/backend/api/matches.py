import logging
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.backend.api.errors import APIError
from src.backend.crud.matches import MatchCRUD
from src.backend.crud.predictions import PredictionCRUD
from src.backend.database.session import get_session
from src.backend.schemas.matches import (
    ErrorResponse,
    MatchesQueryParams,
    MatchesResponse,
    PredictionResponse,
    Probabilities,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/matches", tags=["Matches"])


def parse_query_params(
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
    from_date: Annotated[date | None, Query(alias="from")] = None,
    until: date | None = None,
) -> MatchesQueryParams:
    try:
        return MatchesQueryParams.model_validate(
            {
                "limit": limit,
                "offset": offset,
                "from": from_date,
                "until": until,
            }
        )
    except ValidationError as exc:
        raise APIError(
            400,
            "INVALID_DATE_RANGE",
            "'from' must not be later than 'until'.",
        ) from exc


@router.get(
    "",
    response_model=MatchesResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Получить список ближайших футбольных матчей",
)
async def get_matches(
    params: Annotated[MatchesQueryParams, Depends(parse_query_params)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MatchesResponse:
    crud = MatchCRUD(session)
    matches, total = await crud.list(
        from_date=params.from_date,
        until=params.until,
        limit=params.limit,
        offset=params.offset,
    )
    logger.info(
        "Matches fetched: returned=%s total=%s",
        len(matches),
        total,
    )
    return MatchesResponse(matches=matches, total=total)


@router.get(
    "/{matchId}/prediction",
    response_model=PredictionResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Получить прогноз на конкретный матч",
)
async def get_match_prediction(
    matchId: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PredictionResponse:
    logger.info("Fetching prediction: match_id=%s", matchId)

    match_crud = MatchCRUD(session)
    match = await match_crud.get_by_id(matchId)
    if match is None:
        raise APIError(404, "MATCH_NOT_FOUND", f"Match {matchId} was not found.")

    prediction = await PredictionCRUD(session).get_by_match_id(matchId)
    if prediction is None:
        raise APIError(
            404,
            "PREDICTION_NOT_FOUND",
            f"Prediction for match {matchId} was not found.",
        )

    logger.info(
        "Prediction fetched successfully: match_id=%s",
        matchId,
    )

    return PredictionResponse(
        match_id=prediction.match_id,
        probabilities=Probabilities(
            home_win=prediction.home_win_probability,
            draw=prediction.draw_probability,
            away_win=prediction.away_win_probability,
        ),
        confidence=prediction.confidence,
        comment=prediction.comment,
        unaccounted_sourses=[],
    )
