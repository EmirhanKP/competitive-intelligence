# CI-MAS API Specification

## Base URL

| Environment | URL |
|---|---|
| Production | `https://ci-mas-api.thyssenkrupp-automotive.com/api` |
| Staging | `https://ci-mas-api-staging.thyssenkrupp-automotive.com/api` |
| Development | `https://ci-mas-api-dev.thyssenkrupp-automotive.com/api` |
| Local | `http://localhost:8000/api` |

All production/staging/dev URLs are routed through Azure API Management with TLS 1.2+.

---

## Authentication

All endpoints (except `/api/health`) require a valid **Microsoft Entra ID JWT** in the `Authorization` header.

### Header Format

```
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiIs...
```

### Token Requirements

| Claim | Requirement |
|---|---|
| `iss` | Must match Entra ID tenant issuer |
| `aud` | Must match the CI-MAS API application ID |
| `exp` | Must not be expired |
| `roles` | Must contain `CI-MAS.Admin` or `CI-MAS.Viewer` |

### RBAC Roles

| Role | Entra ID App Role | Permissions |
|---|---|---|
| **Admin** | `CI-MAS.Admin` | Full read/write on all endpoints |
| **Viewer** | `CI-MAS.Viewer` | Read-only access to signals, competitors, weekly |

---

## Pagination

All list endpoints support pagination with the following query parameters:

| Parameter | Type | Default | Max | Description |
|---|---|---|---|---|
| `page` | int | 1 | -- | Page number (1-based) |
| `per_page` | int | 20 | 100 | Items per page |

### Paginated Response Format

```json
{
  "items": [...],
  "total": 342,
  "page": 1,
  "per_page": 20,
  "pages": 18
}
```

---

## Error Response Format

All errors follow a consistent structure:

```json
{
  "detail": {
    "code": "SIGNAL_NOT_FOUND",
    "message": "Signal with ID 'abc-123' was not found.",
    "field": null
  }
}
```

### Standard Error Codes

| HTTP Status | Code | Description |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Request body or query parameters invalid |
| 400 | `IMMUTABLE_FIELD` | Attempted to modify an immutable field (e.g., source_urls) |
| 401 | `UNAUTHORIZED` | Missing or invalid JWT token |
| 403 | `FORBIDDEN` | Insufficient permissions (Viewer accessing Admin endpoint) |
| 404 | `NOT_FOUND` | Resource not found |
| 409 | `CONFLICT` | Conflicting operation (e.g., restoring a non-duplicate signal) |
| 422 | `UNPROCESSABLE_ENTITY` | Semantically invalid request |
| 429 | `RATE_LIMITED` | Too many requests (API Management: 100 req/min/user) |
| 500 | `INTERNAL_ERROR` | Unexpected server error |
| 503 | `SERVICE_UNAVAILABLE` | Backend or dependency unavailable |

---

## Endpoints

### 1. Signals

#### `GET /api/signals`

List signals with filtering and pagination.

**Auth:** Admin, Viewer

**Query Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `page` | int | No | Page number (default: 1) |
| `per_page` | int | No | Items per page (default: 20, max: 100) |
| `competitor` | string | No | Filter by competitor slug (e.g., "zf", "tenneco") |
| `priority` | string | No | Filter by priority: RED, YELLOW, GREEN |
| `category` | string | No | Filter by category (e.g., "M_AND_A") |
| `region` | string | No | Filter by region: europe, north_america, asia |
| `search` | string | No | Full-text search in title and summary |
| `date_from` | date | No | Filter signals created on or after this date (ISO 8601) |
| `date_to` | date | No | Filter signals created on or before this date (ISO 8601) |
| `include_duplicates` | bool | No | Include duplicate signals (default: false) |
| `include_archived` | bool | No | Include archived signals (default: false) |
| `sort_by` | string | No | Sort field: created_at, priority, competitor (default: created_at) |
| `sort_order` | string | No | Sort order: asc, desc (default: desc) |

**Response: 200 OK**

