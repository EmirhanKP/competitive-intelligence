CI-MAS — Comprehensive Implementation Plan
Context
The CI-MAS (Competitive Intelligence Multi-Agent System) project is a greenfield build for thyssenkrupp Automotive. Currently only CLAUDE.md and AGENTS.md exist — no code, no infrastructure, no documentation files. This plan covers the full implementation of both the Python Backend (FastAPI + LangGraph) and the C# Desktop App (WPF/.NET 8), plus infrastructure, documentation, and tests.

Goal: Build a production-grade system that scans competitors daily, generates deduplicated signals with Red/Yellow/Green prioritization, and delivers weekly reports + email alerts. The Desktop App is a thin client with ZERO local state.

Phase 0: Project Scaffolding & DevOps Foundation
Priority: CRITICAL — everything depends on this
Complexity: Low-Medium

0.1 Root-Level Configuration
File	Purpose
.gitignore	Python, C#, .env, IDE files, MSIX, pycache, .venv, bin/obj
Makefile	All make commands from CLAUDE.md (dev-backend, dev-desktop, test, lint, format, migrate, build-backend, build-desktop, deploy-dev) + seed-dev for development test data
docker-compose.yml	Local dev: FastAPI + PostgreSQL 16 with pgvector extension (pgvector/pgvector:pg16) + pgAdmin (optional)
.env.example	Template: DB connection, Azure Key Vault URL, Brave API key placeholder, Entra ID config
README.md	Project overview, setup instructions, architecture link
0.2 Backend Scaffolding
File	Purpose
src/backend/pyproject.toml	Python 3.12+, dependencies (fastapi, uvicorn, sqlalchemy[asyncio], asyncpg, pgvector, alembic, pydantic-settings, langchain, langgraph, azure-identity, azure-keyvault-secrets, azure-storage-blob, azure-communication-email, httpx, brave-search, python-jose, pytest, ruff)
src/backend/Dockerfile	Multi-stage build, Python 3.12-slim, uvicorn entrypoint
src/backend/alembic.ini	Alembic config pointing to migrations/
src/backend/alembic/env.py	Async migration env with SQLAlchemy engine
src/backend/alembic/versions/	Empty dir for migration files
src/backend/__init__.py	Package marker
src/backend/main.py	FastAPI app factory, CORS, middleware, router includes
Directory stubs	agents/, agents/prompts/, api/, models/, services/, jobs/, config/ — each with __init__.py
0.3 Desktop Scaffolding
File	Purpose
CI-MAS.sln	Visual Studio solution (at repo root or src/)
src/desktop/CI-MAS.Desktop.csproj	.NET 8, <UseWPF>true, <Nullable>enable, WinExe output, NuGet refs: MSAL, Microsoft.Extensions.DependencyInjection, CommunityToolkit.Mvvm
src/desktop/App.xaml	Application resources, merged dictionaries for styles
src/desktop/App.xaml.cs	DI container setup (ServiceCollection), MSAL config, app startup
src/desktop/MainWindow.xaml	Shell window with navigation frame/ContentControl
src/desktop/MainWindow.xaml.cs	Minimal code-behind (DataContext binding only)
Directory stubs	ViewModels/, Views/, Services/, Models/, Converters/, Assets/, Assets/Styles/, Assets/Icons/
tests/desktop/CI-MAS.Desktop.Tests.csproj	xUnit test project, reference to main project
0.4 Test Infrastructure
File	Purpose
tests/backend/conftest.py	pytest fixtures: async test client, test DB (SQLite or test PostgreSQL), mock Azure services
tests/backend/__init__.py	Package marker
tests/backend/pytest.ini or section in pyproject.toml	pytest config, asyncio mode
Phase 1: Core Data Models & Database
Priority: CRITICAL — API and agents depend on this
Complexity: Medium

1.1 SQLAlchemy Models (src/backend/models/)
File	Key Contents
database.py	Async engine factory (create_async_engine), async_sessionmaker, get_db dependency, Base declarative class
signal.py	Signal model: id (UUID), title, description, summary, category (enum), priority (Red/Yellow/Green enum), competitor_id (FK), region (enum), source_urls (JSONB, IMMUTABLE), raw_content, confidence_score, is_duplicate (bool), duplicate_of_id (self-FK), is_archived (bool), created_at, updated_at, created_by_agent (str), processing_chain (JSONB — signal-chain tracking), embedding (Vector(1536) — pgvector column for dedup similarity search)
competitor.py	Competitor model: id, name, aliases (JSONB, e.g. ["Sachs"] for ZF), region, is_active, created_at. CompetitorProfile model: id, competitor_id (FK), category (enum), summary, signal_ids (JSONB), updated_at
user.py	User model: id, entra_id (unique), email, display_name, role (Admin/Viewer enum), is_active, last_login, created_at
audit_log.py	AuditLogEntry model: id, user_id (FK), action (enum: EDIT_SIGNAL, RESTORE_DUPLICATE, DELETE_DUPLICATE, CHANGE_PRIORITY, UPDATE_SETTINGS, etc.), entity_type, entity_id, old_value (JSONB), new_value (JSONB), timestamp
weekly_report.py	WeeklyReport model: id, week_number, year, generated_at, content (JSONB), blob_url (Azure Blob), email_sent (bool), sent_at
settings.py	SystemSettings model: id, key (unique), value (JSONB), updated_by (FK), updated_at. Keys: email_stakeholders, scan_config, scoring_weights
enums.py	All enums: SignalPriority (RED/YELLOW/GREEN), SignalCategory (M_AND_A, RESTRUCTURING, TECH_TRENDS, ... all 24 categories from CLAUDE.md), CompetitorName, Region (EUROPE/NORTH_AMERICA/ASIA), UserRole (ADMIN/VIEWER), AuditAction
1.2 Pydantic Schemas (src/backend/models/schemas.py or split files)
Schema	Purpose
SignalResponse / SignalCreate / SignalUpdate	API DTOs — Update excludes source_urls (IMMUTABLE)
CompetitorResponse / CompetitorProfileResponse	Read-only DTOs
WeeklyReportResponse	Read-only DTO
AuditLogResponse	Read-only DTO with pagination
SettingsResponse / SettingsUpdate	Admin-only DTOs
UserResponse	User info DTO
PaginatedResponse[T]	Generic paginated wrapper
ErrorResponse	Standard error format
1.3 Embedding Strategy (pgvector) — for Dedup
Decision: Use PostgreSQL + pgvector extension for embedding storage and similarity search.

