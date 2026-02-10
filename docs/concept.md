# CI-MAS System Concept

## Competitive Intelligence Multi-Agent Aftermarket Intelligence System

### Business Context

thyssenkrupp Automotive operates in a highly competitive aftermarket landscape. Tracking competitor activities across multiple regions and product categories manually is slow, error-prone, and incomplete. CI-MAS automates this process end-to-end using AI agents, delivering actionable intelligence to decision-makers daily.

### Business Value

| Capability | Without CI-MAS | With CI-MAS |
|---|---|---|
| Competitor monitoring | Manual, weekly at best | Automated, daily |
| Signal detection | Ad-hoc, incomplete | Systematic, 24 categories |
| Prioritization | Subjective | AI-scored, Red/Yellow/Green |
| Deduplication | None, repeat noise | Embedding-based dedup |
| Reporting | Manual PowerPoint | Automated weekly reports |
| Alerting | None | Real-time email for Red signals |
| Audit trail | None | Full signal-chain tracking |

### Core Capabilities

1. **Daily Competitor Scanning** -- AI agents search the web daily for competitor activity across all monitored categories.
2. **Signal Deduplication** -- Embedding-based similarity detection prevents duplicate signals from cluttering the feed.
3. **Signal Prioritization** -- Each signal is classified into one of 24 categories and assigned a priority level (Red/Yellow/Green) based on business impact.
4. **Weekly Reports** -- Automated generation of weekly intelligence summaries covering all competitors and regions.
5. **Email Alerts** -- Red (high-impact) signals trigger immediate email notifications to configured stakeholders. Weekly summaries are sent every Monday.
6. **Competitor Profiles** -- Living profiles per competitor, organized by category, continuously enriched with new signals.
7. **Admin Governance** -- Admins can edit signal metadata (title, category, summary, priority). Changes are audit-logged and fed back into scoring.

---

## User Stories

### Admin (e.g., Emirhan Kavakpinar)

| ID | Story | Acceptance Criteria |
|---|---|---|
| A-01 | As an Admin, I want to view all signals in a filterable library so I can quickly find relevant intelligence. | Filter by competitor, category, priority, date range. Pagination. |
| A-02 | As an Admin, I want to edit a signal's title, category, summary, and priority so I can correct AI classifications. | Edit persists to DB. Audit log entry created. Source URLs remain immutable. |
| A-03 | As an Admin, I want to review duplicate signals so I can restore falsely deduplicated items. | Duplicate archive view. Restore action moves signal back to active. |
| A-04 | As an Admin, I want to configure the stakeholder email list so the right people receive alerts. | Settings view. Add/remove email addresses. Changes are audit-logged. |
| A-05 | As an Admin, I want to view the audit log so I can track all changes made to signals and settings. | Filterable audit log with timestamp, user, action, before/after values. |
| A-06 | As an Admin, I want my priority corrections to improve future AI scoring so the system learns over time. | Admin feedback is stored and used as training signal for the ScoreAgent. |

### Viewer

| ID | Story | Acceptance Criteria |
|---|---|---|
| V-01 | As a Viewer, I want to browse signals read-only so I can stay informed about competitor activity. | All signal data visible. No edit controls shown. |
| V-02 | As a Viewer, I want to view competitor profiles so I can see a structured overview per competitor. | Profile view with categories. Each category shows relevant signals. |
| V-03 | As a Viewer, I want to read the weekly report so I can get a summary of the past week. | Weekly overview with key signals, trends, and highlights. |

### System (Automated)

| ID | Story | Acceptance Criteria |
|---|---|---|
| S-01 | The system scans all competitors daily at a configured time. | Azure Container Apps Job triggers daily. All 8 competitors scanned. |
| S-02 | The system deduplicates new signals against existing ones. | Cosine similarity >= 0.85 triggers dedup. Duplicate is archived, not deleted. |
| S-03 | The system scores and categorizes each signal. | Every signal gets a category (1 of 24) and priority (R/Y/G). |
| S-04 | The system sends email alerts for Red signals. | Azure Communication Services sends email within 1 hour of detection. |
| S-05 | The system generates and sends a weekly summary every Monday. | Report covers past 7 days. Sent to all configured stakeholders. |

---

## High-Level Processing Flow

