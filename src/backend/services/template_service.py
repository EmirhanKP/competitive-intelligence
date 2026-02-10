"""Template rendering service — Jinja2 for email HTML templates."""

from datetime import date, datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from models.enums import SignalPriority

_TEMPLATE_DIR = Path(__file__).parent.parent / "templates" / "email"

_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=select_autoescape(["html"]),
)


def render_red_alert(
    signals: list[dict],
    alert_date: date | None = None,
) -> str:
    """Render red alert email HTML from signal data."""
    template = _env.get_template("red_alert.html")
    return template.render(
        signals=signals,
        count=len(signals),
        date=(alert_date or date.today()).strftime("%d.%m.%Y"),
    )


def render_weekly_summary(
    report_data: dict,
    week_number: int,
    year: int,
) -> str:
    """Render weekly summary email HTML from report data."""
    template = _env.get_template("weekly_summary.html")
    return template.render(
        report=report_data,
        week=week_number,
        year=year,
    )
