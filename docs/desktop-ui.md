# Desktop App UI/UX Specification

## Overview

The CI-MAS desktop application is a Windows-only WPF app (.NET 8) that serves as a thin client for the CI-MAS backend. It communicates exclusively with the Azure-hosted FastAPI backend via REST API. The app stores **zero local state** -- all data is fetched from and persisted to the central backend.

---

## Design System

### Framework
- **WPF (.NET 8)** with **Fluent Design System** principles
- **MVVM pattern** strictly enforced -- no code-behind in Views (except trivial UI logic)
- **Dependency Injection** via Microsoft.Extensions.DependencyInjection

### Color Palette

| Name | Hex | Usage |
|---|---|---|
| **Primary** | `#003366` | Navigation background, headers, primary buttons |
| **Primary Light** | `#1A5276` | Hover states, secondary elements |
| **Primary Dark** | `#001F3F` | Active states, emphasis |
| **Red (Signal)** | `#E53935` | RED priority signals, urgent indicators |
| **Red Background** | `#FFEBEE` | RED signal card background |
| **Yellow (Signal)** | `#FDD835` | YELLOW priority signals, moderate indicators |
| **Yellow Background** | `#FFFDE7` | YELLOW signal card background |
| **Green (Signal)** | `#43A047` | GREEN priority signals, positive indicators |
| **Green Background** | `#E8F5E9` | GREEN signal card background |
| **Surface** | `#FFFFFF` | Card backgrounds, main content area |
| **Background** | `#F5F5F5` | App background |
| **Text Primary** | `#212121` | Headlines, primary text |
| **Text Secondary** | `#757575` | Secondary text, labels |
| **Border** | `#E0E0E0` | Card borders, dividers |
| **Error** | `#D32F2F` | Error states, validation messages |
| **Success** | `#388E3C` | Success states, confirmations |

### Typography

| Style | Font | Size | Weight | Usage |
|---|---|---|---|---|
| H1 | Segoe UI | 28px | SemiBold | Page titles |
| H2 | Segoe UI | 22px | SemiBold | Section headers |
| H3 | Segoe UI | 18px | SemiBold | Card titles |
| Body | Segoe UI | 14px | Regular | General text |
| Body Small | Segoe UI | 12px | Regular | Secondary info, timestamps |
| Caption | Segoe UI | 11px | Regular | Labels, hints |
| Badge | Segoe UI | 11px | SemiBold | Count badges, status tags |

### Spacing

| Token | Value | Usage |
|---|---|---|
| xs | 4px | Inline element gaps |
| sm | 8px | Tight spacing (badge padding) |
| md | 16px | Standard card padding, element gaps |
| lg | 24px | Section spacing |
| xl | 32px | Page-level padding |

---

## Navigation Structure

### Sidebar Navigation

The app uses a persistent left sidebar for primary navigation. The sidebar is always visible (not collapsible).

