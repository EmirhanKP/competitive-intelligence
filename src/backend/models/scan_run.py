"""Scan run ORM model — tracks daily scan execution per competitor/region."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.database import Base
from models.enums import Region, ScanRunStatus


class ScanRun(Base):
    """
    Tracks each competitor/region scan execution.
    Enables error recovery: failed runs are retried next day with priority.
    """

    __tablename__ = "scan_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    competitor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("competitors.id"), nullable=False
    )
    region: Mapped[Region] = mapped_column(
        Enum(Region, name="region", create_type=False), nullable=False
    )
    status: Mapped[ScanRunStatus] = mapped_column(
        Enum(ScanRunStatus, name="scan_run_status"), nullable=False, default=ScanRunStatus.PENDING
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    signals_found: Mapped[int] = mapped_column(Integer, default=0)
    queries_used: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    scan_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Relationships
    competitor = relationship("Competitor", lazy="selectin")
