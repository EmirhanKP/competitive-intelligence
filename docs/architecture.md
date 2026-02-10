# CI-MAS Detailed Architecture

## System Overview

CI-MAS is a cloud-native application running entirely on Microsoft Azure. The backend is a Python FastAPI service with LangGraph-based AI agents. The frontend is a Windows-only WPF desktop application that acts as a thin client against the central API.

---

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AZURE CLOUD                                     │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    Azure Container Apps Environment                  │    │
│  │                                                                     │    │
│  │  ┌───────────────────────┐    ┌───────────────────────────────┐    │    │
│  │  │  Container Apps Job   │    │  Container App (Always-On)    │    │    │
│  │  │  ┌─────────────────┐  │    │  ┌─────────────────────────┐  │    │    │
│  │  │  │ Daily Scan       │  │    │  │ FastAPI Backend          │  │    │    │
│  │  │  │ Orchestrator     │  │    │  │                         │  │    │    │
│  │  │  │                 │  │    │  │  /api/signals            │  │    │    │
│  │  │  │ - ScanAgent     │  │    │  │  /api/competitors        │  │    │    │
│  │  │  │ - DedupAgent    │──┼────┼─>│  /api/weekly             │  │    │    │
│  │  │  │ - ScoreAgent    │  │    │  │  /api/settings           │  │    │    │
│  │  │  │ - ReportAgent   │  │    │  │  /api/audit-log          │  │    │    │
│  │  │  └─────────────────┘  │    │  │  /api/auth/me            │  │    │    │
│  │  │  Schedule: 0 6 * * *  │    │  │  /api/health             │  │    │    │
│  │  └───────────────────────┘    │  └─────────────────────────┘  │    │    │
│  │                               └───────────────┬───────────────┘    │    │
│  └───────────────────────────────────────────────┼────────────────────┘    │
│                                                   │                        │
│  ┌────────────────────┐  ┌────────────────────┐   │                        │
│  │ Azure AI Foundry    │  │ Brave Search API   │   │                        │
│  │                    │  │                    │   │                        │
│  │ - GPT-5.2          │  │ - Web search       │   │                        │
│  │ - GPT-5-mini       │  │ - News search      │   │                        │
│  │ - text-embedding   │  └────────────────────┘   │                        │
│  └────────────────────┘                           │                        │
│                                                   │                        │
│  ┌───────────────────────────────────────────────▼────────────────────┐    │
│  │                    Azure API Management                             │    │
│  │  - Rate Limiting (100 req/min per user)                             │    │
│  │  - JWT Validation (Entra ID tokens)                                 │    │
│  │  - TLS 1.2+ Termination                                            │    │
│  │  - Request/Response Logging                                         │    │
│  └───────────────────────────────────────────────┬────────────────────┘    │
│                                                   │                        │
│  ┌──────────────────┐  ┌──────────────────┐  ┌───┴──────────────────┐    │
│  │ Azure PostgreSQL  │  │ Azure Blob       │  │ Azure Communication  │    │
│  │ Flexible Server   │  │ Storage          │  │ Services             │    │
│  │                  │  │                  │  │                      │    │
│  │ - signals        │  │ - weekly-reports │  │ - Red signal alerts  │    │
│  │ - competitors    │  │ - scan-artifacts │  │ - Weekly summaries   │    │
│  │ - profiles       │  │ - email-archives │  │                      │    │
│  │ - audit_log      │  └──────────────────┘  └──────────────────────┘    │
│  │ - settings       │                                                     │
│  │ - users          │  ┌──────────────────┐  ┌──────────────────────┐    │
│  │ + pgvector ext.  │  │ Azure Key Vault  │  │ Azure App            │    │
│  └──────────────────┘  │                  │  │ Configuration        │    │
│                        │ - DB conn string │  │                      │    │
│  ┌──────────────────┐  │ - API keys       │  │ - Feature flags      │    │
│  │ Microsoft         │  │ - SMTP creds     │  │ - Scan schedules     │    │
│  │ Entra ID          │  │ - Signing keys   │  │ - Thresholds         │    │
│  │                  │  └──────────────────┘  └──────────────────────┘    │
│  │ - OAuth 2.0/OIDC │                                                     │
│  │ - App Registr.   │  ┌──────────────────────────────────────────────┐  │
│  │ - RBAC Groups     │  │ Azure Monitor + Application Insights         │  │
│  └──────────────────┘  │ - Request tracing, Agent pipeline metrics     │  │
│                        │ - Error rates, latency, LLM token usage       │  │
│                        │ - Custom dashboards, alerting                  │  │
│                        └──────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ HTTPS / TLS 1.2+
                                    │
              ┌─────────────────────▼─────────────────────┐
              │     WPF Desktop App (.NET 8, Windows)      │
              │                                            │
              │  ┌──────────────────────────────────────┐  │
              │  │ MSAL Authentication                  │  │
              │  │ → Entra ID OAuth 2.0 + OIDC          │  │
              │  └──────────────┬───────────────────────┘  │
              │                 │                           │
              │  ┌──────────────▼───────────────────────┐  │
              │  │ ApiService (HttpClient)              │  │
              │  │ → Azure API Management endpoint      │  │
              │  │ → Bearer token in Authorization hdr  │  │
              │  │ → Retry with exponential backoff     │  │
              │  └──────────────┬───────────────────────┘  │
              │                 │                           │
              │  ┌──────────────▼───────────────────────┐  │
              │  │ MVVM Views                           │  │
              │  │  - SignalLibraryView                 │  │
              │  │  - CompetitorProfileView             │  │
              │  │  - WeeklyOverviewView                │  │
              │  │  - DuplicateArchiveView              │  │
              │  │  - SettingsView (Admin)              │  │
              │  │  - AuditLogView (Admin)              │  │
              │  └─────────────────────────────────────┘  │
              │                                            │
              │  State: ZERO local storage                 │
              │  Distribution: MSIX (signed)               │
              └────────────────────────────────────────────┘
