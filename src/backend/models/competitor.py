"""Competitor and CompetitorProfile ORM models."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.database import Base
from models.enums import Region, SignalCategory


class Competitor(Base):
    """A tracked competitor in the aftermarket."""

    __tablename__ = "competitors"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    aliases: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)
    region: Mapped[Region] = mapped_column(
        Enum(Region, name="region", create_type=False), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    signals = relationship("Signal", back_populates="competitor", lazy="selectin")
    profiles = relationship("CompetitorProfile", back_populates="competitor", lazy="selectin")


class CompetitorProfile(Base):
    """
    Per-competitor, per-category profile summary.
    Continuously updated with new signals.
    """

    __tablename__ = "competitor_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    competitor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("competitors.id"),
        nullable=False,
    )
    category: Mapped[SignalCategory] = mapped_column(
        Enum(SignalCategory, name="signal_category", create_type=False), nullable=False
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    signal_ids: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    competitor = relationship("Competitor", back_populates="profiles")