```json
{
  "items": [
    {
      "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "title": "ZF acquires aftermarket suspension startup in Germany",
      "summary": "ZF Group has announced the acquisition of SuspensionTech GmbH, a German startup specializing in adaptive aftermarket suspension systems. The deal, valued at EUR 45M, strengthens ZF's digital aftermarket portfolio.",
      "description": null,
      "competitor": "zf",
      "region": "europe",
      "category": "M_AND_A",
      "priority": "RED",
      "source_urls": [
        "https://example.com/article/zf-acquisition",
        "https://example.com/news/suspensiontech-deal"
      ],
      "source_titles": [
        "ZF Announces Strategic Acquisition",
        "SuspensionTech Deal Confirmed"
      ],
      "confidence_score": 0.92,
      "is_duplicate": false,
      "duplicate_of_id": null,
      "processing_chain": [
        {
          "step": "scan",
          "agent": "ScanAgent",
          "timestamp": "2026-02-10T06:15:32Z",
          "result_count": 15,
          "duration_ms": 2340
        },
        {
          "step": "dedup",
          "agent": "DedupAgent",
          "timestamp": "2026-02-10T06:15:35Z",
          "max_similarity": 0.42,
          "is_duplicate": false
        },
        {
          "step": "score",
          "agent": "ScoreAgent",
          "timestamp": "2026-02-10T06:15:38Z",
          "category": "M_AND_A",
          "priority": "RED",
          "confidence_score": 0.92
        }
      ],
      "admin_notes": null,
      "created_at": "2026-02-10T06:15:38Z",
      "updated_at": "2026-02-10T06:15:38Z",
      "created_by": "system",
      "updated_by": null
    }
  ],
  "total": 342,
  "page": 1,
  "per_page": 20,
  "pages": 18
}
```

---

#### `GET /api/signals/{signal_id}`

Get a single signal by ID.

**Auth:** Admin, Viewer

**Path Parameters:**

| Parameter | Type | Description |
|---|---|---|
| `signal_id` | UUID | Signal identifier |

**Response: 200 OK**

Returns a single signal object (same structure as list item above).

**Response: 404 Not Found**

```json
{
  "detail": {
    "code": "NOT_FOUND",
    "message": "Signal with ID 'a1b2c3d4-...' was not found."
  }
}
```

---

#### `PATCH /api/signals/{signal_id}`

Update a signal's mutable fields. Source URLs cannot be modified.

**Auth:** Admin only

**Path Parameters:**

| Parameter | Type | Description |
|---|---|---|
| `signal_id` | UUID | Signal identifier |

**Request Body:**

```json
{
  "title": "ZF acquires SuspensionTech GmbH for EUR 45M",
  "priority": "YELLOW",
  "category": "JOINT_VENTURES",
  "summary": "Updated summary with additional context...",
  "description": "Admin-added detailed description...",
  "admin_notes": "Reclassified: joint venture structure, not full acquisition"
}
```

All fields are optional. Only provided fields are updated.

**NOT allowed in request body:** `source_urls`, `source_titles`, `id`, `created_at`, `created_by`, `processing_chain`, `embedding`, `is_duplicate`, `duplicate_of_id`.

**Response: 200 OK**

Returns the updated signal object.

**Response: 400 Bad Request** (if source_urls is included)

```json
{
  "detail": {
    "code": "IMMUTABLE_FIELD",
    "message": "Field 'source_urls' is immutable and cannot be modified."
  }
}
```

**Response: 403 Forbidden**

```json
{
  "detail": {
    "code": "FORBIDDEN",
    "message": "Only Admin users can modify signals."
  }
}
```

---

#### `GET /api/signals/duplicates`

List signals marked as duplicates (the Duplicate Archive).

**Auth:** Admin, Viewer

**Query Parameters:** Same pagination parameters as `GET /api/signals`, plus:

| Parameter | Type | Required | Description |
|---|---|---|---|
| `competitor` | string | No | Filter by competitor slug |
| `original_id` | UUID | No | Filter duplicates of a specific original signal |

**Response: 200 OK**

```json
{
  "items": [
    {
      "id": "dup-signal-id",
      "title": "ZF buys suspension startup",
      "duplicate_of_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "is_duplicate": true,
      "is_archived": true,
      "similarity_score": 0.91,
      "...": "same structure as signal"
    }
  ],
  "total": 28,
  "page": 1,
  "per_page": 20,
  "pages": 2
}
```

---

#### `POST /api/signals/{signal_id}/restore`

Restore a duplicate signal back to active status.

**Auth:** Admin only

**Path Parameters:**

| Parameter | Type | Description |
|---|---|---|
| `signal_id` | UUID | Duplicate signal ID |

**Response: 200 OK**

Returns the restored signal with `is_duplicate: false`, `is_archived: false`.

**Response: 409 Conflict**

```json
{
  "detail": {
    "code": "CONFLICT",
    "message": "Signal is not a duplicate and cannot be restored."
  }
}
```

---

#### `DELETE /api/signals/{signal_id}`

Permanently delete a signal (governance action).

**Auth:** Admin only

**Path Parameters:**

| Parameter | Type | Description |
|---|---|---|
| `signal_id` | UUID | Signal identifier |

**Response: 204 No Content**

---

### 2. Competitors

#### `GET /api/competitors`

List all monitored competitors.

**Auth:** Admin, Viewer

**Response: 200 OK**

