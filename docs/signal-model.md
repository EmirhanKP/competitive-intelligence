# Signal Data Model

## Overview

A **Signal** is the core data entity in CI-MAS. It represents a single piece of competitive intelligence about an aftermarket competitor, extracted from web sources by AI agents, deduplicated, categorized, and prioritized.

Signals are immutable in their source data (URLs) and mutable only in their metadata (title, summary, category, priority) by Admin users. Every change is tracked in the audit log and the signal's processing chain.

---

## Signal Table Schema

### Table: `signals`

| Column | Type | Nullable | Default | Constraints | Description |
|---|---|---|---|---|---|
| `id` | `UUID` | No | `gen_random_uuid()` | PRIMARY KEY | Unique signal identifier |
| `title` | `VARCHAR(500)` | No | -- | NOT NULL | Signal headline/title |
| `summary` | `TEXT` | No | -- | NOT NULL | AI-generated summary of the intelligence |
| `description` | `TEXT` | Yes | `NULL` | -- | Extended description (optional, added by Admin) |
| `competitor` | `VARCHAR(50)` | No | -- | NOT NULL, FK to competitors.slug | Associated competitor |
| `region` | `VARCHAR(20)` | No | -- | NOT NULL, CHECK IN ('europe', 'north_america', 'asia') | Geographic region |
| `category` | `VARCHAR(50)` | No | -- | NOT NULL, CHECK IN (24 categories) | Signal category (see signal-categories.md) |
| `priority` | `VARCHAR(10)` | No | -- | NOT NULL, CHECK IN ('RED', 'YELLOW', 'GREEN') | Priority level |
| `source_urls` | `JSONB` | No | -- | NOT NULL, IMMUTABLE (enforced by trigger) | Array of source URLs. **Write-once, never modified.** |
| `source_titles` | `JSONB` | Yes | `NULL` | -- | Array of source page titles (parallel to source_urls) |
| `confidence_score` | `FLOAT` | No | -- | NOT NULL, CHECK >= 0.0 AND <= 1.0 | AI confidence in categorization/priority |
| `embedding` | `Vector(1536)` | Yes | `NULL` | -- | pgvector embedding for deduplication |
| `is_duplicate` | `BOOLEAN` | No | `false` | NOT NULL | Whether this signal is a duplicate |
| `duplicate_of_id` | `UUID` | Yes | `NULL` | FK to signals.id | ID of the original signal (if duplicate) |
| `is_archived` | `BOOLEAN` | No | `false` | NOT NULL | Soft-delete flag (duplicates are archived, not deleted) |
| `processing_chain` | `JSONB` | No | `'[]'` | NOT NULL | Ordered list of processing steps (see below) |
| `admin_notes` | `TEXT` | Yes | `NULL` | -- | Free-text notes added by Admin |
| `created_at` | `TIMESTAMPTZ` | No | `NOW()` | NOT NULL | When the signal was first detected |
| `updated_at` | `TIMESTAMPTZ` | No | `NOW()` | NOT NULL | Last modification timestamp |
| `created_by` | `VARCHAR(100)` | No | `'system'` | NOT NULL | Creator (system for automated, user email for manual) |
| `updated_by` | `VARCHAR(100)` | Yes | `NULL` | -- | Last editor (user email) |
| `scan_run_id` | `UUID` | Yes | `NULL` | FK to scan_runs.id | Associated scan run |

### Indexes

```sql
CREATE INDEX idx_signals_competitor ON signals(competitor);
CREATE INDEX idx_signals_priority ON signals(priority);
CREATE INDEX idx_signals_category ON signals(category);
CREATE INDEX idx_signals_region ON signals(region);
CREATE INDEX idx_signals_created_at ON signals(created_at DESC);
CREATE INDEX idx_signals_is_duplicate ON signals(is_duplicate);
CREATE INDEX idx_signals_is_archived ON signals(is_archived);
CREATE INDEX idx_signals_scan_run ON signals(scan_run_id);
CREATE INDEX idx_signals_duplicate_of ON signals(duplicate_of_id);

-- Composite index for common query pattern
CREATE INDEX idx_signals_active ON signals(is_archived, is_duplicate, created_at DESC);

-- pgvector index for similarity search
CREATE INDEX idx_signals_embedding ON signals USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

---

## Source URL Immutability

The `source_urls` field is **IMMUTABLE** after initial creation. This is a business-critical rule that ensures the evidence chain for every signal remains intact.

### Enforcement: Database Trigger

```sql
CREATE OR REPLACE FUNCTION prevent_source_urls_update()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.source_urls IS DISTINCT FROM NEW.source_urls THEN
        RAISE EXCEPTION 'source_urls is immutable and cannot be modified after creation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_signals_immutable_source_urls
    BEFORE UPDATE ON signals
    FOR EACH ROW
    EXECUTE FUNCTION prevent_source_urls_update();