Why pgvector (not Azure AI Search):

Single data store — no sync between PostgreSQL and a separate vector DB
Cost-effective for our scale (~100-200 signals/day across 8 competitors × 3 regions)
Keeps the architecture simple: one DB for relational + vector queries
pgvector supports cosine similarity, L2 distance, inner product — sufficient for dedup
Azure PostgreSQL Flexible Server supports pgvector natively
Implementation details:

Signal model gets embedding Vector(1536) column (dimension matches Azure AI Foundry embedding model output)
Initial migration enables CREATE EXTENSION IF NOT EXISTS vector;
Index: CREATE INDEX ON signals USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100); (IVFFlat for fast approximate nearest neighbor; switch to HNSW if scale grows)
Dedup query: SELECT id, title, 1 - (embedding <=> :query_embedding) AS similarity FROM signals WHERE similarity > 0.85 AND is_archived = false ORDER BY similarity DESC LIMIT 10;
Similarity threshold: 0.85 for candidate matches → then LLM confirmation for final dedup decision
Embeddings generated via Azure AI Foundry embedding model during ScanAgent processing
src/backend/pyproject.toml adds pgvector Python package dependency
1.4 Initial Migration
alembic revision --autogenerate -m "initial_schema" → creates all tables
Migration includes: CREATE EXTENSION IF NOT EXISTS vector; and IVFFlat index on signals.embedding
Seed data script: Insert 8 competitors (ZF/Sachs, Tenneco/Monroe, KYB, KW, FOX, KONI, XGM, GOLD) with aliases and regions
1.5 Development Seed Data Script (src/backend/scripts/seed_dev_data.py)
Purpose: Populate the database with realistic test data for Desktop App development (Phases 7-9). Without this, the entire UI is built against empty tables.

Contents:

8 competitors with full aliases and regions
100 example signals distributed across:
All 8 competitors (10-15 per competitor)
All 3 regions
All 24 signal categories
All 3 priority levels (40 Red, 35 Yellow, 25 Green — weighted toward Red for realistic distribution)
Mix of: recent (last 7 days), last week, last month
10 signals marked as duplicates (with duplicate_of_id links, is_archived=true)
Realistic titles/descriptions in English (aftermarket domain language)
Sample source_urls (2-4 URLs per signal, using placeholder domains)
Sample processing_chain entries showing Scan→Dedup→Score steps
Confidence scores varying from 0.65 to 0.98
Uncertainty markers on ~15% of signals
2 weekly reports (current week + last week)
5 audit log entries (mix of EDIT_SIGNAL, CHANGE_PRIORITY actions)
System settings: default email stakeholders, scan config, scoring weights
2 users: Admin (Emirhan) + Viewer (test viewer)
Usage: python -m src.backend.scripts.seed_dev_data or make seed-dev
Makefile addition: seed-dev target that runs the script against local PostgreSQL

Phase 2: Configuration & Auth
Priority: HIGH — security-first
Complexity: Medium

2.1 Configuration (src/backend/config/)
File	Key Contents
settings.py	Pydantic BaseSettings with: DATABASE_URL, AZURE_KEY_VAULT_URL, BRAVE_API_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, ENTRA_TENANT_ID, ENTRA_CLIENT_ID, AZURE_BLOB_CONNECTION_STRING, AZURE_COMM_SERVICES_CONNECTION_STRING. Uses azure-keyvault-secrets to pull secrets at startup in production, .env locally
logging_config.py	Structured JSON logging, Application Insights integration (optional), correlation ID middleware
azure_clients.py	Lazy-init factory for Azure SDK clients: BlobServiceClient, EmailClient, SecretClient
2.2 Auth Middleware (src/backend/services/auth_service.py)
Component	Purpose
verify_token()	Validates Entra ID JWT (python-jose), checks audience, issuer, expiry
get_current_user()	FastAPI dependency — extracts user from token, upserts in DB
require_admin()	FastAPI dependency — raises 403 if role != ADMIN
require_viewer()	FastAPI dependency — allows ADMIN or VIEWER
2.3 Middleware (src/backend/api/middleware.py)
Middleware	Purpose
Correlation ID	Generates/propagates X-Correlation-ID for signal-chain tracking
Request logging	Logs method, path, status, duration
Error handler	Global exception → ErrorResponse JSON
Phase 3: API Endpoints
Priority: HIGH — Desktop App depends on this
Complexity: Medium-High

