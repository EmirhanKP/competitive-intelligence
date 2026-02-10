"""Development seed data script — populates DB with realistic test data.

Usage: python -m scripts.seed_dev_data
       make seed-dev

Creates:
- 8 competitors with aliases and regions
- 100 example signals (mixed priorities, categories, competitors, dates)
- 10 duplicate signals (archived, with duplicate_of_id links)
- 2 weekly reports
- 5 audit log entries
- System settings (stakeholders, scan config)
- 2 users (Admin + Viewer)
"""

import asyncio
import random
import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from config.logging_config import get_logger, setup_logging
from models.audit_log import AuditLogEntry
from models.competitor import Competitor, CompetitorProfile
from models.database import Base, async_session_factory, engine
from models.enums import (
    CATEGORY_DEFAULT_PRIORITY,
    AuditAction,
    Region,
    SignalCategory,
    SignalPriority,
    UserRole,
)
from models.settings import SystemSettings
from models.signal import Signal
from models.user import User
from models.weekly_report import WeeklyReport

logger = get_logger("seed")

# ── Competitor definitions ───────────────────────────────────────────────────

COMPETITORS = [
    {"name": "ZF", "aliases": ["Sachs", "ZF Friedrichshafen", "ZF Aftermarket"], "region": Region.EUROPE.value},
    {"name": "Tenneco", "aliases": ["Monroe", "Tenneco Inc", "DRiV"], "region": Region.NORTH_AMERICA.value},
    {"name": "KYB", "aliases": ["KYB Corporation", "Kayaba"], "region": Region.ASIA.value},
    {"name": "KW", "aliases": ["KW Automotive", "KW suspensions"], "region": Region.EUROPE.value},
    {"name": "FOX", "aliases": ["FOX Factory", "FOX Racing Shox"], "region": Region.NORTH_AMERICA.value},
    {"name": "KONI", "aliases": ["KONI BV", "KONI Shock Absorbers"], "region": Region.EUROPE.value},
    {"name": "XGM", "aliases": ["XGM Automotive"], "region": Region.ASIA.value},
    {"name": "GOLD", "aliases": ["GOLD Shock Absorbers"], "region": Region.ASIA.value},
]

# ── Signal titles and descriptions per category ─────────────────────────────