```

---

## Data Flows

### 1. Daily Scan Pipeline

This is the core automated intelligence pipeline. It runs once daily as an Azure Container Apps Job.

```
Trigger: Azure Container Apps Job (cron: 0 6 * * * UTC)
         │
         v
Step 1: Load Configuration
         │  - Fetch competitor list from DB
         │  - Fetch scan parameters from Azure App Configuration
         │  - Fetch API keys from Key Vault
         │
         v
Step 2: ScanAgent (per competitor x region)
         │  - Constructs search queries per competitor + region + category_group
         │  - Calls Brave Search API (web + news endpoints)
         │  - LLM (GPT-5.2) extracts structured signal candidates from results
         │  - Output: List[RawSignal] with title, summary, source_urls, competitor, region
         │  - Processing chain logged: {"step": "scan", "timestamp": "...", "query": "...", "result_count": N}
         │
         v
Step 3: DedupAgent
         │  - Generates embeddings for each new signal (text-embedding model)
         │  - Compares against existing signal embeddings using pgvector cosine similarity
         │  - Threshold: cosine_similarity >= 0.85 → mark as duplicate
         │  - Duplicates: is_duplicate=true, duplicate_of_id set, archived
         │  - Unique signals pass through
         │  - Processing chain logged: {"step": "dedup", "similar_signals": [...], "max_similarity": 0.82}
         │
         v
Step 4: ScoreAgent
         │  - LLM (GPT-5.2) classifies each signal:
         │    - category: one of 24 predefined categories
         │    - priority: RED | YELLOW | GREEN
         │    - confidence_score: 0.0 to 1.0
         │  - Admin feedback from previous corrections is included as few-shot examples
         │  - Processing chain logged: {"step": "score", "category": "...", "priority": "...", "confidence": 0.87}
         │
         v
Step 5: Persist
         │  - Signals written to PostgreSQL (signals table)
         │  - Competitor profiles updated (category-signal mapping)
         │  - Embeddings stored in pgvector column
         │  - Scan artifacts archived to Blob Storage
         │
         v
Step 6: Alert
         │  - Filter signals where priority = RED
         │  - Send email via Azure Communication Services to configured stakeholders
         │  - Email contains: signal title, summary, sources, competitor, category
         │  - Email archived to Blob Storage
         │
         v
Step 7: Log
           - Scan run summary written to audit_log
           - Metrics pushed to Application Insights
           - Completion status: success | partial_failure | failure
