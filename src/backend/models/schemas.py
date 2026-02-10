"""Pydantic schemas for API request/response validation."""

from datetime import date, datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from models.enums import (
    AuditAction,
    Region,
    ScanRunStatus,
    SignalCategory,
    SignalPriority,
    UserRole,
)

T = TypeVar("T")


# ===== Pagination =====


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper."""

    items: list[T]
    total: int
    page: int
    per_page: int
    total_pages: int


# ===== Error =====


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str
    code: str | None = None


# ===== Signal Schemas =====


class ProcessingStepSchema(BaseModel):
    """Signal processing chain entry."""

    agent: str
    action: str
    timestamp: datetime
    details: str | None = None


class SignalResponse(BaseModel):
    """Signal read DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    summary: str
    category: SignalCategory
    priority: SignalPriority
    competitor_id: UUID
    region: Region
    source_urls: list[str]
    confidence_score: float
    is_duplicate: bool
    duplicate_of_id: UUID | None
    is_archived: bool
    created_by_agent: str
    processing_chain: list[ProcessingStepSchema]
    created_at: datetime
    updated_at: datetime


class SignalUpdate(BaseModel):
    """Signal update DTO — Admin only. source_urls is EXCLUDED (IMMUTABLE)."""

    title: str | None = None
    description: str | None = None
    summary: str | None = None
    category: SignalCategory | None = None
    priority: SignalPriority | None = None


class SignalCreate(BaseModel):
    """Signal creation DTO — used internally by agents."""

    title: str
    description: str
    summary: str = ""
    category: SignalCategory
    priority: SignalPriority
    competitor_id: UUID
    region: Region
    source_urls: list[str]
    raw_content: str | None = None
    confidence_score: float = 0.0
    created_by_agent: str = "scan_agent"


# ===== Competitor Schemas =====


class CompetitorResponse(BaseModel):
    """Competitor read DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    aliases: list[str]
    region: Region
    is_active: bool
    created_at: datetime


class CategorySummaryResponse(BaseModel):
    """Category summary within a competitor profile."""

    category: SignalCategory
    summary: str
    signal_count: int
    signals: list[SignalResponse]


class CompetitorProfileResponse(BaseModel):
    """Full competitor profile with categorized signals."""

    competitor_id: UUID
    competitor_name: str
    categories: list[CategorySummaryResponse]


# ===== Weekly Report Schemas =====


class WeeklyReportContentSchema(BaseModel):
    """Structured weekly report content."""

    executive_summary: str = ""
    total_signals: int = 0
    red_signals: int = 0
    yellow_signals: int = 0
    green_signals: int = 0
    key_trends: list[str] = Field(default_factory=list)
    notable_signals: list[SignalResponse] = Field(default_factory=list)


class WeeklyReportResponse(BaseModel):
    """Weekly report read DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    week_number: int
    year: int
    generated_at: datetime
    content: dict[str, Any]
    blob_url: str | None
    email_sent: bool
    sent_at: datetime | None


# ===== Audit Log Schemas =====


class AuditLogResponse(BaseModel):
    """Audit log entry read DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    action: AuditAction
    entity_type: str
    entity_id: UUID
    old_value: dict[str, Any] | None
    new_value: dict[str, Any] | None
    timestamp: datetime


# ===== Settings Schemas =====


class SettingsResponse(BaseModel):
    """Settings read DTO."""

    model_config = ConfigDict(from_attributes=True)

    key: str
    value: dict[str, Any]
    updated_at: datetime


class SettingsUpdate(BaseModel):
    """Settings update DTO — Admin only."""

    value: dict[str, Any]


# ===== User Schemas =====


class UserResponse(BaseModel):
    """User info DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    display_name: str
    role: UserRole
    is_active: bool
    last_login: datetime | None


# ===== Scan Run Schemas =====


class ScanRunResponse(BaseModel):
    """Scan run read DTO."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    competitor_id: UUID
    region: Region
    status: ScanRunStatus
    started_at: datetime | None
    completed_at: datetime | None
    signals_found: int
    queries_used: int
    error_message: str | None
    retry_count: int
    scan_date: date
