"""Signal ORM model — the core entity of CI-MAS."""

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.database import Base
from models.enums import Region, SignalCategory, SignalPriority


class Signal(Base):
    """
    A competitive intelligence signal.

    Source URLs are IMMUTABLE — they must never be changed after creation.
    The processing_chain tracks every step for signal-chain traceability.
    The embedding column stores pgvector embeddings for dedup similarity search.
    """

    __tablename__ = "signals"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[SignalCategory] = mapped_column(
        Enum(SignalCategory, name="signal_category"), nullable=False
    )
    priority: Mapped[SignalPriority] = mapped_column(
        Enum(SignalPriority, name="signal_priority"), nullable=False
    )
    competitor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False
    )
    region: Mapped[Region] = mapped_column(
        Enum(Region, name="region"), nullable=False
    )

    # IMMUTABLE — source URLs must never be changed
    source_urls: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)

    raw_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Duplicate handling
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("signals.id"), nullable=True
    )
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)

    # Signal-chain tracking — every processing step logged
    processing_chain: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)

    # pgvector embedding for dedup similarity search (1536 dimensions)
    embedding = mapped_column(Vector(1536), nullable=True)

    # Metadata
    created_by_agent: Mapped[str] = mapped_column(String(100), nullable=False, default="manual")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    competitor = relationship("Competitor", back_populates="signals")
    duplicate_of = relationship("Signal", remote_side="Signal.id", uselist=False)