```

### 2. User Views/Edits Signals (Desktop App)

```
Desktop App                    API Management              FastAPI Backend
     │                              │                           │
     │  GET /api/signals            │                           │
     │  ?page=1&per_page=20         │                           │
     │  &competitor=ZF              │                           │
     │  &priority=RED               │                           │
     │  Authorization: Bearer {jwt} │                           │
     │─────────────────────────────>│  Validate JWT             │
     │                              │  Check rate limit         │
     │                              │──────────────────────────>│
     │                              │                           │  Query PostgreSQL
     │                              │                           │  Apply filters
     │                              │                           │  Paginate
     │                              │<──────────────────────────│
     │<─────────────────────────────│  200 OK + signals JSON    │
     │                              │                           │
     │  (Admin only)                │                           │
     │  PATCH /api/signals/{id}     │                           │
     │  {"priority": "YELLOW",      │                           │
     │   "category": "REVENUE.."}   │                           │
     │─────────────────────────────>│  Validate JWT             │
     │                              │  Check role = Admin       │
     │                              │──────────────────────────>│
     │                              │                           │  Validate immutability
     │                              │                           │  (source_urls unchanged)
     │                              │                           │  Update signal
     │                              │                           │  Write audit_log entry
     │                              │                           │  Store admin feedback
     │                              │<──────────────────────────│
     │<─────────────────────────────│  200 OK + updated signal  │
     │                              │                           │
```

### 3. Weekly Report Generation

```
Trigger: Azure Container Apps Job (cron: 0 8 * * 1 UTC — every Monday 08:00)
         │
         v
Step 1: ReportAgent
         │  - Query signals from past 7 days
         │  - Group by competitor, category, priority
         │  - LLM (GPT-5-mini) generates executive summary
         │  - LLM generates per-competitor highlights
         │
         v
Step 2: Format & Store
         │  - Generate structured report (JSON + rendered HTML)
         │  - Store report in PostgreSQL (weekly_reports table)
         │  - Archive HTML/PDF to Blob Storage
         │
         v
Step 3: Email Distribution
         │  - Send weekly summary email to all configured stakeholders
         │  - Email contains: executive summary, top signals, competitor highlights
         │  - Via Azure Communication Services
         │
         v
Step 4: Available in Desktop App
           - GET /api/weekly returns latest + historical reports
           - Desktop App renders in WeeklyOverviewView
```

---

## Deployment Topology

### Azure Resources

| Resource | SKU / Tier | Purpose |
|---|---|---|
| Azure Container Apps Environment | Consumption | Hosts backend + jobs |
| Container App (backend) | 0.5 vCPU, 1 GiB | FastAPI API server |
| Container Apps Job (daily-scan) | 2 vCPU, 4 GiB | Daily scan pipeline |
| Container Apps Job (weekly-report) | 1 vCPU, 2 GiB | Weekly report generation |
| Azure PostgreSQL Flexible Server | Burstable B2ms | Primary database + pgvector |
| Azure Blob Storage | Standard LRS | Reports, artifacts, email archives |
| Azure API Management | Developer / Basic | API gateway, rate limiting, auth |
| Azure Key Vault | Standard | Secrets management |
| Azure App Configuration | Free | Feature flags, scan config |
| Azure Communication Services | Pay-as-you-go | Email delivery |
| Microsoft Entra ID | P1 | OAuth 2.0/OIDC, RBAC |
| Azure Monitor + App Insights | Pay-as-you-go | Observability |
| Azure Container Registry | Basic | Docker image storage |

### Network Architecture

```
Internet
    │
    ▼
Azure API Management (Public endpoint, TLS 1.2+)
    │
    ▼ (Internal VNet)
Azure Container Apps Environment
    │
    ├──> Container App (FastAPI)
    │        │
    │        ├──> PostgreSQL (Private endpoint)
    │        ├──> Blob Storage (Private endpoint)
    │        ├──> Key Vault (Private endpoint)
    │        ├──> Azure AI Foundry (Service endpoint)
    │        └──> Brave Search API (Outbound NAT)
    │
    ├──> Container Apps Job (daily-scan)
    │        └──> Same access as Container App
    │
    └──> Container Apps Job (weekly-report)
             └──> Same access as Container App