3.1 API Router Structure (src/backend/api/)
File	Endpoints
router.py	Main APIRouter, includes all sub-routers with prefixes
signals.py	GET /api/signals (list, filter by competitor/priority/category/region, paginated), GET /api/signals/{id}, PUT /api/signals/{id} (Admin: edit title/category/description/summary/priority — NOT source_urls), GET /api/signals/duplicates (archived duplicates), POST /api/signals/{id}/restore (Admin: restore duplicate), DELETE /api/signals/{id} (Admin: soft-delete/archive)
competitors.py	GET /api/competitors (list all), GET /api/competitors/{id} (with profile), GET /api/competitors/{id}/profile (full profile with all categories and signals)
weekly.py	GET /api/weekly (list reports, paginated), GET /api/weekly/{id} (single report), GET /api/weekly/current (latest week)
settings.py	GET /api/settings (Admin), PUT /api/settings/{key} (Admin), GET /api/settings/stakeholders (Admin: email list)
audit_log.py	GET /api/audit-log (Admin, paginated, filter by action/user/date range)
auth.py	GET /api/auth/me (current user info + role), POST /api/auth/token (optional: for service-to-service)
health.py	GET /api/health (DB connectivity, service status)
3.2 Key API Patterns
All endpoints use Pydantic response models for OpenAPI docs
All mutations create AuditLogEntry via AuditService
Signal edit endpoint enforces source_urls immutability (raises 400 if attempted)
Pagination: ?page=1&per_page=20 with PaginatedResponse
Filtering: query params mapped to SQLAlchemy filters
All endpoints are async def with AsyncSession
Phase 4: Business Services
Priority: HIGH
Complexity: Medium

4.1 Services (src/backend/services/)
File	Key Functions
signal_service.py	get_signals(), get_signal_by_id(), update_signal() (validates immutable fields, creates audit log, appends to processing_chain), get_duplicates(), restore_duplicate(), archive_signal()
competitor_service.py	get_competitors(), get_competitor_profile() (aggregates signals by category), update_profile_summaries()
dedup_service.py	deduplicate_signals(new_signals, existing_signals) → (1) Generate embedding for each new signal via Azure AI Foundry, (2) pgvector cosine similarity query against existing signals (threshold 0.85), (3) Candidates above threshold → LLM confirmation call to verify semantic duplicate, (4) Returns: unique signals + duplicate pairs. Archives duplicates with duplicate_of_id link. Stores embedding in Signal.embedding column
scoring_service.py	score_signal(signal) → SignalPriority — maps category to default priority (from CLAUDE.md matrix), then applies LLM-based contextual scoring, incorporates admin feedback history
alerting_service.py	check_and_send_alerts(new_signals) — filters RED signals, triggers email. send_weekly_summary() — compiles weekly, triggers email
email_service.py	send_email(recipients, subject, html_body) — Azure Communication Services SDK. Uses Jinja2 HTML templates (see Phase 4.2)
audit_service.py	log_action(user_id, action, entity_type, entity_id, old_value, new_value) — creates AuditLogEntry
blob_service.py	upload_report(content, filename) → url, get_report(url) → bytes — Azure Blob Storage
weekly_service.py	generate_weekly_report(week, year) — aggregates signals, generates summary via LLM, stores in DB + Blob
4.2 Email HTML Templates (src/backend/templates/email/)
Problem: The weekly email and red alert emails are key deliverables seen by stakeholders (management). They need proper design, not just raw text. This is a dedicated work item.

Technology: Jinja2 templates rendered server-side. pyproject.toml adds jinja2 dependency.

File	Purpose & Structure
base.html	Base layout: thyssenkrupp branding header (logo placeholder, brand colors), responsive layout (max-width 600px for email clients), footer with disclaimer text, Outlook/Gmail compatible CSS (inline styles)
red_alert.html	Daily Red Signal Alert. Extends base. Sections: (1) "NEUE ROTE SIGNALE" header with red accent bar, (2) For each signal: title, competitor badge, category badge, 2-sentence summary, source links, confidence indicator, (3) "Direkt in CI-MAS öffnen" CTA button. Subject line: [CI-MAS] 🔴 {count} neue kritische Signale — {date}
weekly_summary.html	Weekly Report Email. Extends base. Sections: (1) Week header with date range, (2) Executive Summary (3 bullet points from ReportAgent), (3) Signal Dashboard: table with columns [Competitor, Red, Yellow, Green, Total], (4) Top 5 notable signals with expandable summaries, (5) Trending categories this week, (6) Competitor movement highlights, (7) "Vollständigen Report in CI-MAS ansehen" CTA. Subject line: [CI-MAS] Weekly Report KW{week}/{year} — {signal_count} Signale
test_email.html	Simple test template for email delivery verification
Rendering service (src/backend/services/template_service.py):