```
┌─────────────────────────────────────────────────────────┐
│ ┌───────────┐                                           │
│ │ CI-MAS    │  ┌─────────────────────────────────────┐  │
│ │ [Logo]    │  │                                     │  │
│ │           │  │         MAIN CONTENT AREA            │  │
│ ├───────────┤  │                                     │  │
│ │           │  │  (Determined by selected nav item)  │  │
│ │ Signals   │◄─│                                     │  │
│ │           │  │                                     │  │
│ │ Competi-  │  │                                     │  │
│ │ tors      │  │                                     │  │
│ │           │  │                                     │  │
│ │ Weekly    │  │                                     │  │
│ │           │  │                                     │  │
│ │ Dupli-    │  │                                     │  │
│ │ cates     │  │                                     │  │
│ │           │  │                                     │  │
│ ├───────────┤  │                                     │  │
│ │ ADMIN     │  │                                     │  │
│ │           │  │                                     │  │
│ │ Settings  │  │                                     │  │
│ │           │  │                                     │  │
│ │ Audit Log │  │                                     │  │
│ ├───────────┤  │                                     │  │
│ │           │  │                                     │  │
│ │ [User]    │  │                                     │  │
│ │ [Logout]  │  │                                     │  │
│ └───────────┘  └─────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Navigation Items

| Item | Icon | View | Roles | Badge |
|---|---|---|---|---|
| Signal Library | List icon | `SignalLibraryView` | Admin, Viewer | Total active signal count |
| Competitors | Building icon | `CompetitorProfileView` | Admin, Viewer | -- |
| Weekly | Calendar icon | `WeeklyOverviewView` | Admin, Viewer | -- |
| Duplicates | Copy icon | `DuplicateArchiveView` | Admin, Viewer | Duplicate count |
| Settings | Gear icon | `SettingsView` | Admin only | -- |
| Audit Log | Clipboard icon | `AuditLogView` | Admin only | -- |

**Admin-only items** are hidden (not just disabled) for Viewer-role users.

---

## Views

### 1. LoginView

The first screen users see before authentication.

```
┌─────────────────────────────────────────┐
│                                         │
│                                         │
│           ┌───────────────┐             │
│           │   CI-MAS      │             │
│           │   [Logo]      │             │
│           │               │             │
│           │ Competitive   │             │
│           │ Intelligence  │             │
│           │               │             │
│           │ ┌───────────┐ │             │
│           │ │ Sign in   │ │             │
│           │ │ with      │ │             │
│           │ │ Microsoft │ │             │
│           │ └───────────┘ │             │
│           │               │             │
│           │ thyssenkrupp  │             │
│           │ Automotive    │             │
│           └───────────────┘             │
│                                         │
└─────────────────────────────────────────┘
```

- Single "Sign in with Microsoft" button triggers MSAL authentication flow
- Entra ID login dialog opens in system browser (MSAL default)
- On success: token stored in MSAL cache (in-memory only), navigate to SignalLibraryView
- On failure: error message displayed inline

---

### 2. SignalLibraryView

The primary view. Displays all active signals in a filterable, paginated list.

```
┌─────────────────────────────────────────────────────────────────┐
│  Signal Library                                    142 signals  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Filters:                                                  │   │
│  │ [Competitor ▼] [Priority ▼] [Category ▼] [Region ▼]     │   │
│  │ [Date from ___] [Date to ___] [Search ____________] [Go] │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ ● ZF acquires SuspensionTech GmbH              RED      │   │
│  │   M&A | Europe | 2026-02-10 | Confidence: 92%           │   │
│  │   ZF Group has announced the acquisition of...           │   │
│  │   Sources: [example.com] [reuters.com]                   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ ● Tenneco Q4 revenue beats expectations        YELLOW    │   │
│  │   Revenue & Growth | North America | 2026-02-09          │   │
│  │   Tenneco reported aftermarket revenue of...             │   │
│  │   Sources: [tenneco.com] [bloomberg.com]                 │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ ● KYB adds 150 new part numbers               GREEN     │   │
│  │   Product Portfolio | Asia | 2026-02-08                  │   │
│  │   KYB Corporation has expanded its catalog...            │   │
│  │   Sources: [kyb.com]                                     │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  [< Prev]  Page 1 of 8  [Next >]                               │
└─────────────────────────────────────────────────────────────────┘
```

**Signal Card Components:**
- Priority color dot (left border or dot indicator)
- Signal title (bold, clickable to expand/detail)
- Category badge, Region badge, Date
- Confidence score (shown as percentage)
- Summary text (truncated to 2 lines, expandable)
- Source URL links (clickable, open in system browser)
- **Admin only:** Edit button (pencil icon) on hover

**Signal Card Colors:**
- RED signals: Left border `#E53935`, background `#FFEBEE`
- YELLOW signals: Left border `#FDD835`, background `#FFFDE7`
- GREEN signals: Left border `#43A047`, background `#E8F5E9`

**Signal Edit Dialog (Admin only):**
- Modal dialog opened from signal card
- Editable fields: Title, Summary, Description, Category (dropdown), Priority (dropdown), Admin Notes
- Read-only fields: Source URLs (displayed but not editable), Created At, Processing Chain
- Save button triggers `PATCH /api/signals/{id}`
- Cancel button discards changes
- Source URL immutability is visually reinforced (grayed out, lock icon, tooltip: "Source URLs are immutable")

---

### 3. CompetitorProfileView

Displays a competitor's profile with signals organized by category.