```

### Enforcement: API Layer

The FastAPI PATCH endpoint for signals explicitly excludes `source_urls` from the update schema:

```python
class SignalUpdate(BaseModel):
    """Fields that Admins can modify. source_urls is intentionally excluded."""
    title: str | None = None
    summary: str | None = None
    description: str | None = None
    category: SignalCategory | None = None
    priority: SignalPriority | None = None
    admin_notes: str | None = None
    # source_urls is NOT here — it is immutable
```

---

## Signal-Chain Tracking

Every signal carries a `processing_chain` field (JSONB array) that records each step in its lifecycle. This provides full explainability and auditability.

### Format

```json
[
  {
    "step": "scan",
    "agent": "ScanAgent",
    "timestamp": "2026-02-10T06:15:32Z",
    "query": "ZF Sachs aftermarket europe M&A acquisition 2026",
    "search_provider": "brave",
    "result_count": 15,
    "urls_extracted": 3,
    "duration_ms": 2340
  },
  {
    "step": "dedup",
    "agent": "DedupAgent",
    "timestamp": "2026-02-10T06:15:35Z",
    "similar_signals": [
      {"id": "abc-123", "similarity": 0.72},
      {"id": "def-456", "similarity": 0.61}
    ],
    "max_similarity": 0.72,
    "is_duplicate": false,
    "threshold": 0.85,
    "duration_ms": 450
  },
  {
    "step": "score",
    "agent": "ScoreAgent",
    "timestamp": "2026-02-10T06:15:38Z",
    "category": "M_AND_A",
    "priority": "RED",
    "confidence_score": 0.92,
    "reasoning": "Signal describes a confirmed acquisition of aftermarket division",
    "admin_feedback_used": false,
    "duration_ms": 1200
  },
  {
    "step": "admin_edit",
    "user": "emirhan.kavakpinar@thyssenkrupp-automotive.com",
    "timestamp": "2026-02-10T09:30:00Z",
    "changes": {
      "priority": {"old": "RED", "new": "YELLOW"},
      "category": {"old": "M_AND_A", "new": "JOINT_VENTURES"}
    },
    "reason": "Reclassified: this is a joint venture, not a full acquisition"
  }
]
```

### Processing Steps

| Step | Agent/Actor | When | Key Fields |
|---|---|---|---|
| `scan` | ScanAgent | Signal first detected | query, result_count, urls_extracted |
| `dedup` | DedupAgent | After scan | similar_signals, max_similarity, is_duplicate |
| `score` | ScoreAgent | After dedup (for non-duplicates) | category, priority, confidence_score, reasoning |
| `admin_edit` | Admin user | When Admin modifies signal | changes (old/new), reason |
| `restore` | Admin user | When duplicate is restored | restored_from (duplicate_of_id) |
| `alert_sent` | AlertService | When Red signal email sent | recipients, email_id |

---

## Duplicate Handling

### Detection

Deduplication uses **pgvector cosine similarity** on signal embeddings:

```sql
-- Find signals similar to a new candidate
SELECT id, title, 1 - (embedding <=> :new_embedding) AS similarity
FROM signals
WHERE is_archived = false
  AND created_at > NOW() - INTERVAL '90 days'
ORDER BY embedding <=> :new_embedding
LIMIT 5;
```

### Threshold

- **Cosine similarity >= 0.85**: Signal is considered a duplicate
- **Cosine similarity 0.70 - 0.84**: Logged as "near-match" in processing chain but treated as unique
- **Cosine similarity < 0.70**: Clearly distinct

### Duplicate Lifecycle

```
New signal detected
     │
     ▼
Embedding generated (text-embedding model, 1536 dimensions)
     │
     ▼
Compare against existing signals (pgvector cosine similarity)
     │
     ├── similarity < 0.85 → Signal is UNIQUE → proceed to scoring
     │
     └── similarity >= 0.85 → Signal is DUPLICATE
              │
              ▼
         Mark as duplicate:
           - is_duplicate = true
           - duplicate_of_id = {original signal ID}
           - is_archived = true
           - processing_chain entry added
              │
              ▼
         Signal visible in Duplicate Archive view
              │
              ├── Admin restores → is_duplicate = false, is_archived = false
              │                     duplicate_of_id preserved for history
              │                     processing_chain entry: "restore"
              │
              └── Admin deletes → Hard delete (Admin governance only)
                                   Audit log entry created