render_red_alert(signals: list[Signal]) → str — renders HTML from template + signal data
render_weekly_summary(report: WeeklyReport) → str — renders HTML from template + report data
Jinja2 Environment with autoescape=True for security
Template tests: verify rendering with sample data, check no broken HTML
pyproject.toml addition: jinja2 >= 3.1

Phase 5: LangGraph Agents
Priority: HIGH — core intelligence of the system
Complexity: HIGH

5.1 Agent State & Infrastructure (src/backend/agents/)
File	Purpose
state.py	ScanState(TypedDict): competitor, region, search_queries, raw_results, parsed_signals, deduplicated_signals, scored_signals, processing_log (list of step entries for signal-chain tracking), errors
llm.py	Azure AI Foundry client factory: get_llm(model="gpt-5.2"), get_embedding_model(). All calls go through Azure AI Foundry — NO direct OpenAI
tools.py	LangChain tools: brave_search_tool (Brave Search API wrapper with rate limiting — see 5.5), embed_text_tool, custom tools as needed
5.2 Agent Definitions
File	Agent	Responsibility
scan_agent.py	ScanAgent	Takes competitor + region → generates search queries → calls Brave Search → parses results into raw signal candidates. Logs each step to processing_log. Single responsibility: discovery only
dedup_agent.py	DedupAgent	Takes raw signals + existing DB signals → computes embedding similarity → LLM confirmation for close matches → returns unique + duplicate pairs. Logs decisions to processing_log
score_agent.py	ScoreAgent	Takes deduplicated signals → applies category-based default priority → LLM contextual analysis for edge cases → incorporates admin feedback history → returns scored signals. Marks uncertainty levels
report_agent.py	ReportAgent	Takes week's signals → generates structured weekly summary → key trends, notable signals, competitor movements. Output: structured JSON for storage + HTML for email
5.3 Agent Pipeline (src/backend/agents/pipeline.py)
Function	Purpose
build_daily_scan_graph()	LangGraph StateGraph: ScanAgent → DedupAgent → ScoreAgent → Persist to DB → AlertingService (RED signals). Runs per competitor × per region
build_weekly_report_graph()	LangGraph: Aggregate week signals → ReportAgent → Persist → Email
5.4 Prompt Templates (src/backend/agents/prompts/)
File	Purpose
scan_queries.txt	Template for generating search queries per competitor/region
signal_extraction.txt	Template for parsing raw search results into structured signal candidates
dedup_comparison.txt	Template for LLM-based duplicate confirmation
scoring_analysis.txt	Template for contextual signal prioritization with category rules
weekly_summary.txt	Template for weekly report generation
README.md	Versioning conventions for prompts
5.5 Brave Search Rate Limiting & Query Budget Strategy
Problem: Daily scan = 8 competitors × 3 regions = 24 scan runs. Each generates 3-5 search queries → 72-120 Brave API calls per day. Brave Search API tiers have rate limits (Free: 1 req/sec, 2000/month; Basic: 15 req/sec, 20000/month; Pro: higher).

Implementation (src/backend/services/search_service.py):

Component	Detail
BraveSearchService	Wraps Brave Search API with rate limiting built in
Rate limiter	Token bucket algorithm: configurable max_requests_per_second (default: 5) and max_requests_per_day (default: 500, configurable via SystemSettings)
Backoff strategy	Exponential backoff on 429 responses: 1s → 2s → 4s → 8s → 16s, max 3 retries per query, then skip query and log warning
Query budget	Per scan run: max MAX_QUERIES_PER_COMPETITOR_REGION (default: 5, configurable). Prevents runaway query generation
Daily budget	Global daily cap tracked in memory (reset at midnight UTC). When budget exhausted → log critical warning + alert admin, remaining competitors scanned next day
Inter-query delay	Minimum 200ms between requests (configurable) to stay well within rate limits
Metrics	Log per-scan: queries_used, queries_failed, budget_remaining. Stored in scan job result for monitoring
Config keys in SystemSettings:

brave_max_queries_per_day: 500
brave_max_queries_per_scan_run: 5
brave_requests_per_second: 5
brave_retry_max_attempts: 3
Phase 6: Scheduled Jobs
Priority: HIGH
Complexity: Medium

6.1 Jobs (src/backend/jobs/)
File	Purpose
daily_scan.py	Entry point for Azure Container Apps Job. See error recovery strategy below
weekly_report.py	Entry point for weekly job. Calls generate_weekly_report(), sends summary email via alerting_service.send_weekly_summary()
scheduler.py	(Optional for local dev) APScheduler or simple cron-like runner
6.2 Daily Scan Error Recovery Strategy
Problem: What happens when a competitor scan fails? Silent failures mean missing intelligence. Too-aggressive retries waste API budget.

Architecture (src/backend/models/scan_run.py + daily_scan.py):

New Model: ScanRun

