from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.backend.database.base import Base


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1", name="ck_prediction_confidence"
        ),
        CheckConstraint(
            "home_win_probability >= 0 AND home_win_probability <= 1",
            name="ck_prediction_home_win",
        ),
        CheckConstraint(
            "draw_probability >= 0 AND draw_probability <= 1", name="ck_prediction_draw"
        ),
        CheckConstraint(
            "away_win_probability >= 0 AND away_win_probability <= 1",
            name="ck_prediction_away_win",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    match_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    confidence: Mapped[float] = mapped_column(nullable=False)
    home_win_probability: Mapped[float] = mapped_column(nullable=False)
    draw_probability: Mapped[float] = mapped_column(nullable=False)
    away_win_probability: Mapped[float] = mapped_column(nullable=False)
    comment: Mapped[str | None] = mapped_column(String(2000), nullable=True)

    match: Mapped["Match"] = relationship(back_populates="prediction")  # noqa
