from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.backend.models.prediction import Prediction


class PredictionCRUD:

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, **data: Any) -> Prediction:
        prediction = Prediction(**data)
        self.session.add(prediction)
        await self.session.commit()
        await self.session.refresh(prediction)
        return prediction

    async def get_by_id(self, prediction_id: UUID) -> Prediction | None:
        return await self.session.get(Prediction, prediction_id)

    async def get_by_match_id(self, match_id: UUID) -> Prediction | None:
        result = await self.session.execute(
            select(Prediction).where(Prediction.match_id == match_id)
        )
        return result.scalar_one_or_none()