SIGNAL_TEMPLATES = {
    SignalCategory.M_AND_A: [
        ("ZF evaluates acquisition of {comp} aftermarket division", "Sources indicate {comp} may sell its aftermarket segment. ZF is reportedly among the bidders."),
        ("{comp} announces merger with regional distributor", "{comp} has signed an agreement to merge with a major parts distributor in {region}."),
    ],
    SignalCategory.RESTRUCTURING: [
        ("{comp} announces major restructuring program", "{comp} plans to consolidate three European facilities into one mega-plant by 2027."),
        ("{comp} cuts 500 jobs in aftermarket division", "Restructuring at {comp} targets cost reduction of 15% in the aftermarket business unit."),
    ],
    SignalCategory.TECH_TRENDS: [
        ("{comp} invests in AI-powered quality control", "{comp} deploying machine learning for real-time defect detection in shock absorber production."),
        ("{comp} launches smart suspension technology", "New sensor-equipped dampers from {comp} enable real-time ride adjustment via smartphone."),
    ],
    SignalCategory.REGIONAL_STRATEGIES: [
        ("{comp} expands into Southeast Asian market", "{comp} opening new distribution center in Vietnam to serve the growing ASEAN aftermarket."),
        ("{comp} strengthens European distribution network", "New warehouse in Poland gives {comp} same-day delivery capability across Central Europe."),
    ],
    SignalCategory.JOINT_VENTURES: [
        ("{comp} and local partner form JV in India", "{comp} establishes 50:50 joint venture for aftermarket parts manufacturing in Gujarat."),
        ("{comp} enters joint venture for EV suspension", "Partnership between {comp} and a battery tech firm targets electric vehicle aftermarket."),
    ],
    SignalCategory.FACTORY_CONSTRUCTION: [
        ("{comp} breaks ground on new factory in Mexico", "New $200M manufacturing facility will produce 5M shock absorbers annually starting 2026."),
        ("{comp} expands production capacity in China", "Third production line at {comp}'s Suzhou plant to double output by Q3 2026."),
    ],
    SignalCategory.TECH_PARTNERSHIPS: [
        ("{comp} partners with sensor startup for connected parts", "IoT-enabled aftermarket parts will transmit wear data to workshops in real time."),
        ("{comp} signs R&D agreement with university", "Five-year research collaboration on advanced damping materials with {region} technical university."),
    ],
    SignalCategory.COMPANY_VISION: [
        ("{comp} CEO outlines 2030 aftermarket strategy", "CEO presents vision: 50% revenue from digital services and connected aftermarket by 2030."),
        ("{comp} publishes sustainability roadmap", "Target: carbon-neutral production by 2028, 100% recyclable packaging by 2026."),
    ],
    SignalCategory.DIVESTITURES: [
        ("{comp} sells non-core hydraulic division", "Divestiture of hydraulic components business for €180M to focus on core aftermarket."),
        ("{comp} exits heavy truck aftermarket segment", "Strategic retreat from commercial vehicle aftermarket to concentrate on passenger car segment."),
    ],
    SignalCategory.MARKET_SEGMENTATION: [
        ("{comp} launches premium aftermarket brand", "New premium sub-brand targets luxury vehicle segment with OE-quality replacement parts."),
        ("{comp} introduces economy line for emerging markets", "Budget-friendly product line aims to capture price-sensitive markets in Asia and Africa."),
    ],
    SignalCategory.SPECIFIC_INNOVATIONS: [
        ("{comp} patents self-adjusting shock absorber", "New patent covers electromagnetic self-leveling technology for passenger vehicles."),
        ("{comp} develops recyclable damper technology", "First fully recyclable shock absorber body made from single-material thermoplastic."),
    ],
    SignalCategory.WAREHOUSE_LOGISTICS: [
        ("{comp} implements automated warehouse system", "Robotic picking system reduces order processing time by 60% at main distribution center."),
        ("{comp} opens regional fulfillment hub", "New logistics center in {region} promises next-day delivery for 95% of customers."),
    ],
    SignalCategory.REVENUE_GROWTH: [
        ("{comp} reports 12% aftermarket revenue growth", "Q3 results show strong aftermarket performance driven by aging vehicle fleet in {region}."),
        ("{comp} aftermarket sales exceed €1B milestone", "Annual aftermarket revenue crosses billion-euro mark for the first time in company history."),
    ],
    SignalCategory.PROFITABILITY: [
        ("{comp} aftermarket margins improve to 18%", "Cost optimization and premium product mix drive margin expansion in aftermarket segment."),
        ("{comp} reports declining profitability in parts business", "Raw material costs and logistics expenses pressure aftermarket profit margins."),
    ],
    SignalCategory.PRICING: [
        ("{comp} announces 8% price increase for 2026", "Rising material costs force {comp} to raise aftermarket parts prices effective January 2026."),
        ("{comp} launches aggressive pricing campaign", "Competitive pricing initiative targets market share gain in the mid-range segment."),
    ],
    SignalCategory.BRAND_MANAGEMENT: [
        ("{comp} rebrands aftermarket business unit", "Complete brand refresh includes new logo, packaging, and digital presence."),
        ("{comp} launches marketing campaign for workshops", "B2B campaign targets independent workshops with training and loyalty program."),
    ],
    SignalCategory.TALENT_POACHING: [
        ("{comp} hires VP Engineering from competitor", "Senior engineer with 15 years at thyssenkrupp joins {comp}'s R&D leadership team."),
        ("{comp} recruits key aftermarket sales team", "Five senior sales managers from rival firms join {comp}'s aftermarket division."),
    ],
    SignalCategory.MANAGEMENT_CHANGES: [
        ("{comp} appoints new Head of Aftermarket", "Former McKinsey partner takes over aftermarket division leadership at {comp}."),
        ("{comp} CEO steps down amid restructuring", "Board announces CEO departure effective immediately, interim leadership installed."),
    ],
    SignalCategory.DIGITAL_SERVICES: [
        ("{comp} launches online parts catalog with AI search", "New digital platform uses AI to match vehicle VIN to compatible replacement parts."),
        ("{comp} introduces predictive maintenance service", "Subscription-based service alerts workshops when vehicle components need replacement."),
    ],
    SignalCategory.PRODUCT_PORTFOLIO: [
        ("{comp} expands shock absorber range by 200 SKUs", "New additions cover 95% of European passenger car parc from 2015 onwards."),
        ("{comp} adds coilover kits to aftermarket lineup", "Performance-oriented product expansion targets enthusiast and tuning market."),
    ],
    SignalCategory.PRODUCTION_STRATEGY: [
        ("{comp} shifts to modular production platform", "New manufacturing approach allows flexible switching between product lines on same equipment."),
        ("{comp} nearshores production to Eastern Europe", "Moving select production lines from Asia to Romania to reduce lead times for European market."),
    ],
    SignalCategory.OE_AFTERMARKET_INFLUENCE: [
        ("{comp} wins OE contract with major automaker", "New OE supply agreement with Volkswagen Group strengthens aftermarket credibility."),
        ("{comp} leverages OE technology for aftermarket", "Advanced damping technology developed for OE now available in aftermarket product range."),
    ],
    SignalCategory.STOCK_STATUS: [
        ("{comp} stock surges 15% on earnings beat", "Share price jumps after Q3 earnings significantly exceed analyst expectations."),
        ("{comp} faces investor pressure for restructuring", "Activist investor pushes for aftermarket division spin-off to unlock shareholder value."),
    ],
    SignalCategory.INVESTOR_INFLUENCE: [
        ("Private equity firm increases stake in {comp}", "PE fund acquires additional 8% stake, now holding 22% of {comp} shares."),
        ("{comp} explores IPO for aftermarket business", "Management considers public listing of aftermarket division to fund expansion."),
    ],
}

