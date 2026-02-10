# Competitor Profiles

## Overview

Each monitored competitor has a **living profile** that organizes all collected signals by category. Profiles are not static documents -- they are dynamically generated views of the signal database, continuously enriched as new signals arrive from the daily scan pipeline.

A competitor profile answers the question: *"What do we know about this competitor across all 24 intelligence categories?"*

---

## Profile Structure

A competitor profile consists of:

1. **Competitor metadata** (name, slug, aliases, active status)
2. **Category breakdown** -- for each of the 24 categories, a list of signals associated with that competitor and category
3. **Aggregate statistics** (total signals, count by priority)

### Data Model

```
Competitor
├── id: UUID
├── name: string          (e.g., "ZF Group")
├── slug: string          (e.g., "zf")
├── aliases: string[]     (e.g., ["Sachs", "ZF Aftermarket"])
├── is_active: boolean
│
└── Profile (dynamic, generated from signals table)
    ├── M_AND_A
    │   ├── signal_count: int
    │   ├── priority: RED (category default)
    │   └── signals: Signal[] (sorted by created_at DESC)
    ├── STOCK_STATUS
    │   ├── signal_count: int
    │   ├── priority: RED
    │   └── signals: Signal[]
    ├── ... (all 24 categories)
    └── OE_AFTERMARKET_INFLUENCE
        ├── signal_count: int
        ├── priority: GREEN
        └── signals: Signal[]
```

### API Response

The profile is served via `GET /api/competitors/{slug}` and returns signals grouped by category. See [api-spec.md](./api-spec.md) for the full response schema.

---

## Profile Update Logic

Profiles are **not stored as separate entities** in the database. They are dynamically assembled from the `signals` table using the following query pattern:

```sql
-- Get all active (non-archived, non-duplicate) signals for a competitor, grouped by category
SELECT
    category,
    COUNT(*) as signal_count,
    json_agg(
        json_build_object(
            'id', id,
            'title', title,
            'summary', summary,
            'priority', priority,
            'confidence_score', confidence_score,
            'source_urls', source_urls,
            'created_at', created_at
        ) ORDER BY created_at DESC
    ) as signals
FROM signals
WHERE competitor = :competitor_slug
  AND is_archived = false
  AND is_duplicate = false
GROUP BY category
ORDER BY category;
```

### When Profiles Change

A competitor's profile updates automatically when:

| Event | Effect on Profile |
|---|---|
| Daily scan detects new signal | New signal appears under its category |
| Admin changes signal category | Signal moves from old category to new category |
| Admin changes signal priority | Signal priority updated within its category |
| Signal marked as duplicate | Signal removed from profile (still in duplicate archive) |
| Duplicate restored | Signal re-appears in profile |
| Signal deleted by Admin | Signal permanently removed from profile |

### Consistency Guarantee

Since profiles are derived views (not cached), they are always consistent with the current state of the signals table. There is no cache invalidation needed. Every API call to `GET /api/competitors/{slug}` returns the latest data.

---

## Monitored Competitors

### 1. ZF Group

| Field | Value |
|---|---|
| **Name** | ZF Group |
| **Slug** | `zf` |
| **Aliases** | Sachs, ZF Aftermarket, ZF Friedrichshafen, ZF TRW |
| **Headquarters** | Friedrichshafen, Germany |
| **Aftermarket Brands** | Sachs, Lemfoerder, Boge, TRW |
| **Focus Areas** | Shock absorbers, suspension, drivetrain, steering, braking |
| **Key Regions** | Europe (dominant), North America, Asia (growing) |
| **Scan Keywords** | "ZF aftermarket", "Sachs shock absorber", "ZF Friedrichshafen aftermarket", "ZF automotive aftermarket" |

### 2. Tenneco

| Field | Value |
|---|---|
| **Name** | Tenneco Inc. |
| **Slug** | `tenneco` |
| **Aliases** | Monroe, Tenneco Automotive, DRiV |
| **Headquarters** | Lake Forest, Illinois, USA |
| **Aftermarket Brands** | Monroe, Walker, Clevite, Moog, Fel-Pro |
| **Focus Areas** | Shock absorbers, ride control, exhaust, engine components |
| **Key Regions** | North America (dominant), Europe, Asia |
| **Scan Keywords** | "Tenneco aftermarket", "Monroe shock absorber", "DRiV aftermarket", "Tenneco ride control" |

### 3. KYB Corporation

| Field | Value |
|---|---|
| **Name** | KYB Corporation |
| **Slug** | `kyb` |
| **Aliases** | KYB, Kayaba |
| **Headquarters** | Tokyo, Japan |
| **Aftermarket Brands** | KYB |
| **Focus Areas** | Hydraulic shock absorbers, struts, suspension |
| **Key Regions** | Asia (dominant), Europe, North America |
| **Scan Keywords** | "KYB aftermarket", "KYB shock absorber", "Kayaba aftermarket", "KYB suspension" |

### 4. KW Automotive

| Field | Value |
|---|---|
| **Name** | KW Automotive GmbH |
| **Slug** | `kw` |
| **Aliases** | KW, KW Suspensions |
| **Headquarters** | Fichtenberg, Germany |
| **Aftermarket Brands** | KW, ST Suspensions |
| **Focus Areas** | Performance suspension, coilovers, adjustable dampers |
| **Key Regions** | Europe (dominant), North America |
| **Scan Keywords** | "KW automotive aftermarket", "KW coilover", "KW suspension", "ST suspensions" |