```

### Environment Strategy

| Environment | Purpose | Data |
|---|---|---|
| **dev** | Development, feature testing | Synthetic data, reduced scan scope |
| **staging** | Pre-production validation | Production-like data, full scan |
| **prod** | Production | Real data, all competitors, all regions |

---

## Security Architecture

### Authentication Flow

```
Desktop App                 Entra ID                 API Management          FastAPI
     │                         │                          │                     │
     │  1. Login (MSAL)        │                          │                     │
     │────────────────────────>│                          │                     │
     │                         │  2. Auth code flow       │                     │
     │<────────────────────────│     + PKCE               │                     │
     │  3. Access token (JWT)  │                          │                     │
     │                         │                          │                     │
     │  4. API call with       │                          │                     │
     │     Bearer token        │                          │                     │
     │────────────────────────────────────────────────────>│                     │
     │                         │                          │  5. Validate JWT    │
     │                         │                          │     signature       │
     │                         │                          │     audience        │
     │                         │                          │     expiration      │
     │                         │                          │────────────────────>│
     │                         │                          │                     │  6. Extract
     │                         │                          │                     │     user_id
     │                         │                          │                     │     roles
     │                         │                          │<────────────────────│
     │<────────────────────────────────────────────────────│  7. Response       │
     │                         │                          │                     │
```

### RBAC Model

| Role | Entra ID Group | Permissions |
|---|---|---|
| **Admin** | `CI-MAS-Admins` | Read signals, Edit signals (title/category/summary/priority), Manage settings, View audit log, Manage duplicate archive |
| **Viewer** | `CI-MAS-Viewers` | Read signals, View competitor profiles, View weekly reports |

### Security Controls

| Control | Implementation |
|---|---|
| Authentication | Entra ID OAuth 2.0 + OIDC via MSAL |
| Authorization | Role-based, enforced at API endpoint level |
| Transport | TLS 1.2+ everywhere, no HTTP |
| Secrets | Azure Key Vault, never in code or config files |
| Data residency | EU region (West Europe) for all resources |
| API protection | Rate limiting via API Management (100 req/min/user) |
| Input validation | Pydantic models on all API endpoints |
| SQL injection | SQLAlchemy ORM, parameterized queries only |
| Audit trail | All admin actions logged with before/after state |
| Desktop security | MSIX signed with thyssenkrupp code-signing cert |
| No local state | Desktop app stores nothing locally |

---

## Observability

### Metrics (Application Insights)

| Metric | Source | Alert Threshold |
|---|---|---|
| Scan pipeline duration | Container Apps Job | > 30 minutes |
| Signals detected per scan | Custom metric | < 5 (possible API issue) |
| Dedup ratio | Custom metric | > 80% (possible scan issue) |
| API response time (p95) | API Management | > 2 seconds |
| API error rate | API Management | > 5% in 5-minute window |
| LLM token usage | Custom metric | > daily budget |
| Email delivery failures | Communication Services | Any failure |

### Logging

All components log structured JSON to Azure Monitor:

```json
{
  "timestamp": "2026-02-10T06:15:32Z",
  "level": "INFO",
  "component": "scan_agent",
  "competitor": "ZF",
  "region": "europe",
  "message": "Scan completed",
  "signals_found": 12,
  "duplicates_detected": 3,
  "duration_ms": 4520,
  "correlation_id": "abc-123-def"
}
```

### Health Checks

- `GET /api/health` -- Returns 200 if backend is healthy, checks DB connectivity
- Container Apps readiness/liveness probes configured
- Azure Monitor availability test pings health endpoint every 5 minutes

---

## Technology Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Backend framework | FastAPI | Async-native, auto-generated OpenAPI, Pydantic integration |
| Agent framework | LangGraph | Stateful agent graphs, clear state schemas, tool integration |
| LLM provider | Azure AI Foundry | Enterprise SLA, EU data residency, Entra ID auth |
| Search provider | Brave Search API | Privacy-respecting, good news coverage, reasonable pricing |
| Database | PostgreSQL + pgvector | Relational + vector search in one DB, Azure managed |
| Desktop framework | WPF (.NET 8) | Windows-native, mature MVVM ecosystem, Fluent Design |
| Desktop auth | MSAL | Official Microsoft library for Entra ID integration |
| IaC | Bicep | Azure-native, simpler than Terraform for Azure-only |
| Container orchestration | Azure Container Apps | Serverless containers, built-in job scheduling, no K8s overhead |