Field	Type	Purpose
id	UUID	PK
competitor_id	FK	Which competitor
region	Enum	Which region
status	Enum	PENDING / RUNNING / SUCCESS / FAILED / SKIPPED
started_at	DateTime	When started
completed_at	DateTime	When finished
signals_found	int	How many new signals
queries_used	int	Brave API queries consumed
error_message	Text	If FAILED: error details
retry_count	int	How many times retried
scan_date	Date	Which daily scan this belongs to
Error Recovery Flow:


1. Daily Scan Job starts
2. For each (competitor, region):
   a. Create ScanRun(status=RUNNING)
   b. Try: run pipeline
   c. Success → ScanRun(status=SUCCESS, signals_found=N)
   d. Failure:
      - If retry_count < 2 → immediate retry (1x)
      - If still fails → ScanRun(status=FAILED, error_message=...)
      - Continue to next competitor (don't stop)
3. After all competitors processed:
   a. Check: any FAILED runs?
   b. If yes → send admin alert email:
      "Daily scan partially failed: [list of failed competitor/region pairs]
       Error: [summary]. These will be retried in tomorrow's scan."
   c. Log summary: X/24 succeeded, Y/24 failed, Z signals total
4. Next day's scan:
   a. Checks for yesterday's FAILED runs
   b. Prioritizes re-scanning failed pairs FIRST (before normal scan)
   c. If a competitor fails 3 days in a row → escalate: admin alert
      with subject "CRITICAL: Persistent scan failure for [Competitor]"
Key decisions:

1 immediate retry per failure (catches transient network issues)
No same-day re-run of the entire job (wastes API budget)
Automatic next-day retry with priority scheduling
3-day failure escalation to admin
ScanRun table provides full observability in the Audit Log / monitoring
Admin can see scan health via GET /api/admin/scan-runs?date=YYYY-MM-DD
New API endpoint:

GET /api/admin/scan-runs — Admin only. Filter by date, competitor, status. Shows scan health dashboard data
Phase 7: Desktop App — Core Infrastructure
Priority: HIGH
Complexity: Medium-High

7.1 MVVM Foundation (src/desktop/ViewModels/)
File	Key Contents
BaseViewModel.cs	Abstract base: implements INotifyPropertyChanged (or uses CommunityToolkit.Mvvm.ObservableObject), SetProperty<T>(), IsLoading property, ErrorMessage property, async command helpers
RelayCommand.cs	ICommand implementation (or use CommunityToolkit.Mvvm.Input.RelayCommand) with async support
MainWindowViewModel.cs	Navigation state, current view, user info, role-based visibility (Admin sections), logout command
7.2 Services (src/desktop/Services/)
File	Key Contents
IApiService.cs + ApiService.cs	Central HttpClient wrapper. Base URL from config. Methods: GetAsync<T>(), PutAsync<T>(), PostAsync<T>(), DeleteAsync(). Includes: retry logic (Polly or manual), auth token injection (Authorization: Bearer), error handling (network errors → user-friendly messages), response deserialization. No caching — always fresh from API
IAuthService.cs + AuthService.cs	MSAL IPublicClientApplication setup. Methods: LoginAsync() → AuthResult, LogoutAsync(), GetTokenSilentlyAsync(), IsAuthenticated, CurrentUser. Config: Entra ID tenant, client ID, redirect URI. Token auto-refresh
INavigationService.cs + NavigationService.cs	Manages current ViewModel in MainWindow ContentControl. NavigateTo<TViewModel>(), GoBack(), navigation history stack
7.3 DI Setup (src/desktop/App.xaml.cs)

ServiceCollection:
  - AddSingleton<IAuthService, AuthService>
  - AddSingleton<IApiService, ApiService>  (HttpClient injected)
  - AddSingleton<INavigationService, NavigationService>
  - AddTransient<MainWindowViewModel>
  - AddTransient<SignalLibraryViewModel>
  - AddTransient<CompetitorProfileViewModel>
  - AddTransient<WeeklyOverviewViewModel>
  - AddTransient<DuplicateArchiveViewModel>
  - AddTransient<SettingsViewModel>
  - AddTransient<AuditLogViewModel>
7.4 Models / DTOs (src/desktop/Models/)
File	Key Contents
SignalDto.cs	Matches SignalResponse from API. Read-only properties. Priority enum
CompetitorDto.cs	Competitor + profile data
WeeklyReportDto.cs	Weekly report summary
AuditLogEntryDto.cs	Audit trail entry
UserDto.cs	Current user info + role
SettingsDto.cs	System settings
PaginatedResult<T>.cs	Generic paginated response wrapper
Enums.cs	SignalPriority, SignalCategory, Region, UserRole — mirror backend enums
Phase 8: Desktop App — Views & ViewModels
Priority: HIGH
Complexity: HIGH (most UI work)

8.1 Styles & Theme (src/desktop/Assets/Styles/)
File	Purpose
Colors.xaml	Brand colors, priority colors: Red (#E53935), Yellow (#FDD835), Green (#43A047), neutrals, backgrounds
Brushes.xaml	SolidColorBrush resources referencing Colors.xaml
Typography.xaml	Font families (Segoe UI Variable), sizes, weights
Controls.xaml	Styled Button, TextBox, ComboBox, DataGrid, ListView, ScrollViewer — Fluent Design (rounded corners, acrylic, reveal highlights)
SignalCard.xaml	Reusable signal card template (colored priority bar, title, competitor, date, category badge)
8.2 Converters (src/desktop/Converters/)
File	Purpose
PriorityToColorConverter.cs	RED → #E53935, YELLOW → #FDD835, GREEN → #43A047
PriorityToBrushConverter.cs	Returns SolidColorBrush for binding
PriorityToTextConverter.cs	Enum → localized display text
BoolToVisibilityConverter.cs	true → Visible, false → Collapsed
InverseBoolToVisibilityConverter.cs	Inverse of above
DateTimeToRelativeConverter.cs	DateTime → "2 hours ago", "Yesterday", etc.
RoleToVisibilityConverter.cs	Admin → Visible (for admin-only sections)
8.3 Views & ViewModels (paired)
View (XAML)	ViewModel	Key Features
SignalLibraryView.xaml	SignalLibraryViewModel.cs	DataGrid/ListView of signals. Filters: competitor, priority, category, region, date range. Sorting. Pagination. Click → detail panel. Admin: inline edit (title, category, description, summary, priority — NOT source_urls). Loading spinner. Empty state
SignalDetailView.xaml	SignalDetailViewModel.cs	Full signal detail: title, description, summary, sources (clickable URLs), processing chain (expandable), priority badge, competitor, region, timestamps. Admin: edit mode toggle
CompetitorProfileView.xaml	CompetitorProfileViewModel.cs	Competitor selector (sidebar or tabs). Per competitor: category sections, each showing related signals. Profile summary per category. Expandable signal cards
WeeklyOverviewView.xaml	WeeklyOverviewViewModel.cs	List of weekly reports (newest first). Click → full report view. Key metrics: signal count by priority, top competitors, trending categories. Report content rendered as formatted text
DuplicateArchiveView.xaml	DuplicateArchiveViewModel.cs	List of archived duplicates. Shows: original signal link, why flagged as duplicate. Admin: Restore button, Delete button (with confirmation dialog). Filters: competitor, date
SettingsView.xaml	SettingsViewModel.cs	Admin only. Email stakeholder list (add/remove emails). Scan configuration. Scoring weight adjustments. Save button with confirmation
AuditLogView.xaml	AuditLogViewModel.cs	Admin only. Chronological log. Filters: action type, user, date range. Columns: timestamp, user, action, entity, old→new value diff
LoginView.xaml	LoginViewModel.cs	MSAL login button, loading state, error display. Auto-redirects to MainWindow on success
8.4 Navigation Shell (MainWindow.xaml)
Left sidebar navigation (hamburger menu style)
Navigation items: Signal Library, Competitors, Weekly Reports, Duplicates, Settings*, Audit Log* (*Admin only, hidden for Viewers)
Top bar: user name, role badge, logout button
Content area: hosts current View via ContentControl bound to NavigationService
Phase 9: Desktop App — Polish & Advanced Features
Priority: MEDIUM
Complexity: Medium

9.1 UX Polish
Loading overlays on all data-fetching operations
Error banners with retry buttons on network failure
"No network connection" overlay when API unreachable
Smooth view transitions (opacity animation)
Keyboard shortcuts: F5 refresh, Ctrl+F search/filter focus
Responsive: minimum window size, adaptive layouts for wide/narrow
9.2 Signal Card Component
Reusable UserControl for signal display
Color-coded left border (Red/Yellow/Green)
Competitor logo/icon
Category badge
Confidence indicator (if uncertainty marked)
Expandable description/summary
9.3 Offline / No-Backend UX Design
Problem: The app is a thin client with zero local state. What happens when the user opens the app and the backend is unreachable? The user must understand the situation immediately and know what to do.

Design decision: The app is completely non-functional without backend. No read-only mode, no stale data, no partial functionality. This is intentional — stale competitive intelligence is worse than no intelligence.

Implementation:

Component	Behavior
App startup	After MSAL auth succeeds, immediately call GET /api/health. If fails → show ConnectionErrorView
ConnectionErrorView.xaml	Full-screen overlay: (1) Large icon (cloud with X), (2) "Keine Verbindung zum CI-MAS Server" heading, (3) Subtext: "Bitte prüfen Sie Ihre Netzwerkverbindung oder kontaktieren Sie den IT-Support.", (4) "Erneut versuchen" button (calls health again), (5) Auto-retry every 30 seconds with countdown indicator, (6) "Details anzeigen" expandable section with error message + server URL for IT support
ApiService	Every API call wraps response in try/catch. On HttpRequestException / timeout: (1) Show in-view error banner (not full-screen — user stays on current view), (2) Banner: "Verbindung unterbrochen. [Erneut versuchen]", (3) After 3 consecutive failures → switch to full ConnectionErrorView
Health check background task	Runs every 60 seconds while app is open. If health check fails after being connected → show non-intrusive toast notification: "Verbindungsprobleme erkannt"
Reconnection	When connection restores: (1) Auto-dismiss error overlays, (2) Refresh current view data, (3) Toast: "Verbindung wiederhergestellt"
No offline caching rationale: Per CLAUDE.md: "Kein lokaler Cache, kein Offline-Modus — App braucht Netzwerk." Stale intelligence data could lead to wrong business decisions. Clean error state is safer than stale data.

9.4 Desktop Auto-Update Mechanism
Problem: Enterprise deployment needs a reliable update path. How does the app discover, download, and install new versions?

Decision: MSIX Sideloading with Azure Blob Update Feed

Why MSIX Sideloading (not Squirrel.Windows):

Native Windows 10/11 support, no custom installer framework
Managed by IT via Intune or Group Policy
Differential updates (only changed blocks downloaded)
Code signing enforced by OS
Clean install/uninstall via Windows Settings
Architecture:

Component	Detail
Update manifest	https://<blob-storage>/updates/latest.json — JSON with: version, download_url, release_notes, min_required_version, sha256_hash
Update check	UpdateService.cs in Desktop App. Checks manifest on app startup + every 4 hours. Compares Assembly.GetExecutingAssembly().GetName().Version with manifest version
Update flow	(1) New version found → non-intrusive banner at top: "Update verfügbar: v{version}. [Jetzt installieren] [Später]", (2) User clicks install → download MSIX from Blob URL → verify SHA256 hash → launch MSIX installer via Process.Start() → app exits, (3) If min_required_version > current → forced update: modal dialog, no "Später" option
Blob Storage structure	/updates/latest.json, /updates/CI-MAS.Desktop.{version}.msix, /updates/release-notes/{version}.md
Build pipeline	make build-desktop → creates MSIX → signs with code-signing cert → uploads to Blob → updates latest.json
Files to create:

File	Purpose
src/desktop/Services/IUpdateService.cs	Interface: CheckForUpdateAsync() → UpdateInfo?, DownloadAndInstallAsync(UpdateInfo)
src/desktop/Services/UpdateService.cs	Implementation: HTTP GET to manifest, version comparison, download + hash verify, launch installer
src/desktop/Models/UpdateInfo.cs	DTO: Version, DownloadUrl, ReleaseNotes, MinRequiredVersion, Sha256Hash
src/desktop/Views/UpdateBannerView.xaml	Non-intrusive top banner component
9.5 MSIX Packaging
File	Purpose
src/desktop/Package.appxmanifest	MSIX manifest: app identity, capabilities (internetClient), visual assets, update settings
src/desktop/CI-MAS.Desktop.Packaging.wapproj	Windows Application Packaging Project
src/desktop/Assets/PackageIcons/	Store logo, badge, splash screen for MSIX (44x44, 150x150, etc.)
Phase 10: Documentation
Priority: MEDIUM — referenced in CLAUDE.md but not yet created
Complexity: Low-Medium

File	Content
docs/concept.md	Overall system concept, business value, user stories, high-level flow
docs/architecture.md	Detailed architecture: component diagram, data flow, sequence diagrams (daily scan, user editing signal, weekly report), deployment topology
docs/signal-model.md	Complete signal data model: all fields, types, constraints, immutability rules, signal-chain tracking format, duplicate handling
docs/api-spec.md	Full OpenAPI spec (or link to auto-generated), endpoint descriptions, auth requirements, error codes, example requests/responses
docs/signal-categories.md	All 24 signal categories with: name, priority level (Red/Yellow/Green), description, example signals, scoring criteria
docs/competitor-profiles.md	Structure of competitor profiles, how signals map to categories, profile update logic
docs/desktop-ui.md	UI/UX design: wireframes (text-based), navigation flow, color system, component library, accessibility considerations
infra/README.md	Azure resource list, deployment steps, environment variables, scaling config
Phase 11: Infrastructure as Code
Priority: MEDIUM — needed for deployment
Complexity: Medium-High

11.1 Bicep Templates (src/infra/)
File	Resources
main.bicep	Orchestrator: params, module calls
modules/container-app.bicep	Container Apps Environment + App (FastAPI backend) + Job (daily scan, weekly report)
modules/postgres.bicep	Azure PostgreSQL Flexible Server, DB, firewall rules, connection string → Key Vault
modules/keyvault.bicep	Key Vault, access policies for Container App managed identity
modules/storage.bicep	Blob Storage account + container for reports
modules/api-management.bicep	APIM instance, API definition, rate limiting policy, Entra ID validation policy
modules/communication-services.bicep	Azure Communication Services for email
modules/entra-app-registration.bicep	App registration for API + Desktop app (or manual step documented)
modules/monitoring.bicep	Application Insights, Log Analytics workspace
parameters/dev.bicepparam	Dev environment parameter values
parameters/prod.bicepparam	Production parameter values
11.2 CI/CD (.github/workflows/)
File	Triggers	Steps
backend-ci.yml	Push/PR to src/backend/**	Lint (ruff), test (pytest), build Docker image, push to ACR (on main)
desktop-ci.yml	Push/PR to src/desktop/**	Build (.NET 8), test (xUnit), package MSIX (on main)
infra-deploy.yml	Manual trigger or push to src/infra/**	Bicep deployment to dev/prod
Phase 12: Integration Testing & End-to-End
Priority: MEDIUM-HIGH
Complexity: Medium

12.1 Backend Tests (tests/backend/)
Directory	Tests
test_api/test_signals.py	CRUD signals, filter/pagination, immutability enforcement, RBAC (admin vs viewer)
test_api/test_competitors.py	List competitors, get profile
test_api/test_weekly.py	List/get weekly reports
test_api/test_settings.py	Admin-only access, CRUD settings
test_api/test_audit_log.py	Admin-only access, filter/pagination
test_api/test_auth.py	Token validation, role extraction, unauthorized access
test_services/test_dedup_service.py	Duplicate detection with mock embeddings
test_services/test_scoring_service.py	Category → priority mapping, edge cases
test_services/test_signal_service.py	Signal CRUD, immutability, audit logging
test_agents/test_scan_agent.py	Mock Brave Search, verify signal extraction
test_agents/test_pipeline.py	End-to-end pipeline with mocked LLM/search
12.2 Desktop Tests (tests/desktop/)
File	Tests
ViewModels/SignalLibraryViewModelTests.cs	Load signals, filter, pagination, edit (admin)
ViewModels/CompetitorProfileViewModelTests.cs	Load profile, navigate categories
Services/ApiServiceTests.cs	HTTP calls with mock handler, retry logic, error handling
Services/AuthServiceTests.cs	MSAL flow mock, token handling
Converters/PriorityToColorConverterTests.cs	All priority → color mappings
Implementation Order (Recommended)

Phase 0  ──→  Phase 1  ──→  Phase 2  ──→  Phase 3  ──→  Phase 4
(Scaffold)    (Models/DB)   (Config/Auth)  (API)         (Services)
                                              │
                                              ▼
Phase 10 ←── Phase 5  ──→  Phase 6  ──→  Phase 12
(Docs)       (Agents)      (Jobs)         (E2E Tests)
                                              │
Phase 7  ──→  Phase 8  ──→  Phase 9          │
(Desktop      (Views/VM)    (Polish)          │
 Core)                         │              │
                               ▼              ▼
                          Phase 11 ──→  PRODUCTION
                          (Infra/CICD)
Parallel tracks possible:

Backend (Phases 0-6) and Desktop Core (Phase 7) can start in parallel after Phase 0
Desktop Views (Phase 8) can start once API contracts (Phase 3) are defined
Documentation (Phase 10) can be written alongside any phase
Infra (Phase 11) can start anytime after Phase 0
Verification Plan
Backend Verification
make lint passes (ruff, no errors)
make test-backend passes (all pytest tests green)
docker-compose up starts FastAPI + PostgreSQL (with pgvector) locally
make migrate applies all migrations (including pgvector extension + vector index)
make seed-dev populates 100 example signals, 8 competitors, 2 weekly reports
API endpoints testable via Swagger UI at /docs
Health endpoint returns 200
GET /api/signals?priority=RED returns filtered results from seed data
pgvector similarity search works: insert two near-identical signals → dedup service detects them
Email template rendering: render_red_alert() and render_weekly_summary() produce valid HTML
Desktop Verification
dotnet build src/desktop/ compiles without warnings
make test-desktop passes (all xUnit tests green)
App launches, shows login screen
After mock/dev auth: navigates to Signal Library
Signal Library shows 100 seed signals with correct Red/Yellow/Green color coding
All views render with Fluent Design styles
Admin-only views (Settings, Audit Log) hidden for Viewer role
Disconnect backend → ConnectionErrorView appears within seconds
Reconnect backend → auto-recovery, data refreshes
Update check: mock manifest with higher version → update banner appears
Integration Verification
Desktop App connects to local FastAPI backend
Signal Library loads signals from API with correct pagination
Admin can edit signal priority → change visible immediately (refresh)
Competitor profile shows aggregated signals per category
Duplicate Archive shows archived signals with restore functionality
No local state persisted after app close (verify: close app, check AppData → nothing)
Scan Pipeline Verification
Run daily scan for one competitor/region with mock Brave Search responses
Verify: signals created in DB with embeddings, processing_chain populated
Verify: duplicate detection works (insert similar signal → gets archived)
Verify: RED signals trigger alert email (check email service mock)
Verify: ScanRun entry created with correct status
Simulate scan failure → verify: error logged, admin alert sent, retry next day prioritized
Critical Constraints Checklist
 Zero local state in Desktop App
 All secrets via Key Vault (never hardcoded)
 Signal source_urls IMMUTABLE
 Signal-chain tracking on every processing step
 Explainability: every assertion traceable to sources
 Type hints everywhere (Python)
 Nullable Reference Types enabled (C#)
 Async/await everywhere (both stacks)
 MVVM strict (no code-behind)
 Fluent Design System
 RBAC: Admin vs Viewer enforced on both backend AND UI
 TLS 1.2+ everywhere
 Conventional Commits with scopes
 pgvector embeddings stored in Signal model (not separate vector DB)
 Brave Search rate limiting with daily budget cap
 Scan failure recovery: immediate retry + next-day priority + 3-day escalation
 Email HTML templates: branded, responsive, Outlook-compatible
 Auto-update mechanism: MSIX via Azure Blob with version manifest
 Offline UX: full ConnectionErrorView with retry, no stale data display
 Dev seed data: 100 signals for UI development