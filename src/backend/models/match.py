from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.backend.database.base import Base


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (UniqueConstraint("external_id", name="uq_matches_external_id"),)

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    external_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)

    home_team: Mapped[str] = mapped_column(String(150), nullable=False)
    away_team: Mapped[str] = mapped_column(String(150), nullable=False)

    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="SCHEDULED", index=True
    )

    # Результаты остаются NULL, пока соответствующие данные неизвестны.
    home_score: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    away_score: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)

    prediction: Mapped["Prediction | None"] = relationship(
        back_populates="match", cascade="all, delete-orphan", uselist=False
    )