### 5. FOX Factory

| Field | Value |
|---|---|
| **Name** | FOX Factory Holding Corp. |
| **Slug** | `fox` |
| **Aliases** | FOX, Fox Shocks, FOX Racing Shox |
| **Headquarters** | Scotts Valley, California, USA |
| **Aftermarket Brands** | FOX, BDS Suspension, JKS Manufacturing, Zone Offroad |
| **Focus Areas** | High-performance suspension, off-road, powersports, aftermarket upgrades |
| **Key Regions** | North America (dominant), Europe |
| **Scan Keywords** | "FOX Factory aftermarket", "FOX shocks automotive", "BDS suspension aftermarket", "FOX off-road suspension" |

### 6. KONI

| Field | Value |
|---|---|
| **Name** | KONI (ITT Inc.) |
| **Slug** | `koni` |
| **Aliases** | KONI, KONI Shocks |
| **Headquarters** | Oud-Beijerland, Netherlands |
| **Aftermarket Brands** | KONI, KONI Sport, KONI Special Active |
| **Focus Areas** | Adjustable shock absorbers, performance dampers, bus/truck suspension |
| **Key Regions** | Europe (dominant), North America |
| **Scan Keywords** | "KONI aftermarket", "KONI shock absorber", "KONI adjustable damper", "KONI performance" |

### 7. XGM

| Field | Value |
|---|---|
| **Name** | XGM |
| **Slug** | `xgm` |
| **Aliases** | XGM |
| **Headquarters** | -- |
| **Aftermarket Brands** | XGM |
| **Focus Areas** | Aftermarket suspension components |
| **Key Regions** | Europe, Asia |
| **Scan Keywords** | "XGM aftermarket", "XGM suspension", "XGM shock absorber" |

### 8. GOLD

| Field | Value |
|---|---|
| **Name** | GOLD |
| **Slug** | `gold` |
| **Aliases** | GOLD |
| **Headquarters** | -- |
| **Aftermarket Brands** | GOLD |
| **Focus Areas** | Aftermarket parts and components |
| **Key Regions** | Europe, Asia |
| **Scan Keywords** | "GOLD aftermarket parts", "GOLD suspension", "GOLD automotive aftermarket" |

---

## Competitor Database Seeding

The `competitors` table is seeded during initial deployment:

```python
COMPETITORS_SEED = [
    {
        "name": "ZF Group",
        "slug": "zf",
        "aliases": ["Sachs", "ZF Aftermarket", "ZF Friedrichshafen", "ZF TRW"],
        "is_active": True,
    },
    {
        "name": "Tenneco",
        "slug": "tenneco",
        "aliases": ["Monroe", "Tenneco Automotive", "DRiV"],
        "is_active": True,
    },
    {
        "name": "KYB Corporation",
        "slug": "kyb",
        "aliases": ["KYB", "Kayaba"],
        "is_active": True,
    },
    {
        "name": "KW Automotive",
        "slug": "kw",
        "aliases": ["KW", "KW Suspensions", "ST Suspensions"],
        "is_active": True,
    },
    {
        "name": "FOX Factory",
        "slug": "fox",
        "aliases": ["FOX", "Fox Shocks", "FOX Racing Shox", "BDS Suspension"],
        "is_active": True,
    },
    {
        "name": "KONI",
        "slug": "koni",
        "aliases": ["KONI", "KONI Shocks"],
        "is_active": True,
    },
    {
        "name": "XGM",
        "slug": "xgm",
        "aliases": ["XGM"],
        "is_active": True,
    },
    {
        "name": "GOLD",
        "slug": "gold",
        "aliases": ["GOLD"],
        "is_active": True,
    },
]
```

---

## How the ScanAgent Uses Competitor Data

1. **Load active competitors** from the database.
2. **For each competitor**, use the `name` and `aliases` to construct search queries.
3. **For each region** (europe, north_america, asia), the ScanAgent appends regional keywords.
4. **Scan keywords** are combined with category-group keywords to form targeted queries.

### Query Construction Example

```
Competitor: ZF Group (aliases: Sachs, ZF Aftermarket)
Region: Europe
Category group: M&A, Joint Ventures, Divestitures

Generated queries:
- "ZF Group aftermarket acquisition merger 2026 Europe"
- "Sachs aftermarket M&A joint venture Europe"
- "ZF Aftermarket divestiture sale Europe 2026"
```

---

## Desktop App: Competitor Profile View

The WPF desktop app renders competitor profiles in a dedicated `CompetitorProfileView`:

- **Sidebar** lists all 8 competitors with signal count badges
- **Main area** shows the selected competitor's profile
- **Categories are grouped by priority** (RED first, then YELLOW, then GREEN)
- **Each category card** shows:
  - Category name and icon
  - Number of signals
  - Priority color indicator
  - Expandable list of latest signals (most recent 5, with "Show all" link)
- **Clicking a signal** opens the signal detail panel with full information including source URLs

See [desktop-ui.md](./desktop-ui.md) for UI specifications.