```
                         Daily Cron Trigger (Azure Container Apps Job)
                                        |
                                        v
┌──────────────────────────────────────────────────────────────────────┐
│                         SCAN PHASE                                   │
│                                                                      │
│  For each competitor (8) x region (3) x category_group:              │
│                                                                      │
│  ┌─────────────┐     ┌──────────────┐     ┌──────────────────────┐  │
│  │ Brave Search │────>│  ScanAgent   │────>│ Raw Signal Candidates│  │
│  │ API          │     │ (GPT-5.2)    │     │ (title, summary,     │  │
│  └─────────────┘     └──────────────┘     │  source_urls, etc.)  │  │
│                                            └──────────┬───────────┘  │
└───────────────────────────────────────────────────────┼──────────────┘
                                                        |
                                                        v
┌──────────────────────────────────────────────────────────────────────┐
│                       DEDUP PHASE                                    │
│                                                                      │
│  ┌──────────────────┐     ┌──────────────┐     ┌────────────────┐   │
│  │ Embedding Model   │────>│  DedupAgent  │────>│ Deduplicated   │   │
│  │ (text-embedding)  │     │ (Cosine Sim) │     │ Signals        │   │
│  └──────────────────┘     └──────────────┘     └───────┬────────┘   │
│                                                         |            │
│  Duplicates archived with duplicate_of_id reference     |            │
└─────────────────────────────────────────────────────────┼────────────┘
                                                          |
                                                          v
┌──────────────────────────────────────────────────────────────────────┐
│                       SCORE PHASE                                    │
│                                                                      │
│  ┌──────────────┐     ┌─────────────────────────────────────────┐   │
│  │  ScoreAgent   │────>│ Categorized + Prioritized Signals       │   │
│  │  (GPT-5.2)    │     │ category: 1 of 24                       │   │
│  │               │     │ priority: RED | YELLOW | GREEN           │   │
│  │  + Admin      │     │ confidence_score: 0.0 - 1.0             │   │
│  │    Feedback    │     └────────────────────┬──────────────────┘   │
│  └──────────────┘                            |                       │
└──────────────────────────────────────────────┼───────────────────────┘
                                               |
                                               v
┌──────────────────────────────────────────────────────────────────────┐
│                       PERSIST & NOTIFY                               │
│                                                                      │
│  ┌────────────────┐     ┌──────────────────┐     ┌───────────────┐  │
│  │ Azure           │     │ Azure Blob       │     │ Azure Comm.   │  │
│  │ PostgreSQL      │     │ Storage          │     │ Services      │  │
│  │ (signals,       │     │ (reports, PDFs)  │     │ (email alerts)│  │
│  │  profiles,      │     └──────────────────┘     └───────────────┘  │
│  │  audit_log)     │                                                 │
│  └────────────────┘                                                  │
└──────────────────────────────────────────────────────────────────────┘
                                               |
                                               v
┌──────────────────────────────────────────────────────────────────────┐
│                       DESKTOP APP (Thin Client)                      │
│                                                                      │
│  WPF (.NET 8) ──HTTPS──> Azure API Management ──> FastAPI Backend   │
│  Auth: MSAL → Entra ID                                               │
│  State: ZERO local storage, all data from API                        │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Monitored Competitors

| # | Competitor | Brand/Alias | Aftermarket Focus |
|---|---|---|---|
| 1 | ZF Group | Sachs | Shock absorbers, suspension, drivetrain |
| 2 | Tenneco | Monroe | Shock absorbers, ride control |
| 3 | KYB Corporation | KYB | Hydraulic shock absorbers, suspension |
| 4 | KW Automotive | KW | Performance suspension, coilovers |
| 5 | FOX Factory | FOX | High-performance suspension, off-road |
| 6 | KONI | KONI | Adjustable shock absorbers, performance |
| 7 | XGM | XGM | Aftermarket suspension components |
| 8 | GOLD | GOLD | Aftermarket parts and components |

---

## Monitored Regions

| Region | Key Markets | Notes |
|---|---|---|
| **Europe** | Germany, France, UK, Italy, Spain, Benelux, Nordics | Primary market, headquarters region |
| **North America** | USA, Canada, Mexico | Major aftermarket volume |
| **Asia** | China, Japan, South Korea, India, Southeast Asia | Growth market, manufacturing hubs |

---

## Signal Priority Levels

| Priority | Color | Meaning | Action |
|---|---|---|---|
| **RED** | #E53935 | High strategic impact. Immediate attention required. | Email alert to stakeholders within 1 hour. |
| **YELLOW** | #FDD835 | Moderate impact. Monitor closely. | Included in weekly report. |
| **GREEN** | #43A047 | Low impact. Informational. | Included in weekly report. |

There are 24 signal categories distributed across these three priority levels. See [signal-categories.md](./signal-categories.md) for the full list.

---

## Key Design Principles

1. **Centralized State** -- All data lives in Azure PostgreSQL. The desktop app stores nothing locally. When an Admin edits a signal, every user sees the change immediately.

2. **Explainability by Design** -- Every signal links back to its source URLs. Every processing step is logged in the signal chain. Uncertainties are explicitly marked with confidence scores.

3. **Immutable Sources** -- The `source_urls` field on a signal is write-once. Once a signal is created with its sources, those sources cannot be modified. This preserves the evidence chain.

4. **Humans in the Loop** -- AI does the heavy lifting, but Admins have full override capability. Their corrections feed back into the scoring model, improving accuracy over time.

5. **Security First** -- No secrets in code. Entra ID for all authentication. TLS 1.2+ everywhere. RBAC enforced at API level. EU data residency.

6. **Thin Client Architecture** -- The WPF desktop app is a pure viewer/editor against the central API. No local databases, no caching of signals, no offline mode. This ensures data consistency across all users.