REGIONS = [Region.EUROPE.value, Region.NORTH_AMERICA.value, Region.ASIA.value]
SOURCES_DOMAINS = [
    "reuters.com", "bloomberg.com", "automobilwoche.de",
    "aftermarketbusiness.com", "tirebusiness.com", "autonews.com",
    "ft.com", "handelsblatt.com",
]


def _random_source_urls(count: int = 3) -> list[str]:
    """Generate random but realistic-looking source URLs."""
    urls = []
    for _ in range(count):
        domain = random.choice(SOURCES_DOMAINS)
        slug = f"article-{random.randint(10000, 99999)}"
        urls.append(f"https://www.{domain}/automotive/aftermarket/{slug}")
    return urls


def _random_date(days_back: int = 30) -> datetime:
    """Generate a random datetime within the last N days."""
    offset = random.randint(0, days_back)
    return datetime.now(timezone.utc) - timedelta(days=offset, hours=random.randint(0, 23))


async def seed_data() -> None:
    """Main seed function — populates all tables with dev data."""
    logger.info("Starting database seed...")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as db:
        # ── Users ────────────────────────────────────────────────────────
        admin = User(
            entra_id="admin-dev-001",
            email="emirhan.kavakpinar@thyssenkrupp-automotive.com",
            display_name="Emirhan Kavakpinar",
            role=UserRole.ADMIN,
            is_active=True,
        )
        viewer = User(
            entra_id="viewer-dev-001",
            email="test.viewer@thyssenkrupp-automotive.com",
            display_name="Test Viewer",
            role=UserRole.VIEWER,
            is_active=True,
        )
        db.add_all([admin, viewer])
        await db.flush()
        logger.info("Created 2 users.")

        # ── Competitors ──────────────────────────────────────────────────
        competitor_objs: list[Competitor] = []
        for comp_data in COMPETITORS:
            comp = Competitor(
                name=comp_data["name"],
                aliases=comp_data["aliases"],
                region=comp_data["region"],
                is_active=True,
            )
            db.add(comp)
            competitor_objs.append(comp)

        await db.flush()
        logger.info("Created %d competitors.", len(competitor_objs))

        # ── Signals (100 total) ──────────────────────────────────────────
        all_categories = list(SignalCategory)
        all_signals: list[Signal] = []
        priority_distribution = (
            [SignalPriority.RED] * 40
            + [SignalPriority.YELLOW] * 35
            + [SignalPriority.GREEN] * 25
        )

        for i in range(100):
            comp = random.choice(competitor_objs)
            category = all_categories[i % len(all_categories)]
            priority = priority_distribution[i % len(priority_distribution)]
            region = random.choice(REGIONS)

            templates = SIGNAL_TEMPLATES.get(category, [])
            if templates:
                tmpl = random.choice(templates)
                title = tmpl[0].format(comp=comp.name, region=region)
                description = tmpl[1].format(comp=comp.name, region=region)
            else:
                title = f"{comp.name} signal in {category.value}"
                description = f"Development related to {category.value} for {comp.name} in {region}."

            confidence = round(random.uniform(0.65, 0.98), 2)
            created = _random_date(days_back=30)

            signal = Signal(
                title=title,
                description=description,
                summary=description[:120] + "..." if len(description) > 120 else description,
                category=category,
                priority=priority,
                competitor_id=comp.id,
                region=region,
                source_urls=_random_source_urls(random.randint(2, 4)),
                raw_content=f"Raw content for signal #{i + 1}",
                confidence_score=confidence,
                is_duplicate=False,
                is_archived=False,
                created_by_agent="seed_script",
                processing_chain=[
                    {"step": "scan", "agent": "ScanAgent", "timestamp": created.isoformat()},
                    {"step": "dedup", "agent": "DedupAgent", "timestamp": created.isoformat()},
                    {"step": "score", "agent": "ScoreAgent", "timestamp": created.isoformat()},
                ],
                created_at=created,
            )
            db.add(signal)
            all_signals.append(signal)

        await db.flush()
        logger.info("Created 100 signals.")

        # ── Duplicate signals (10) ───────────────────────────────────────
        for i in range(10):
            original = all_signals[i * 9]  # Pick spread-out originals
            dup = Signal(
                title=f"[DUPLICATE] {original.title}",
                description=original.description,
                summary=original.summary,
                category=original.category,
                priority=original.priority,
                competitor_id=original.competitor_id,
                region=original.region,
                source_urls=original.source_urls,
                is_duplicate=True,
                duplicate_of_id=original.id,
                is_archived=True,
                created_by_agent="dedup_agent",
                processing_chain=[
                    {"step": "scan", "agent": "ScanAgent"},
                    {"step": "dedup", "agent": "DedupAgent", "result": "duplicate_detected"},
                ],
                confidence_score=random.uniform(0.86, 0.97),
                created_at=_random_date(days_back=14),
            )
            db.add(dup)

        await db.flush()
        logger.info("Created 10 duplicate signals.")

        # ── Weekly Reports (2) ───────────────────────────────────────────
        today = date.today()
        iso = today.isocalendar()

        for offset in range(2):
            wk = iso[1] - offset
            yr = iso[0]
            report = WeeklyReport(
                week_number=wk,
                year=yr,
                content={
                    "executive_summary": [
                        "ZF announced a major restructuring affecting aftermarket operations.",
                        "Tenneco reported strong Q3 results with 12% aftermarket growth.",
                        "KYB expands into Southeast Asian market with new distribution center.",
                    ],
                    "competitor_stats": [
                        {"name": "ZF", "red": 5, "yellow": 3, "green": 2, "total": 10},
                        {"name": "Tenneco", "red": 3, "yellow": 4, "green": 3, "total": 10},
                        {"name": "KYB", "red": 2, "yellow": 3, "green": 2, "total": 7},
                    ],
                    "total_signals": 45,
                    "red_count": 18, "yellow_count": 16, "green_count": 11,
                    "trending_categories": ["TECH_TRENDS", "RESTRUCTURING", "REGIONAL_STRATEGIES"],
                    "competitor_highlights": [
                        "ZF: Major restructuring and technology investment push.",
                        "Tenneco: Strong financial performance and market expansion.",
                    ],
                },
                email_sent=offset == 1,
                sent_at=datetime.now(timezone.utc) - timedelta(days=7) if offset == 1 else None,
            )
            db.add(report)

        await db.flush()
        logger.info("Created 2 weekly reports.")

        # ── Audit Log Entries (5) ────────────────────────────────────────
        actions = [
            (AuditAction.EDIT_SIGNAL, "signal", "Changed priority from YELLOW to RED"),
            (AuditAction.CHANGE_PRIORITY, "signal", "Admin upgraded priority after review"),
            (AuditAction.RESTORE_DUPLICATE, "signal", "Restored incorrectly flagged duplicate"),
            (AuditAction.UPDATE_SETTINGS, "settings", "Updated email stakeholder list"),
            (AuditAction.EDIT_SIGNAL, "signal", "Corrected signal category assignment"),
        ]
        for i, (action, entity_type, detail) in enumerate(actions):
            entity_id = str(all_signals[i].id) if entity_type == "signal" else "email_stakeholders"
            entry = AuditLogEntry(
                user_id=admin.id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                old_value={"note": "previous value"},
                new_value={"note": detail},
                timestamp=_random_date(days_back=14),
            )
            db.add(entry)

        await db.flush()
        logger.info("Created 5 audit log entries.")

        # ── System Settings ──────────────────────────────────────────────
        settings_data = [
            (
                "email_stakeholders",
                ["emirhan.kavakpinar@thyssenkrupp-automotive.com", "test.viewer@thyssenkrupp-automotive.com"],
            ),
            (
                "scan_config",
                {
                    "brave_max_queries_per_day": 500,
                    "brave_max_queries_per_scan_run": 5,
                    "brave_requests_per_second": 5,
                    "brave_retry_max_attempts": 3,
                },
            ),
            (
                "scoring_weights",
                {
                    "category_default_weight": 0.7,
                    "llm_contextual_weight": 0.2,
                    "admin_feedback_weight": 0.1,
                },
            ),
        ]
        for key, value in settings_data:
            setting = SystemSettings(
                key=key,
                value=value,
                updated_by=admin.id,
            )
            db.add(setting)

        await db.commit()
        logger.info("Created system settings.")

    logger.info("=== Seed data complete! ===")


if __name__ == "__main__":
    setup_logging()
    asyncio.run(seed_data())