```json
{
  "items": [
    {
      "id": "comp-uuid-1",
      "name": "ZF Group",
      "slug": "zf",
      "aliases": ["Sachs", "ZF Aftermarket", "ZF Friedrichshafen"],
      "is_active": true,
      "signal_count": {
        "total": 87,
        "red": 12,
        "yellow": 34,
        "green": 41
      }
    },
    {
      "id": "comp-uuid-2",
      "name": "Tenneco",
      "slug": "tenneco",
      "aliases": ["Monroe", "Tenneco Automotive"],
      "is_active": true,
      "signal_count": {
        "total": 65,
        "red": 8,
        "yellow": 28,
        "green": 29
      }
    }
  ]
}
```

---

#### `GET /api/competitors/{slug}`

Get a single competitor with its profile (signals grouped by category).

**Auth:** Admin, Viewer

**Path Parameters:**

| Parameter | Type | Description |
|---|---|---|
| `slug` | string | Competitor slug (e.g., "zf", "tenneco") |

**Query Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `date_from` | date | No | Filter signals from this date |
| `date_to` | date | No | Filter signals up to this date |

**Response: 200 OK**

```json
{
  "id": "comp-uuid-1",
  "name": "ZF Group",
  "slug": "zf",
  "aliases": ["Sachs", "ZF Aftermarket", "ZF Friedrichshafen"],
  "is_active": true,
  "profile": {
    "M_AND_A": {
      "priority": "RED",
      "signal_count": 5,
      "latest_signals": [
        {
          "id": "signal-uuid",
          "title": "ZF acquires SuspensionTech",
          "priority": "RED",
          "created_at": "2026-02-10T06:15:38Z"
        }
      ]
    },
    "REVENUE_GROWTH": {
      "priority": "YELLOW",
      "signal_count": 8,
      "latest_signals": [...]
    }
  },
  "signal_count": {
    "total": 87,
    "red": 12,
    "yellow": 34,
    "green": 41
  }
}
```

---

### 3. Weekly Reports

#### `GET /api/weekly`

List weekly reports.

**Auth:** Admin, Viewer

**Query Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `page` | int | No | Page number (default: 1) |
| `per_page` | int | No | Items per page (default: 10) |

**Response: 200 OK**

```json
{
  "items": [
    {
      "id": "report-uuid-1",
      "week_start": "2026-02-03",
      "week_end": "2026-02-09",
      "executive_summary": "This week saw increased M&A activity in the European aftermarket, led by ZF's acquisition of SuspensionTech. KYB reported strong Q4 revenue growth in Asia...",
      "signals_count": {
        "total": 45,
        "red": 6,
        "yellow": 18,
        "green": 21
      },
      "competitor_highlights": {
        "zf": "Major acquisition activity; new factory announced in Poland",
        "tenneco": "Q4 earnings beat expectations; Monroe brand relaunch",
        "kyb": "Revenue growth of 12% in Asian markets"
      },
      "blob_url": "https://cimasstg.blob.core.windows.net/weekly-reports/2026-W06.html",
      "created_at": "2026-02-10T08:00:00Z",
      "email_sent_at": "2026-02-10T08:05:00Z"
    }
  ],
  "total": 12,
  "page": 1,
  "per_page": 10,
  "pages": 2
}
```

---

#### `GET /api/weekly/{report_id}`

Get a single weekly report with full details.

**Auth:** Admin, Viewer

**Response: 200 OK**

Returns the full report object including `report_data` (structured JSON with per-competitor, per-category breakdowns).

---

#### `GET /api/weekly/latest`

Get the most recent weekly report.

**Auth:** Admin, Viewer

**Response: 200 OK**

Returns the latest report object.

---

### 4. Settings

#### `GET /api/settings`

Get all system settings.

**Auth:** Admin only

**Response: 200 OK**

```json
{
  "items": [
    {
      "key": "stakeholder_emails",
      "value": [
        "emirhan.kavakpinar@thyssenkrupp-automotive.com",
        "john.doe@thyssenkrupp-automotive.com"
      ],
      "updated_by": "emirhan.kavakpinar@thyssenkrupp-automotive.com",
      "updated_at": "2026-02-01T10:00:00Z"
    },
    {
      "key": "scan_schedule",
      "value": {
        "cron": "0 6 * * *",
        "timezone": "UTC"
      },
      "updated_by": "system",
      "updated_at": "2026-01-15T00:00:00Z"
    },
    {
      "key": "dedup_threshold",
      "value": 0.85,
      "updated_by": "system",
      "updated_at": "2026-01-15T00:00:00Z"
    },
    {
      "key": "weekly_report_day",
      "value": "monday",
      "updated_by": "system",
      "updated_at": "2026-01-15T00:00:00Z"
    }
  ]
}
```

---

#### `PUT /api/settings/{key}`

Update a setting value.

**Auth:** Admin only

**Request Body:**

```json
{
  "value": [
    "emirhan.kavakpinar@thyssenkrupp-automotive.com",
    "john.doe@thyssenkrupp-automotive.com",
    "jane.smith@thyssenkrupp-automotive.com"
  ]
}
```