```
┌─────────────────────────────────────────────────────────────────┐
│  Competitors                                                    │
│                                                                 │
│  ┌────────────┐  ┌──────────────────────────────────────────┐  │
│  │ ZF      87 │◄─│  ZF Group                                │  │
│  │ Tenneco 65 │  │  Aliases: Sachs, ZF Aftermarket          │  │
│  │ KYB     52 │  │  Signals: 87 (12 Red, 34 Yellow, 41 Grn)│  │
│  │ KW      23 │  │                                          │  │
│  │ FOX     31 │  │  ─── RED CATEGORIES ──────────────────── │  │
│  │ KONI    18 │  │                                          │  │
│  │ XGM     12 │  │  ┌──────────────────────────────────┐    │  │
│  │ GOLD     9 │  │  │ M&A                          5   │    │  │
│  │            │  │  │ ● ZF acquires SuspensionTech     │    │  │
│  │            │  │  │ ● ZF in talks with Korean firm   │    │  │
│  │            │  │  │ [Show all 5]                      │    │  │
│  │            │  │  └──────────────────────────────────┘    │  │
│  │            │  │                                          │  │
│  │            │  │  ┌──────────────────────────────────┐    │  │
│  │            │  │  │ Factory Construction          3   │    │  │
│  │            │  │  │ ● ZF investing EUR 200M Poland   │    │  │
│  │            │  │  │ [Show all 3]                      │    │  │
│  │            │  │  └──────────────────────────────────┘    │  │
│  │            │  │                                          │  │
│  │            │  │  ─── YELLOW CATEGORIES ────────────────  │  │
│  │            │  │                                          │  │
│  │            │  │  ┌──────────────────────────────────┐    │  │
│  │            │  │  │ Revenue & Growth              8   │    │  │
│  │            │  │  │ ● ZF aftermarket Q4 up 8%        │    │  │
│  │            │  │  │ [Show all 8]                      │    │  │
│  │            │  │  └──────────────────────────────────┘    │  │
│  │            │  │                                          │  │
│  │            │  │  ─── GREEN CATEGORIES ─────────────────  │  │
│  │            │  │  ...                                      │  │
│  └────────────┘  └──────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

**Layout:**
- Left panel: Competitor list with signal count badges
- Right panel: Selected competitor's profile
- Categories grouped by priority level (RED, YELLOW, GREEN)
- Each category card shows signal count and latest signals (max 5 preview)
- "Show all" link navigates to SignalLibraryView pre-filtered for that competitor + category

---

### 4. WeeklyOverviewView

Displays weekly intelligence reports.

```
┌─────────────────────────────────────────────────────────────────┐
│  Weekly Reports                                                 │
│                                                                 │
│  ┌────────────┐  ┌──────────────────────────────────────────┐  │
│  │ W06 2026 ◄─│──│  Week 06 (Feb 3 - Feb 9, 2026)          │  │
│  │ W05 2026   │  │                                          │  │
│  │ W04 2026   │  │  Executive Summary                       │  │
│  │ W03 2026   │  │  ────────────────                        │  │
│  │ W02 2026   │  │  This week saw increased M&A activity    │  │
│  │ W01 2026   │  │  in the European aftermarket, led by     │  │
│  │            │  │  ZF's acquisition of SuspensionTech...   │  │
│  │            │  │                                          │  │
│  │            │  │  Signals: 45 total                       │  │
│  │            │  │  ● 6 Red  ● 18 Yellow  ● 21 Green       │  │
│  │            │  │                                          │  │
│  │            │  │  Competitor Highlights                    │  │
│  │            │  │  ──────────────────────                   │  │
│  │            │  │  ZF: Major acquisition; new factory...   │  │
│  │            │  │  Tenneco: Q4 beat; Monroe relaunch...    │  │
│  │            │  │  KYB: 12% growth in Asia...              │  │
│  │            │  │                                          │  │
│  │            │  │  [Open Full Report in Browser]           │  │
│  └────────────┘  └──────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Left panel: List of weekly reports (most recent first)
- Right panel: Selected report content
- Executive summary displayed prominently
- Signal statistics with color indicators
- Per-competitor highlights
- "Open Full Report" button opens HTML report from Blob Storage in system browser

---

### 5. DuplicateArchiveView

Displays signals that were detected as duplicates during deduplication.