```

### Key Rules

1. **Duplicates are archived, never auto-deleted.** Only Admins can permanently delete via governance action.
2. **The `duplicate_of_id` always points to the older (original) signal.**
3. **Restored duplicates retain their `duplicate_of_id`** for historical reference but have `is_duplicate = false`.
4. **Dedup comparison window is 90 days** to balance accuracy and performance.

---

## Embedding Details

| Property | Value |
|---|---|
| Model | Azure AI Foundry text-embedding model |
| Dimensions | 1536 |
| Input | Concatenation of `title + " " + summary` |
| Index type | IVFFlat (pgvector) |
| Distance metric | Cosine distance (`<=>` operator) |
| Lists (IVFFlat) | 100 (tuned for ~50k signals) |
| Similarity threshold | 0.85 for dedup |

---

## Related Tables

### Table: `competitors`

| Column | Type | Description |
|---|---|---|
| `id` | `UUID` | PRIMARY KEY |
| `name` | `VARCHAR(100)` | Full company name (e.g., "ZF Group") |
| `slug` | `VARCHAR(50)` | URL-safe identifier (e.g., "zf") |
| `aliases` | `JSONB` | Alternative names (e.g., ["Sachs", "ZF Aftermarket"]) |
| `is_active` | `BOOLEAN` | Whether competitor is actively monitored |
| `created_at` | `TIMESTAMPTZ` | Record creation timestamp |

### Table: `audit_log`

| Column | Type | Description |
|---|---|---|
| `id` | `UUID` | PRIMARY KEY |
| `user_email` | `VARCHAR(255)` | User who performed the action |
| `action` | `VARCHAR(50)` | Action type (signal_edit, setting_change, duplicate_restore, etc.) |
| `entity_type` | `VARCHAR(50)` | Affected entity (signal, setting, competitor) |
| `entity_id` | `UUID` | ID of affected entity |
| `before_state` | `JSONB` | State before change |
| `after_state` | `JSONB` | State after change |
| `timestamp` | `TIMESTAMPTZ` | When the action occurred |
| `ip_address` | `VARCHAR(45)` | Client IP (from API gateway) |

### Table: `scan_runs`

| Column | Type | Description |
|---|---|---|
| `id` | `UUID` | PRIMARY KEY |
| `started_at` | `TIMESTAMPTZ` | Scan start time |
| `completed_at` | `TIMESTAMPTZ` | Scan completion time |
| `status` | `VARCHAR(20)` | success, partial_failure, failure |
| `signals_found` | `INTEGER` | Total signals detected |
| `duplicates_detected` | `INTEGER` | Signals marked as duplicates |
| `errors` | `JSONB` | Error details if any |
| `metadata` | `JSONB` | Scan configuration snapshot |

### Table: `weekly_reports`

| Column | Type | Description |
|---|---|---|
| `id` | `UUID` | PRIMARY KEY |
| `week_start` | `DATE` | Monday of the report week |
| `week_end` | `DATE` | Sunday of the report week |
| `executive_summary` | `TEXT` | AI-generated executive summary |
| `report_data` | `JSONB` | Structured report content |
| `blob_url` | `VARCHAR(500)` | URL to rendered report in Blob Storage |
| `created_at` | `TIMESTAMPTZ` | Report generation timestamp |
| `email_sent_at` | `TIMESTAMPTZ` | When the report email was sent |

### Table: `settings`

| Column | Type | Description |
|---|---|---|
| `key` | `VARCHAR(100)` | PRIMARY KEY, setting identifier |
| `value` | `JSONB` | Setting value |
| `updated_by` | `VARCHAR(255)` | Last editor |
| `updated_at` | `TIMESTAMPTZ` | Last modification |

---

## Pydantic Schemas (API Layer)

### SignalResponse (read)

```python
class SignalResponse(BaseModel):
    id: UUID
    title: str
    summary: str
    description: str | None
    competitor: str
    region: str
    category: SignalCategory
    priority: SignalPriority
    source_urls: list[str]
    source_titles: list[str] | None
    confidence_score: float
    is_duplicate: bool
    duplicate_of_id: UUID | None
    processing_chain: list[dict]
    admin_notes: str | None
    created_at: datetime
    updated_at: datetime
    created_by: str
    updated_by: str | None
```

### SignalUpdate (write, Admin only)

```python
class SignalUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    description: str | None = None
    category: SignalCategory | None = None
    priority: SignalPriority | None = None
    admin_notes: str | None = None
    # source_urls is EXCLUDED — immutable
```

### SignalListResponse (paginated)

```python
class SignalListResponse(BaseModel):
    items: list[SignalResponse]
    total: int
    page: int
    per_page: int
    pages: int
```