**Response: 200 OK**

```json
{
  "key": "stakeholder_emails",
  "value": [
    "emirhan.kavakpinar@thyssenkrupp-automotive.com",
    "john.doe@thyssenkrupp-automotive.com",
    "jane.smith@thyssenkrupp-automotive.com"
  ],
  "updated_by": "emirhan.kavakpinar@thyssenkrupp-automotive.com",
  "updated_at": "2026-02-10T11:30:00Z"
}
```

---

### 5. Audit Log

#### `GET /api/audit-log`

List audit log entries.

**Auth:** Admin only

**Query Parameters:**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `page` | int | No | Page number (default: 1) |
| `per_page` | int | No | Items per page (default: 50) |
| `user_email` | string | No | Filter by user email |
| `action` | string | No | Filter by action type |
| `entity_type` | string | No | Filter by entity type (signal, setting, competitor) |
| `entity_id` | UUID | No | Filter by specific entity |
| `date_from` | date | No | Filter from this date |
| `date_to` | date | No | Filter up to this date |

**Response: 200 OK**

```json
{
  "items": [
    {
      "id": "log-uuid-1",
      "user_email": "emirhan.kavakpinar@thyssenkrupp-automotive.com",
      "action": "signal_edit",
      "entity_type": "signal",
      "entity_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "before_state": {
        "priority": "RED",
        "category": "M_AND_A"
      },
      "after_state": {
        "priority": "YELLOW",
        "category": "JOINT_VENTURES"
      },
      "timestamp": "2026-02-10T09:30:00Z",
      "ip_address": "203.0.113.42"
    },
    {
      "id": "log-uuid-2",
      "user_email": "emirhan.kavakpinar@thyssenkrupp-automotive.com",
      "action": "setting_change",
      "entity_type": "setting",
      "entity_id": null,
      "before_state": {
        "key": "stakeholder_emails",
        "value": ["emirhan.kavakpinar@thyssenkrupp-automotive.com"]
      },
      "after_state": {
        "key": "stakeholder_emails",
        "value": [
          "emirhan.kavakpinar@thyssenkrupp-automotive.com",
          "john.doe@thyssenkrupp-automotive.com"
        ]
      },
      "timestamp": "2026-02-09T14:20:00Z",
      "ip_address": "203.0.113.42"
    }
  ],
  "total": 156,
  "page": 1,
  "per_page": 50,
  "pages": 4
}
```

---

### 6. Authentication

#### `GET /api/auth/me`

Get the current user's profile and role.

**Auth:** Admin, Viewer

**Response: 200 OK**

```json
{
  "user_id": "entra-oid-12345",
  "email": "emirhan.kavakpinar@thyssenkrupp-automotive.com",
  "display_name": "Emirhan Kavakpinar",
  "role": "admin",
  "permissions": [
    "signals:read",
    "signals:write",
    "competitors:read",
    "weekly:read",
    "settings:read",
    "settings:write",
    "audit-log:read",
    "duplicates:manage"
  ]
}
```

---

### 7. Health

#### `GET /api/health`

Health check endpoint. No authentication required.

**Auth:** None (public)

**Response: 200 OK**

```json
{
  "status": "healthy",
  "version": "1.2.0",
  "timestamp": "2026-02-10T12:00:00Z",
  "checks": {
    "database": "ok",
    "blob_storage": "ok",
    "key_vault": "ok",
    "ai_foundry": "ok"
  }
}
```

**Response: 503 Service Unavailable**

```json
{
  "status": "unhealthy",
  "version": "1.2.0",
  "timestamp": "2026-02-10T12:00:00Z",
  "checks": {
    "database": "error: connection timeout",
    "blob_storage": "ok",
    "key_vault": "ok",
    "ai_foundry": "ok"
  }
}
```

---

## Rate Limiting

Enforced by Azure API Management:

| Limit | Value |
|---|---|
| Per user | 100 requests / minute |
| Per IP | 200 requests / minute |
| Burst | 20 requests / second |

When rate limited, the response includes:

```
HTTP/1.1 429 Too Many Requests
Retry-After: 30
```

```json
{
  "detail": {
    "code": "RATE_LIMITED",
    "message": "Rate limit exceeded. Retry after 30 seconds."
  }
}
```

---

## CORS

CORS is not relevant for this API since the client is a WPF desktop app (not a browser). The API does not set CORS headers.

---

## OpenAPI / Swagger

Interactive API documentation is available in non-production environments:

| Environment | URL |
|---|---|
| Local | `http://localhost:8000/docs` (Swagger UI) |
| Local | `http://localhost:8000/redoc` (ReDoc) |
| Dev | `https://ci-mas-api-dev.../docs` |

Swagger UI and ReDoc are disabled in production for security.