```
┌─────────────────────────────────────────────────────────────────┐
│  Duplicate Archive                                  28 items    │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ "ZF buys suspension startup"                             │   │
│  │  Duplicate of: "ZF acquires SuspensionTech GmbH"        │   │
│  │  Similarity: 91% | Detected: 2026-02-10                 │   │
│  │  [View Original]  [Restore] (Admin)  [Delete] (Admin)   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ "Tenneco Q4 earnings strong"                             │   │
│  │  Duplicate of: "Tenneco Q4 revenue beats expectations"   │   │
│  │  Similarity: 87% | Detected: 2026-02-09                 │   │
│  │  [View Original]  [Restore] (Admin)  [Delete] (Admin)   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  [< Prev]  Page 1 of 2  [Next >]                               │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Shows duplicate signal title and the original signal it was matched against
- Similarity score displayed as percentage
- "View Original" navigates to the original signal
- "Restore" button (Admin only) calls `POST /api/signals/{id}/restore`
- "Delete" button (Admin only) calls `DELETE /api/signals/{id}` with confirmation dialog
- Viewers see the archive read-only (no Restore/Delete buttons)

---

### 6. SettingsView (Admin Only)

Configuration panel for system settings.

```
┌─────────────────────────────────────────────────────────────────┐
│  Settings                                          Admin Only   │
│                                                                 │
│  Stakeholder Email List                                         │
│  ──────────────────────                                         │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ emirhan.kavakpinar@thyssenkrupp-automotive.com      [x]  │   │
│  │ john.doe@thyssenkrupp-automotive.com                [x]  │   │
│  │                                                          │   │
│  │ [Add email: ______________________________ ] [+ Add]     │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  Scan Configuration                                             │
│  ──────────────────                                             │
│  Schedule: Daily at 06:00 UTC                                   │
│  Dedup Threshold: 0.85                                          │
│  Weekly Report Day: Monday                                      │
│                                                                 │
│  [Save Changes]                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

### 7. AuditLogView (Admin Only)

Displays all admin actions with filtering.

```
┌─────────────────────────────────────────────────────────────────┐
│  Audit Log                                         Admin Only   │
│                                                                 │
│  Filters: [User ▼] [Action ▼] [Entity ▼] [Date from] [to]    │
│                                                                 │
│  ┌────────┬──────────────┬──────────────┬───────────────────┐  │
│  │ Time   │ User         │ Action       │ Details           │  │
│  ├────────┼──────────────┼──────────────┼───────────────────┤  │
│  │ 09:30  │ emirhan.k... │ signal_edit  │ Priority RED →    │  │
│  │ Feb 10 │              │              │ YELLOW, Category  │  │
│  │        │              │              │ M&A → JV          │  │
│  ├────────┼──────────────┼──────────────┼───────────────────┤  │
│  │ 14:20  │ emirhan.k... │ setting_     │ Added email to    │  │
│  │ Feb 09 │              │ change       │ stakeholder list  │  │
│  ├────────┼──────────────┼──────────────┼───────────────────┤  │
│  │ 06:02  │ system       │ scan_        │ Daily scan        │  │
│  │ Feb 09 │              │ complete     │ completed: 45     │  │
│  │        │              │              │ signals, 8 dupes  │  │
│  └────────┴──────────────┴──────────────┴───────────────────┘  │
│                                                                 │
│  [< Prev]  Page 1 of 4  [Next >]                               │
└─────────────────────────────────────────────────────────────────┘
```

**Features:**
- Table layout with columns: Timestamp, User, Action, Details
- Expandable rows to see full before/after state as JSON
- Filterable by user, action type, entity type, date range
- Paginated (50 items per page)

---

### 8. ConnectionErrorView

Displayed when the backend API is unreachable.

```
┌─────────────────────────────────────────┐
│                                         │
│                                         │
│           ┌───────────────┐             │
│           │               │             │
│           │  [Cloud icon  │             │
│           │   with X]     │             │
│           │               │             │
│           │ Connection    │             │
│           │ Error         │             │
│           │               │             │
│           │ Unable to     │             │
│           │ reach the     │             │
│           │ CI-MAS server │             │
│           │               │             │
│           │ Retrying in   │             │
│           │ 15 seconds... │             │
│           │               │             │
│           │ [Retry Now]   │             │
│           └───────────────┘             │
│                                         │
└─────────────────────────────────────────┘
```

**Behavior:**
- Shown automatically when any API call fails due to network error or 503
- Auto-retry with exponential backoff: 5s, 15s, 30s, 60s
- Countdown timer visible to user
- "Retry Now" button for manual retry
- On successful reconnection: navigate back to previous view, refresh data
- No data is cached or shown from a previous session (zero local state principle)

---

## MVVM Architecture

### ViewModels

