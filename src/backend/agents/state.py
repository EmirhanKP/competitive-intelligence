"""LangGraph agent state definitions."""

from typing import TypedDict

from models.enums import SignalPriority


class SignalCandidate(TypedDict, total=False):
    """Raw signal candidate extracted from search results."""

    title: str
    description: str
    summary: str
    category: str
    competitor_id: str
    competitor_name: str
    region: str
    source_urls: list[str]
    raw_content: str
    confidence_score: float


class ScoredSignal(TypedDict, total=False):
    """Signal after scoring with priority assignment."""

    title: str
    description: str
    summary: str
    category: str
    competitor_id: str
    competitor_name: str
    region: str
    source_urls: list[str]
    raw_content: str
    priority: str
    confidence_score: float
    embedding: list[float]
    is_duplicate: bool
    duplicate_of_id: str | None


class ProcessingLogEntry(TypedDict, total=False):
    """Single entry in the signal processing chain."""

    step: str
    agent: str
    timestamp: str
    details: str


class ScanState(TypedDict, total=False):
    """State flowing through the daily scan LangGraph pipeline."""

    # Input
    competitor_id: str
    competitor_name: str
    competitor_aliases: list[str]
    region: str

    # ScanAgent output
    search_queries: list[str]
    raw_results: list[dict]
    parsed_signals: list[SignalCandidate]

    # DedupAgent output
    deduplicated_signals: list[SignalCandidate]
    duplicate_pairs: list[dict]

    # ScoreAgent output
    scored_signals: list[ScoredSignal]

    # Tracking
    processing_log: list[ProcessingLogEntry]
    errors: list[str]

    # Metrics
    queries_used: int
    signals_found: int


class WeeklyReportState(TypedDict, total=False):
    """State for the weekly report generation pipeline."""

    week_number: int
    year: int
    signals: list[dict]

    # ReportAgent output
    executive_summary: list[str]
    competitor_stats: list[dict]
    notable_signals: list[dict]
    trending_categories: list[str]
    competitor_highlights: list[str]
    total_signals: int
    report_content: dict
    report_html: str

    # Tracking
    processing_log: list[ProcessingLogEntry]
    errors: list[str]