| ViewModel | View | Responsibilities |
|---|---|---|
| `LoginViewModel` | LoginView | MSAL auth flow, token management |
| `MainViewModel` | MainWindow | Navigation state, current user, role |
| `SignalLibraryViewModel` | SignalLibraryView | Signal list, filters, pagination, edit |
| `CompetitorProfileViewModel` | CompetitorProfileView | Competitor list, selected profile |
| `WeeklyOverviewViewModel` | WeeklyOverviewView | Report list, selected report |
| `DuplicateArchiveViewModel` | DuplicateArchiveView | Duplicate list, restore/delete |
| `SettingsViewModel` | SettingsView | Settings CRUD |
| `AuditLogViewModel` | AuditLogView | Log entries, filters |
| `ConnectionErrorViewModel` | ConnectionErrorView | Retry logic, countdown |

### Services

| Service | Responsibility |
|---|---|
| `IApiService` | Central HTTP client. All API calls go through this. Handles auth headers, retry, error mapping. |
| `IAuthService` | MSAL wrapper. Login, logout, token acquisition, token refresh. |
| `INavigationService` | View navigation. Manages current view state in MainViewModel. |
| `IDialogService` | Modal dialogs (edit signal, confirmation, error). |

### Key Patterns

1. **All API calls are async** -- never block the UI thread
2. **Loading states** -- every ViewModel has `IsLoading` and `ErrorMessage` properties
3. **Error handling** -- API errors are caught in the ViewModel and displayed inline or via dialog
4. **ICommand** -- RelayCommand/DelegateCommand for all button bindings
5. **ObservableCollection** -- for all list-bound data
6. **INotifyPropertyChanged** -- on all bindable properties
7. **No code-behind** -- all logic in ViewModels, Views are pure XAML

### API Service Contract

```csharp
public interface IApiService
{
    // Signals
    Task<SignalListResponse> GetSignalsAsync(SignalFilter filter, CancellationToken ct = default);
    Task<SignalResponse> GetSignalAsync(Guid signalId, CancellationToken ct = default);
    Task<SignalResponse> UpdateSignalAsync(Guid signalId, SignalUpdateRequest request, CancellationToken ct = default);
    Task<SignalListResponse> GetDuplicatesAsync(int page, int perPage, CancellationToken ct = default);
    Task<SignalResponse> RestoreSignalAsync(Guid signalId, CancellationToken ct = default);
    Task DeleteSignalAsync(Guid signalId, CancellationToken ct = default);

    // Competitors
    Task<List<CompetitorResponse>> GetCompetitorsAsync(CancellationToken ct = default);
    Task<CompetitorProfileResponse> GetCompetitorProfileAsync(string slug, CancellationToken ct = default);

    // Weekly
    Task<WeeklyListResponse> GetWeeklyReportsAsync(int page, int perPage, CancellationToken ct = default);
    Task<WeeklyReportResponse> GetLatestWeeklyReportAsync(CancellationToken ct = default);

    // Settings (Admin)
    Task<List<SettingResponse>> GetSettingsAsync(CancellationToken ct = default);
    Task<SettingResponse> UpdateSettingAsync(string key, object value, CancellationToken ct = default);

    // Audit Log (Admin)
    Task<AuditLogListResponse> GetAuditLogAsync(AuditLogFilter filter, CancellationToken ct = default);

    // Auth
    Task<UserResponse> GetCurrentUserAsync(CancellationToken ct = default);

    // Health
    Task<HealthResponse> CheckHealthAsync(CancellationToken ct = default);
}
```

---

## Responsive Layout

The app supports window resizing with minimum dimensions and adaptive layouts:

| Window Size | Layout Adaptation |
|---|---|
| **Minimum** (1024x768) | Sidebar collapses to icons only, content area uses full width |
| **Normal** (1280x800+) | Full sidebar with text labels, standard content layout |
| **Large** (1920x1080+) | Wider content area, more signals visible per page |

### Sidebar Behavior
- Below 1100px width: Sidebar shows icons only (tooltip on hover for labels)
- Above 1100px width: Sidebar shows icons + text labels
- Sidebar width: 220px (full) / 56px (collapsed)

---

## Accessibility

- All interactive elements are keyboard-navigable (Tab order)
- Focus indicators on all controls
- High-contrast mode support via system settings
- Screen reader support via AutomationProperties
- Minimum touch target size: 36x36px
- Color is never the sole indicator (priority also shown as text badge)
