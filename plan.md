# Bijli Buddy AI — Technical Implementation Plan

## 1. Plan Metadata

| Field | Value |
| --- | --- |
| Project | Bijli Buddy AI |
| Created | 2026-12-25 |
| Plan version | 1.0 |
| Functional baseline | [spec.md v1.0](spec.md) |
| Engineering baseline | [AGENTS.md](AGENTS.md) |
| Original requirements | [Project_Brief.md](Project_Brief.md) |
| Implementation status | Planned. Compatibility choices and contract examples are design inputs pending implementation verification. |

## 2. Technical Summary

Build a local React single-page app and a single-worker FastAPI service. Pin runtime dependencies, configure Vite to proxy relative /api requests, and keep saved household data in a single SQLite file. FastAPI and the assistant share deterministic Python services. This lets the team verify estimates, ranked savings, and outage reminders before configuring OpenAI.

| Decision | Rationale |
| --- | --- |
| React local state, one shared household hook, and native Fetch | Seven views share one household. A client state library and server-side rendering would add setup and synchronization work. |
| Short SQLite transactions, one writer at a time, and a monotonic household revision | SQLite fits local persistence. Revisions catch stale reviews and transactions make whole-list updates and resets atomic. |
| Decimal arithmetic and Karachi time normalization in Python | The same inputs give the same results through REST, the UI and tools. Named local dates and half-open intervals support overnight and exact-boundary tests. |
| One bounded LangGraph with typed read-only tools | Local routing handles common requests. A provider port isolates model calls and makes fallback and tests independent of credentials. |
| One scheduler job and browser polling | Persist actual reminder events in SQLite, reconcile after changes and restarts, and show in-app reminders even without browser notification permission. |
| Separate consented, memory-only vision flow | Photo handling has its own validation, privacy and call budget. The bill form remains usable without extraction. |

## 3. Technical Context

- **Runtime baseline** — Python 3.11 and a tested 3.12 environment where available, with 3.11 as the minimum. Use modern JavaScript JSX and ESM on Node.js 22.12+ in the Node 22 line, npm, React 19, Vite 8 and Tailwind CSS 4. The exact tested versions go in dependency files and README during implementation. [Vite 8 runtime requirements](https://v8.vite.dev/guide/)
- **Server and storage** — FastAPI, Uvicorn, Pydantic 2, Python sqlite3, a single SQLite file, and four local JSON datasets. Require the SQLite features listed in §11 and validate them on the target Python builds. Use ZoneInfo with tzdata for Windows and Linux.
- **AI and background work** — LangChain tools, LangGraph 1.x, langchain-openai, OpenAI as the sole external AI dependency, and APScheduler 3.x. Boot, browsing, core features, and manual bills require no provider network access.
- **Environment** — Localhost, Windows PowerShell or Linux shell, modern desktop/mobile browser layouts, one backend worker, and one local frontend origin. A phone-sized preview can use the same local browser; remote device hosting is outside scope.
- **Performance** — Serve shared read-only snapshots with short connections. Bound thumbnail decoding, model calls and prompt context. Use one serialized reminder poll per tab, coalesce scheduler jobs, debounce preview requests, and cancel obsolete read requests. No page-latency or uptime target is introduced.
- **Verification** — Pytest and httpx, temporary file-backed SQLite, fixed Karachi clocks, controlled OpenAI adapters, browser workflow checks and Vite build verification. Automated tests have no live model calls.

## 4. Engineering Guidelines Compliance

| AGENTS.md rule | Implementation decision |
| --- | --- |
| Brief, spec and plan hierarchy; incremental workflow | Scope and acceptance come from the brief and spec. Exact file layout and contracts here implement them. Five runnable gates in §20 precede task breakdown. |
| Approved stack and simple modular design | Use the named frontend and backend stacks. The Vite React plugin and Recharts React peer are supporting packages for already approved frameworks. No extra framework, database, auth layer, hosted service, or paid API is needed. |
| Same business rules from all entry points | Route adapters and tools call the same typed services. Rates, schedules and edits come from SQLite. Seed JSON is used at initialization and restore, with presets read-only. |
| Naming, validation and async boundaries | Use PascalCase JSX components and Pydantic models, snake_case Python, camelCase JS utilities and hooks, and one service validation path. Offload blocking DB/image work or use synchronous route handlers. |
| Agent boundaries and truthfulness | One graph, no write tools, structured proposals, actual invocation trace, model limits, genuine local fallback and UI approval. See §14. |
| Frontend behavior | Use source labels, accessible charts and statuses, loading/empty/error states, responsive navigation and RTL Urdu. Only publish confirmed state or visibly temporary results. |
| REST and persistence | Use /api, named Pydantic models, timestamp offsets, numeric JSON, short prepared queries, and atomic revision-sensitive saves. Details in §§10–12. |
| Privacy and configuration | Keep server-side credentials, strict localhost origins, no image spooling, no private trace content, and no provider transfer from bill review without consent. |
| Testing, setup and definition of done | Plan maps all requirements to verification, includes both shells, and requires actual builds, browser smoke checks and evidence at handoff. |

No engineering exception is required. §12 preserves the documented paths and payload keys and defines supporting wire details for the approved UI and recovery behavior. Review-sensitive writes use action/precondition headers, bill-save retries can use an idempotency header, and successful responses carry typed chat cards and bill-history comparisons. A known area with no schedule returns a successful missing-state response; an unknown area returns 404. Bill comparisons use absolute differences with direction, and only the percentage depends on a positive prior value.

## 5. High-Level System Architecture

### System components

~~~mermaid
flowchart LR
    User["Household user"] --> React["React pages and shared hooks"]
    React --> Fetch["Fetch API client"]
    Fetch --> Proxy["Vite localhost API proxy"]
    Proxy --> API["FastAPI routes and Pydantic"]
    API --> Services["Python business services"]
    API --> Graph["LangGraph assistant"]
    Graph --> Tools["Typed read-only LangChain tools"]
    Tools --> Services
    Graph --> Provider["Lazy OpenAI adapter"]
    API --> Vision["Consented image validation"]
    Vision --> Provider
    Provider --> OpenAI["OpenAI API"]
    Services --> DB["SQLite household and reminder events"]
    Seeds["Local JSON datasets"] --> DB
    Job["APScheduler reconciliation"] --> Services
    React --> Toast["In-app toast"]
    React --> Browser["Browser Notifications API"]
~~~

### Request and response flow

~~~mermaid
sequenceDiagram
    participant UI as React page and hook
    participant PX as Vite API proxy
    participant API as FastAPI route
    participant S as Python service
    participant DB as SQLite
    UI->>PX: Relative API request with typed fields
    PX->>API: Forward method and path
    API->>API: Validate fields and request context
    API->>S: Invoke service with clock and inputs
    alt Computation or read
        S->>DB: Read one coherent snapshot
        S-->>API: Verified result
    else Confirmed write
        S->>DB: Begin transaction and check revision where required
        DB-->>S: Commit result or roll back
        S-->>API: Saved state or typed error
    end
    API-->>PX: JSON response and status
    PX-->>UI: Fetch result
    UI->>UI: Publish result or show recovery; refresh after writes
~~~

### Dynamic outage replanning

~~~mermaid
flowchart TD
    Start["Outage changes for the selected date"] --> Saved{"Saved edit or temporary simulation?"}
    Saved -->|Saved edit| Persist["Validate revision and commit normalized windows"]
    Persist --> Reminders["Reconcile real reminder events in the same transaction"]
    Reminders --> Plan["Read tasks, windows and previous placements"]
    Saved -->|Simulation| Temp["Add a temporary window in request memory"]
    Temp --> Plan
    Plan --> Normalize["Merge dated intervals and include overnight spillover"]
    Normalize --> Keep["Retain elapsed and valid future placements; flag interruptions"]
    Keep --> Slots["Schedule remaining tasks in priority order"]
    Slots --> Result["Show old and new slots, warnings, and unplaced tasks"]
    Result --> Undo["Undo a simulation by restoring the saved baseline"]
~~~

The database relationship, agent workflow and bill image workflow diagrams are in §§11, 14 and 16, alongside the corresponding contracts.

## 6. Technology Stack and Dependencies

“npm manifest” means add to the local frontend manifest and lock with npm install during implementation, then verify npm ci. “pip manifest” means install from backend/requirements.txt into .venv, resolve compatible versions together, run pip check, then record the versions tested. Baseline ranges are selection guidance. Pin resolved versions after verification.

| Package or capability | Status and installation | Purpose, compatibility and configuration |
| --- | --- | --- |
| react, react-dom | Required runtime, npm manifest | Matching React 19 patch versions. createRoot with StrictMode; effects tolerate cleanup and restart. |
| vite, @vitejs/plugin-react | Required build/dev, npm manifest | Vite 8 with React plugin 6 and Node 22.12+; ESM JSX, Fast Refresh and local proxy configuration. Compiler is unnecessary. [Vite React plugin compatibility](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react/package.json) |
| tailwindcss, @tailwindcss/vite | Required build, npm manifest | Match Tailwind 4 versions supporting selected Vite 8 patch; load both in the local CSS/Vite setup. [Tailwind Vite setup](https://tailwindcss.com/docs/installation/using-vite) |
| lucide-react | Required runtime, npm manifest | Use per-icon named imports with a compatible React peer. Decorative icons are aria-hidden. |
| recharts, react-is | Required runtime, npm manifest | Recharts 3 with react-is matching React 19 exactly; use a responsive container and an independent text breakdown. [Recharts installation and peer versions](https://www.npmjs.com/package/recharts) |
| Fetch, Intl, URL, Notifications API | Required browser capabilities, except Notifications | Native APIs. Enable browser notifications only when supported and permitted. No browser networking package. |
| fastapi, pydantic | Required runtime, pip manifest | Select recent FastAPI release with Pydantic 2 support; declare request/response models and common validation error handler. |
| uvicorn | Required runtime, pip manifest | Plain Uvicorn is sufficient; one worker bound to 127.0.0.1:8000. |
| python-dotenv | Required runtime, pip manifest | Locates backend/.env explicitly, with process environment taking precedence. File itself is optional. |
| python-multipart | Required upload runtime, pip manifest | Use the streaming parser public API for the consented image route. Pin a maintained compatible release and test malformed and chunked bodies. [Python Multipart streaming documentation](https://multipart.fastapiexpert.com/) |
| Pillow | Required upload runtime, pip manifest | Verify JPEG, PNG, WebP decoding on both platforms; implement §16 bounds and metadata stripping. |
| tzdata | Required runtime, pip manifest | Supports Asia/Karachi with ZoneInfo on hosts lacking IANA tzdata, including Windows. |
| APScheduler | Required runtime, pip manifest | Select 3.11-compatible 3.x, keep <4, use BackgroundScheduler, memory job store, single repeating job and SQLite business-event persistence. [APScheduler 3.x user guide](https://apscheduler.readthedocs.io/en/3.x/userguide.html) |
| langchain, langchain-openai, langgraph | Required for the delivered AI integration, pip manifest | Select compatible 1.x releases and a shared langchain-core resolution on Python 3.11. Import the resolved tool and graph APIs, run a no-network structured-output smoke test and keep clients lazy. [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api) |
| OpenAI API | Optional runtime integration, provider configuration | OPENAI_API_KEY, OPENAI_MODEL, OPENAI_VISION_MODEL and AI_ENABLED. Only this external API may incur usage charges. [ChatOpenAI integration](https://docs.langchain.com/oss/python/integrations/chat/openai) |
| pytest, httpx | Required for verification, pip manifest | Pin compatible versions with FastAPI's test client and Python baseline. Use doubles and temporary db paths in tests. |
| sqlite3, decimal, datetime, zoneinfo, json, uuid, asyncio, logging | Required Python standard library | Local storage, arithmetic, clocks, serialization, stable IDs, offloading coordination and logging. No separate database driver install. |

## 7. Complete Project Directory Structure

Paths are relative to the repository root. This tree is the delivery layout, with runtime files such as .env and the SQLite file ignored.

~~~text
AGENTS.md
Project_Brief.md
spec.md
plan.md
tasks.md                              # later SDD task breakdown
README.md                             # tested setup and judge demo
.gitignore
backend/
  main.py                             # FastAPI entry point, app factory and lifespan
  routes.py                           # all /api adapters and multipart request boundary
  config.py                           # typed env config, rooted paths and defaults
  schemas.py                          # public Pydantic contracts and reusable validators
  db.py                               # schema initialization, snapshots and prepared queries
  requirements.txt
  .env.example
  data/
    appliances.json                   # suggested presets
    schedules.json                    # fictional areas and repeating demo windows
    tariffs.json                      # flat demo assumptions and provenance
    demo.json                         # household, active rows, task and reminder defaults
  services/
    __init__.py
    household.py                      # reads, confirmed edits, approval checks and restore
    energy.py                         # estimates, ranked savings and what-if
    budget.py                         # reverse planning and proposal rederivation
    outages.py                        # cyclic normalization and dated views
    planner.py                        # slot generation and dynamic replanning
    reminders.py                      # settings, scheduler reconciliation and event acks
    bills.py                          # safe image preparation, confirmed bills and comparison
  agents/
    __init__.py
    state.py                          # typed inputs, graph state, result and action variants
    graph.py                          # supervisor, role execution, local rules and rendering
    tools.py                          # structured read-only service adapters
    provider.py                       # ChatOpenAI clients, budgets and typed provider failures
  tests/
    conftest.py                       # app, temp DB, fixed clock, fake provider, datasets
    test_energy_budget.py
    test_outages_planner.py
    test_reminders.py
    test_bills.py
    test_api.py
    test_graph.py
frontend/
  package.json
  package-lock.json
  vite.config.js
  index.html
  src/
    main.jsx                          # React mount
    App.jsx                           # shell, shared hooks, navigation and restore
    api.js                            # all Fetch requests and error normalization
    formatters.js                     # Rs., kWh, Karachi wall clock and labels
    styles.css                        # Tailwind import, tokens, accessibility and layout
    hooks/
      useHousehold.js                 # canonical state, mutation, refresh and derived results
      useDailyPlan.js                 # baseline slots and temporary simulation coordination
      useReminders.js                 # polling, permissions, deduplication and ack
    components/
      AppShell.jsx                    # responsive navigation and main landmark
      AsyncState.jsx                  # loading, empty, error and retry UI
      ErrorBoundary.jsx               # recoverable render failure
      ConfirmDialog.jsx               # controlled accessible confirmation surface
      ToastRegion.jsx                 # feedback and reminder announcements
      CostBreakdown.jsx               # Recharts graph and text alternatives
      BudgetPlanner.jsx               # shared budget review and Apply behavior
      AgentActivity.jsx               # real tool names and public outcomes
    pages/
      OverviewPage.jsx
      OutagesPage.jsx
      AppliancesPage.jsx
      SavingsPage.jsx
      DailyPlanPage.jsx
      BillReviewPage.jsx
      AssistantPage.jsx
~~~

Run Uvicorn and pytest from backend so main, services and agents have one import root. Keep related page-only controls beside their page until reuse justifies a shared component. Keep all routes in the single API router and all SQL in db.py. Add tests to the named domain module that owns the behavior.

## 8. Frontend Architecture

- Mount App under ErrorBoundary. App owns the hash navigation and calls useHousehold, useDailyPlan, and useReminders at shell level. AppShell renders a desktop sidebar or compact mobile navigation, ToastRegion, and the selected page. Use a fixed seven-entry route map and browser history with semantic anchors. Default and unknown hash open Overview. Move focus to the new heading on navigation.
- **Canonical state** — useHousehold keeps the last successful Household and health. For a grouped refresh, bracket independent derived reads with household revision reads; if the revision changes, discard the group and refetch. Use request sequence IDs so an older response cannot replace a newer result. All writes use the saved revision where required, prevent duplicate in-flight submits, and refresh canonical state after successful response. If refresh fails after a confirmed write, retain its returned values where available, label refresh failure and retry; if confirmation itself is uncertain, refresh before retrying the write. On 409 preserve the unsaved form, refresh and rebuild a proposal for fresh approval.
- **Fetch** — api.js constructs relative URLs and URL-encodes area names and dates. Parse JSON once, normalize errors and AbortError separately, use JSON Content-Type only for JSON, let Fetch set FormData boundaries, and pass AbortSignal for superseded reads. Vite proxies /api without rewriting. No frontend HTTP or math duplicates service calls.
- **Forms** — Store controlled form values as strings until validation and submission so empty, invalid and zero are distinct. Make quick checks for format and required fields; map Pydantic field paths back to controls. Preview sliders debounce 250 ms and cancel outdated responses. Show loading on first load and background-refresh feedback with the prior result retained. ErrorBoundary gives navigation/reload recovery; async errors use explicit state.
- **Availability and notifications** — Format dated events with Asia/Karachi and base the countdown on the sampled server clock and elapsed monotonic browser time. Project dated outage intervals and the visible simulation overlay onto a 15-minute grid for display; use backend slot results for all placement decisions. Poll only reminder events through useReminders (§15).

| View or control | Responsibilities |
| --- | --- |
| OverviewPage and CostBreakdown | Area, outage timer, health and AI status, estimated cost, kWh, gap, top saving, horizontal cost chart and a matching text list. Link to filters/editors and show estimate and schedule source. |
| OutagesPage | Area selection, known/missing/empty states, today's and tomorrow's dated timelines, repeating-window editor, permission and settings controls, and test reminder. Load missing schedule only after a custom area is registered. Use returned revision on save and refresh plans. |
| AppliancesPage | Edit full appliance array, add preset or custom, remove rows, edit rate/days/budget, display per-item estimate plus cycling guidance. Use API results for calculator totals. |
| SavingsPage, BudgetPlanner | Ranked savings list and slider-based simulator, reset to household baseline, show signed delta. BudgetPlanner renders deterministic proposal fields and reusable confirmation. Cancel clears draft without issuing a write. |
| DailyPlanPage | Task editor through household save, date selection, chart/grid and slots, visible warnings and old → new placement. useDailyPlan keeps the saved baseline for the chosen date and a separate temporary scenario. A schedule or area save rebuilds the same date from prior baseline slots. Undo requests the saved scenario with the original baseline, or restores it directly when inputs and clock validity are unchanged. |
| BillReviewPage | Preview object URL, consent and review form, manual entry, save, history, comparison, and copy. On replace/unmount revoke object URL and reset consent. Build the inquiry from confirmed response fields with fixed client templates and selectable copy fallback. |
| AssistantPage and AgentActivity | Session-only messages and preferred language, sample prompts, rendered text and verified cards, actual tool results and warnings. Budget Apply uses BudgetPlanner. Reminder proposals open the same review flow and never prompt browser permission without a click. |

## 9. UI/UX Design System

| Element | Design |
| --- | --- |
| Color | Deep navy background #0B1426, sidebar #101D34, light workspace #F4F7FB, cards #FFFFFF, primary text #102039, muted text #475569, line #D7E0EB, electric yellow #FDE047 with navy ink #162238. Status accents #166534 success, #9A3412 warning, #B91C1C error and #1D4ED8 info. Pair all states with text or icons. |
| Type | System sans stack with Segoe UI and Arial, tabular figures for kWh and Rs. System Urdu fallback including Noto Nastaliq Urdu when locally installed and Tahoma/Arial. No external font fetch. Body 16 px/1.5, smaller supporting text 14 px, section headings 20 px, page headings 28–32 px. Urdu answers use 1.8 line-height and intrinsic height. |
| Spacing and geometry | Four-pixel spacing base with 4, 8, 12, 16, 24, 32, 48 px steps. Cards 12 px radius and 16–24 px padding, controls 8 px and 44 px target height. Restrained shadow with a visible border. |
| Buttons and inputs | Yellow primary, outlined navy secondary, red-tinted destructive action with explicit label. Visible label, helper/units, and field-level error. Use strong offset focus ring, 2 px outline and contrast-check on each surface. |
| Navigation and icons | Current page indicated with aria-current and text. Desktop vertical sidebar, mobile compact navigation with all seven labeled destinations. Lucide icons support, not replace, labels. |
| Charts and tables | Horizontal Recharts bars with readable labels, meaningful tooltips and adjacent text values. Give flexible rows and tabular numbers to tables; convert appliance edits to stacked rows on narrow screens. Preserve headings for history and chart data. |
| Modal, toast, loading | Use native dialog with initial focus, Escape/Cancel and focus restore. Toast uses a polite live region, with inline or assertive critical errors only when appropriate. Skeletons have stable dimensions and no mandatory motion. Honor prefers-reduced-motion. |
| Breakpoints and accessibility | Base under 640 px single column, 640 px two-column cards where readable, 1024 px sidebar and wider plan/chart grid. Verify keyboard-only navigation, labels, contrast, screen-reader text, 200% zoom, and no layout dependency on hover or color. |
| Urdu RTL | Set lang=ur and dir=rtl on Urdu answers and relevant message content. Keep navigation consistent, use logical margins/alignment, and isolate numbers and times with bdi/dir=ltr to avoid bidi reordering. Roman Urdu and English remain LTR. |

## 10. Backend Architecture

- **Startup** — main.py exposes create_app and app. Lifespan loads typed config and validates JSON seeds, initializes schema and seeds once, compiles the graph with injected provider/clock dependencies, reconciles reminder rows, then starts one background scheduler job. Core DB failure fails readiness rather than hiding a missing store. Shutdown stops and joins the scheduler off the event loop and releases clients. Tests inject a clock and disable the background job; they invoke the same reconciliation function directly.
- **Routes and dependencies** — routes.py groups household, outage, reminders, energy and budget, planner, bills and chat under one APIRouter prefix. Pass config, clock and provider from app.state via FastAPI dependencies. Model JSON and response objects in schemas.py. Give multipart an explicit OpenAPI requestBody because it uses a memory-only request stream. Blocking sqlite3 calls use sync route handlers or threadpool offloading from async routes. No DB transaction spans provider calls.
- **Service and validation path** — Routes validate type and required fields; shared services enforce cross-field constraints and unknown/stale checks. db.py owns SQL and transaction primitives. Decimal remains intact in storage and business models; response-field serializers emit JSON numbers, reject NaN/infinity, and do not emit Pydantic Decimal strings. User-entered valid times are normalized before DB writes.
- **Errors and logs** — Use stable codes and safe field paths/messages (§12). Return 503 for unavailable persistence or failed transient writes and 500 for unexpected sanitized failures. Chat provider failures return a labeled local result; photo provider failures return the explicit manual mode. Log method, route template, status, duration and a correlation ID only; sanitize SQLite/SDK error logs. Suppress default access logs that might include raw parameters. Never log bodies, credentials, photos, notes or prompts.
- **Configuration** — config.py resolves all relative paths under backend, reads process env before a local .env, and provides default DB/model values and hard bounds. Expose config readiness without probing OpenAI. Expose the exact local frontend origin only if direct access is enabled; default same-origin through Vite.

## 11. Database Design

Use explicit DDL in db.py, SQLite PRAGMA user_version = 1, PRAGMA foreign_keys = ON per connection, WAL for the local file, and busy_timeout of 3000 ms. Require SQLite with UPSERT support and JSON validation (3.38+ baseline), verified with a startup feature check. All writes use bound parameters. Use one connection per operation with transaction context/explicit rollback. A read snapshot begins a single read transaction for related rows.

**Column notation.** Columns are NOT NULL unless marked nullable. Columns without a stated default are supplied by the caller. Boolean INTEGER columns have CHECK IN (0,1). Decimal columns use canonical finite decimal TEXT for exact round trips. Domain numeric checks happen on Decimal before binding; SQL CHECKs using numeric casts defend sign/range where practical. A date or period TEXT is ISO-formatted and calendar-validated by the service. Internal reminder instants are INTEGER UTC epoch seconds; wire timestamps use ISO 8601 and the +05:00 offset for the Karachi fixtures.

| Table | Columns, keys, defaults and constraints | Relationships and indexes |
| --- | --- | --- |
| areas | id TEXT PK (normalized NFKC/trim/casefold area key), name TEXT UNIQUE nonblank display label. | FK target for household.area_id and schedules.area_id. Sorting small list by name needs no index beyond uniqueness. |
| household | id INTEGER PK CHECK id=1; area_id TEXT FK to areas.id; rate TEXT positive; days INTEGER 1–31; budget TEXT nonnegative; language TEXT DEFAULT 'en' in en/ur/roman_ur; revision INTEGER DEFAULT 1 CHECK revision≥1. | Singleton. Restrict deletion of selected area. |
| appliances | id TEXT PK; household_id INTEGER DEFAULT 1 FK to household.id; name TEXT nonblank; watts TEXT positive; quantity INTEGER >0; hours TEXT; min_hours TEXT DEFAULT '0'; protected INTEGER DEFAULT 0. CHECK 0≤min_hours≤hours≤24 via numeric casts. | Household has many rows. Index household_id. Stable seed IDs, UUID4 for new UI rows. Updates preserve existing IDs. |
| schedules | area_id TEXT PK and FK to areas.id ON DELETE CASCADE; windows_json TEXT DEFAULT '[]' and valid JSON array; source TEXT in demo/user_entered. | One optional schedule per area. No row is missing, empty array is confirmed empty. Canonical windows validated as typed pairs. |
| tasks | id TEXT PK; household_id INTEGER DEFAULT 1 FK to household.id; name TEXT nonblank; duration_min INTEGER positive and ≤1440; earliest INTEGER 0–1439; preferred INTEGER 0–1439; latest_finish INTEGER 1–1440; priority INTEGER. CHECK duration and boundaries divisible by 15 and earliest≤preferred<latest_finish. | Household has many tasks; times are minute offsets. Index household_id. A window too short for full duration yields unplaced. |
| reminder_settings | household_id INTEGER PK and FK to household.id; enabled INTEGER DEFAULT 0; lead_min INTEGER DEFAULT 15 CHECK IN (5,15,30). | Singleton per household. 15 minutes is an implementation default shown while disabled. |
| reminders | id TEXT PK; household_id INTEGER DEFAULT 1 FK to household.id; area_key TEXT and area TEXT historical name; start_at INTEGER; due_at INTEGER CHECK due_at<start_at; status TEXT DEFAULT 'pending' in pending/due/acknowledged/expired/canceled. UNIQUE(area_key,start_at). | Historical area snapshot intentionally has no area FK so deduplication survives removing a custom area at reset. Index (household_id,status,due_at,start_at). |
| bills | id TEXT PK (UUID4); household_id INTEGER DEFAULT 1 FK to household.id; period TEXT length 7 and valid YYYY-MM; units TEXT nonnegative; total TEXT finite; energy_charge, taxes, adjustments TEXT nullable; notes TEXT nullable from reviewed safe note choices (§16); created_at INTEGER DEFAULT (unixepoch()). No image fields. | Household has many bills. Index (household_id,period DESC,created_at DESC,id DESC) matches the read order. Multiple confirmed rows in one period retain separate history; compare against an earlier period only. |

Browser drafts and computed recommendations, budget plans, daily schedules and chat have no persistent tables.

~~~mermaid
erDiagram
    AREAS ||--o| HOUSEHOLD : selected_by
    AREAS ||--o| SCHEDULES : has
    HOUSEHOLD ||--o{ APPLIANCES : owns
    HOUSEHOLD ||--o{ TASKS : owns
    HOUSEHOLD ||--|| REMINDER_SETTINGS : configures
    HOUSEHOLD ||--o{ REMINDERS : receives
    HOUSEHOLD ||--o{ BILLS : confirms
    AREAS {
        text id PK
        text name UK
    }
    HOUSEHOLD {
        int id PK
        text area_id FK
        int revision
    }
    SCHEDULES {
        text area_id PK, FK
        text windows_json
        text source
    }
    APPLIANCES {
        text id PK
        int household_id FK
    }
    TASKS {
        text id PK
        int household_id FK
    }
    REMINDER_SETTINGS {
        int household_id PK, FK
        int lead_min
    }
    REMINDERS {
        text id PK
        int household_id FK
        text area_key
        int start_at
        text status
    }
    BILLS {
        text id PK
        int household_id FK
        text period
    }
~~~

**Initialization and mutation.** Create schema, verify user_version, and seed inside BEGIN IMMEDIATE when singleton household is absent. Insert areas before household and dependent rows. Validate data before beginning. Load Gulshan-e-Iqbal by default, the three active devices, Laundry and disabled reminders. Refuse an unsupported newer schema and surface the issue. Treat local JSON presets as read-only data.

For revision-sensitive writes, begin immediate, read revision and validate patch, update changed entities and increment the revision exactly once per meaningful mutation, reconcile reminder changes with the same connection where required, and commit. Return canonical state or typed result from that transaction. Compute budget approval from the same snapshot and compare the reviewed complete list by stable ID. Array replacement rejects duplicate IDs, upserts retained rows, and deletes omitted rows as a unit. Acknowledgements, scheduler transitions and bill saves do not change household revision. Reminder settings changes increment revision so assistant reminder approvals stay current.

**Reset.** Require explicit confirmation. In one transaction restore settings, active appliances, tasks, schedules and demo areas; select demo area before deleting custom areas. Disable reminders and cancel pending/due events. Retain the terminal reminder ledger for deduplication and keep confirmed bills intact. Increment the existing revision; never restart it at 1. Reopening uses the existing singleton as the seed marker. A reset or failed write cannot create duplicate appliance rows or reminders.

## 12. REST API Contracts

### Shared schemas and failures

Object declarations below list required fields unless marked optional (?), or nullable (| null). Objects are closed to unexpected input keys. All timestamps (Instant) are timezone-aware ISO 8601. Date is YYYY-MM-DD, Period is YYYY-MM, LocalTime is HH:mm 00:00–23:59, and DayEnd additionally allows 24:00 as a scheduling end. Numbers are finite JSON numbers; strict integer and boolean inputs reject coercion from numeric strings and booleans-as-numbers. IDs are opaque strings. The backend and frontend use these same snake_case names.

~~~text
Language = "en" | "ur" | "roman_ur"
Appliance = {id, name, watts:Number, quantity:Int, hours:Number, min_hours:Number, protected:Bool}
Preset = {id, name, watts:Number}
Task = {id, name, duration_min:Int, earliest:LocalTime, preferred:LocalTime,
        latest_finish:DayEnd, priority:Int}
Window = {start:LocalTime, end:LocalTime}
DatedSpan = {start_at:Instant, end_at:Instant}
DatedWindow = Window + {segments:DatedSpan[]}
OutageOccurrence = {start_at:Instant | null, end_at:Instant | null}
Settings = {enabled:Bool, lead_min:5 | 15 | 30}
Household = {revision:Int, area:String, rate:Number, days:Int, budget:Number,
             language:Language, appliances:Appliance[], tasks:Task[],
             reminder_settings:Settings, presets:Preset[], areas:String[]}
HouseholdPatch = {revision:Int, area?:String, rate?:Number, days?:Int, budget?:Number,
                  language?:Language, appliances?:Appliance[], tasks?:Task[]}
Estimate = {monthly_units:Number, estimated_cost:Number,
            items:{id, units:Number, cost:Number}[],
            assumptions:{days:Int, rate:Number, pricing:"flat_energy_only"}}
Saving = {id, hours_cut:Number, units_saved:Number, money_saved:Number}
BudgetPlan = {revision:Int, feasible:Bool, original_cost:Number, proposed_cost:Number,
              minimum_cost:Number, shortfall:Number,
              changes:{id, original_hours:Number, proposed_hours:Number}[]}
Slot = {task_id, start_at:Instant, end_at:Instant}
Moved = {task_id, from:Slot, to:Slot | null}
ScheduleResult = {slots:Slot[], moved:Moved[], unplaced:{task_id, reason:String}[], warnings:String[]}
ReminderEvent = {id, start_at:Instant, area:String, message:String}
BillFields = {period:Period | null, units:Number | null, total:Number | null,
              energy_charge:Number | null, taxes:Number | null, adjustments:Number | null}
BillInput = {period:Period, units:Number, total:Number, energy_charge?:Number | null,
             taxes?:Number | null, adjustments?:Number | null, notes?:String | null}
Bill = BillInput + {id}
BillComparison = {previous_period:Period,
                  metrics:{field, current:Number | null, previous:Number | null,
                           difference:Number | null, percent_change:Number | null}[]}
Action = {type:"apply_budget", payload:{budget:Number, appliances:Appliance[]}, revision:Int}
       | {type:"set_reminders", payload:Settings, revision:Int}
ChatCard = {type:"budget", data:BudgetPlan} | {type:"schedule", data:ScheduleResult}
         | {type:"estimate", data:Estimate} | {type:"savings", data:Saving[]}
         | {type:"simulation", data:{before:Estimate, after:Estimate, delta_cost:Number}}
         | {type:"outage", data:OutageDay}
         | {type:"bill_comparison", data:BillComparison}
         | {type:"quick_action", data:{label:String, target:String}}
TraceEntry = {tool:String, outcome:String}
Error = {error:{code:String, message:String, fields:{path:String, message:String}[]}}
~~~

For bills, response keys energy_charge, taxes, adjustments and notes are present and null when missing. Comparison uses signed difference for display direction. budget action payload is derived from the reviewed plan and the saved household, not model output. The top-level chat cards field carries structured results in addition to the specified answer, mode, actions, trace and warnings. The browser renders cards from verified numbers. Section 14 specifies mode and data flow.

All successful operations below return 200 including idempotent acknowledgement and application of edits. Common non-success codes are 422 for malformed data, 403 for a rejected browser origin, 503 for storage unavailability, and sanitized 500 for unexpected errors. Unknown addressed entities return 404, stale or mismatched reviewed writes return 409, and file errors use 413 or 415 where indicated. Example error:

~~~json
{"error":{"code":"validation_error","message":"Check the highlighted fields.","fields":[{"path":"appliances.0.quantity","message":"Enter a positive whole number."}]}}
~~~

Current revision is mandatory in the JSON bodies for PUT /api/household and PUT /api/outages/{area}. Use X-Bijli-Action: budget-apply on reviewed budget writes; normal editor writes omit it. Check the marker against supplied fields and rederive the proposal under transaction. For reminder proposals send X-Bijli-Action: reminder-apply and If-Match: "7" (example revision) to POST /api/reminders. Ordinary manual reminder settings saves require no precondition. For POST /api/bills, generate one optional Idempotency-Key UUID4 per reviewed save and reuse it for retries of the same payload. Origin checks and header allowlist are in §17. These headers preserve existing payloads. The UI is the explicit approval surface; headers identify the declared workflow, not user authentication.

Examples are independent and use a declared demo clock of 2026-12-25 08:45 Asia/Karachi and revision 7 unless stated otherwise. For brevity the household examples contain the three seeded appliances, one task, the three areas and one representative preset. Actual household responses include all presets.

### Health and household

**GET /api/health — FR-002, FR-032.** Verify backend and data availability without touching the provider. No parameters or request body. Response Health = {status:"ok"|"degraded", db_ready:Bool, ai_configured:Bool, vision_configured:Bool, server_time:Instant}. Compute flags from config, promptly probe SQLite read readiness; a running service can return 200 degraded. Initialization failure can make the transport unavailable. Handler main.py readiness/config dependencies through routes.py and db.py check_ready.

~~~json
{"status":"ok","db_ready":true,"ai_configured":false,"vision_configured":false,"server_time":"2026-12-25T08:45:00+05:00"}
~~~

**GET /api/household — FR-001, FR-008, FR-009, FR-015, FR-029.** Return Household from household.get_household. No parameters or request body. Read one transaction, and return 503 if the saved profile is unavailable.

~~~json
{"revision":7,"area":"Gulshan-e-Iqbal","rate":45,"days":30,"budget":9000,"language":"en","appliances":[{"id":"ac","name":"AC","watts":1500,"quantity":1,"hours":5,"min_hours":2,"protected":false},{"id":"fan","name":"Fan","watts":75,"quantity":2,"hours":12,"min_hours":8,"protected":false},{"id":"fridge","name":"Refrigerator","watts":150,"quantity":1,"hours":8,"min_hours":8,"protected":true}],"tasks":[{"id":"laundry","name":"Laundry","duration_min":60,"earliest":"08:00","preferred":"09:00","latest_finish":"13:00","priority":1}],"reminder_settings":{"enabled":false,"lead_min":15},"presets":[{"id":"ac","name":"AC","watts":1500}],"areas":["Gulshan-e-Iqbal","North Nazimabad","Saddar"]}
~~~

**PUT /api/household — FR-008, FR-009, FR-013, FR-015, FR-029, FR-030.** No path/query parameters. Accept HouseholdPatch with at least one changed field present; return Household. Arrays replace the list. Validate appliance bounds, task windows, language and area name; creating a custom area through area selection creates a known area with no supplied schedule. Return 409 on stale revision. A budget request supplies budget and the complete reviewed appliance list; reject mismatched content or protected replacements, and change no unrelated fields. household.update_household calls budget.build_budget_plan for Apply and reminders.reconcile for area changes. Example request and response (same household as GET, revision advances and only rate changes):

~~~json
{"revision":7,"rate":46}
~~~

~~~json
{"revision":8,"area":"Gulshan-e-Iqbal","rate":46,"days":30,"budget":9000,"language":"en","appliances":[{"id":"ac","name":"AC","watts":1500,"quantity":1,"hours":5,"min_hours":2,"protected":false},{"id":"fan","name":"Fan","watts":75,"quantity":2,"hours":12,"min_hours":8,"protected":false},{"id":"fridge","name":"Refrigerator","watts":150,"quantity":1,"hours":8,"min_hours":8,"protected":true}],"tasks":[{"id":"laundry","name":"Laundry","duration_min":60,"earliest":"08:00","preferred":"09:00","latest_finish":"13:00","priority":1}],"reminder_settings":{"enabled":false,"lead_min":15},"presets":[{"id":"ac","name":"AC","watts":1500}],"areas":["Gulshan-e-Iqbal","North Nazimabad","Saddar"]}
~~~

**POST /api/demo/reset — FR-028, FR-029, FR-030.** No path/query parameters. Body {confirm: true}; missing, false or non-boolean confirmation is 422. Return Household via household.restore_demo, with history untouched. Example restoring an edited household:

~~~json
{"confirm":true}
~~~

~~~json
{"revision":8,"area":"Gulshan-e-Iqbal","rate":45,"days":30,"budget":9000,"language":"en","appliances":[{"id":"ac","name":"AC","watts":1500,"quantity":1,"hours":5,"min_hours":2,"protected":false},{"id":"fan","name":"Fan","watts":75,"quantity":2,"hours":12,"min_hours":8,"protected":false},{"id":"fridge","name":"Refrigerator","watts":150,"quantity":1,"hours":8,"min_hours":8,"protected":true}],"tasks":[{"id":"laundry","name":"Laundry","duration_min":60,"earliest":"08:00","preferred":"09:00","latest_finish":"13:00","priority":1}],"reminder_settings":{"enabled":false,"lead_min":15},"presets":[{"id":"ac","name":"AC","watts":1500}],"areas":["Gulshan-e-Iqbal","North Nazimabad","Saddar"]}
~~~

### Outages and reminders

**GET /api/outages/{area} — FR-001, FR-002, FR-003, FR-016.** Path area is URL-encoded, bounded to a nonempty name without control characters or path separators; optional query date defaults to Karachi today. No body. OutageDay = {source:"demo"|"user_entered"|"missing", windows:DatedWindow[], current:OutageOccurrence|null, next:OutageOccurrence|null, date:Date}. Each repeating window contains its dated portions clipped to the chosen day. Current reports the uncut occurrence on today's date; next reports the next scheduled start after the reference instant (now for today, day start inclusive for another selected date). A continuously covered full day repeated forever has no known actual start or end; indicate current with null bounds today and no next start. Known missing and confirmed empty both have windows=[], with their source distinct. An unrecognized area returns 404. outages.get_day uses shared normalization.

Example GET /api/outages/Gulshan-e-Iqbal?date=2026-12-25:

~~~json
{"source":"demo","windows":[{"start":"09:00","end":"11:00","segments":[{"start_at":"2026-12-25T09:00:00+05:00","end_at":"2026-12-25T11:00:00+05:00"}]},{"start":"14:00","end":"16:00","segments":[{"start_at":"2026-12-25T14:00:00+05:00","end_at":"2026-12-25T16:00:00+05:00"}]}],"current":null,"next":{"start_at":"2026-12-25T09:00:00+05:00","end_at":"2026-12-25T11:00:00+05:00"},"date":"2026-12-25"}
~~~

**PUT /api/outages/{area} — FR-004, FR-017, FR-029, FR-030.** Existing encoded area, no query. Body {revision:Int, windows:Window[]}. Response {revision:Int, windows:Window[], source:"user_entered"}. Reject unknown area (register via household save first), equal times and stale revisions. Save empty as confirmed empty. outages.save_schedule normalizes cyclic windows, increments revision when changed and calls in-transaction reminder reconciliation.

~~~json
{"revision":7,"windows":[{"start":"09:00","end":"10:00"},{"start":"10:00","end":"11:00"}]}
~~~

~~~json
{"revision":8,"windows":[{"start":"09:00","end":"11:00"}],"source":"user_entered"}
~~~

**POST /api/reminders — FR-005, FR-006, FR-029, FR-030.** No path/query parameters. Settings body and Settings + {next_due_at:Instant|null} response. Lead must be 5/15/30. Assistant confirmations require same-revision If-Match and action marker; missing required action precondition is 422, stale is 409. Save and reconcile through reminders.update_settings. Browser permission is a UI concern.

~~~json
{"enabled":true,"lead_min":15}
~~~

~~~json
{"enabled":true,"lead_min":15,"next_due_at":"2026-12-25T08:45:00+05:00"}
~~~

**GET /api/reminders/due — FR-006.** No parameters/body. Response ReminderEvent[]. reminders.list_due runs clock-aware reconciliation before selecting eligible events. Filter selected area, enabled settings, due time reached and start still future. Disabled or no events yields []; already acknowledged and obsolete events are absent.

~~~json
[{"id":"evt-01","start_at":"2026-12-25T09:00:00+05:00","area":"Gulshan-e-Iqbal","message":"Scheduled outage in Gulshan-e-Iqbal starts at 09:00."}]
~~~

**POST /api/reminders/{id}/ack — FR-006.** Opaque existing event ID, no query, body {}. Response {status:"acknowledged"}. reminders.acknowledge checks the clock and current settings in the write transaction, then performs an idempotent update for an eligible due or already acknowledged event. Return 404 for unknown ID and 409 for canceled, expired, or not-due events. Example path /api/reminders/evt-01:

~~~json
{}
~~~

~~~json
{"status":"acknowledged"}
~~~

**Test reminder (FR-007).** Local UI action invokes the same presenter to show a toast and optional browser notification. It has no API request or persisted event.

### Energy and schedule computation

**POST /api/calculate-bill — FR-001, FR-008, FR-009, FR-010.** No parameters. Body {appliances?:Appliance[], days?:Int, rate?:Number}. Response Estimate. Omitted inputs come from one saved snapshot; [] intentionally overrides the saved appliance list. Validate all supplied numeric bounds and unique IDs, never persist. energy.calculate uses the shared Decimal service.

~~~json
{"days":30,"rate":45,"appliances":[{"id":"ac","name":"AC","watts":1500,"quantity":1,"hours":5,"min_hours":2,"protected":false}]}
~~~

~~~json
{"monthly_units":225,"estimated_cost":10125,"items":[{"id":"ac","units":225,"cost":10125}],"assumptions":{"days":30,"rate":45,"pricing":"flat_energy_only"}}
~~~

**POST /api/savings — FR-001, FR-011.** No parameters. Body {}, response Saving[]. energy.rank_savings uses saved rows and calls the same marginal energy helper. An empty list is valid, protected rows are excluded, and additional fields return 422.

~~~json
{}
~~~

~~~json
[{"id":"ac","hours_cut":1,"units_saved":45,"money_saved":2025},{"id":"fan","hours_cut":1,"units_saved":4.5,"money_saved":202.5}]
~~~

**POST /api/simulate — FR-014.** No parameters. Body {hours_by_id: map ID→Number}; response {before:Estimate, after:Estimate, delta_cost:Number}. Validate known IDs (404) and hours in each row's minimum-to-24 range (422). An empty map returns zero delta. energy.simulate operates on a copy.

~~~json
{"hours_by_id":{"ac":3}}
~~~

~~~json
{"before":{"monthly_units":315,"estimated_cost":14175,"items":[{"id":"ac","units":225,"cost":10125},{"id":"fan","units":54,"cost":2430},{"id":"fridge","units":36,"cost":1620}],"assumptions":{"days":30,"rate":45,"pricing":"flat_energy_only"}},"after":{"monthly_units":225,"estimated_cost":10125,"items":[{"id":"ac","units":135,"cost":6075},{"id":"fan","units":54,"cost":2430},{"id":"fridge","units":36,"cost":1620}],"assumptions":{"days":30,"rate":45,"pricing":"flat_energy_only"}},"delta_cost":-4050}
~~~

**POST /api/budget-plan — FR-012, FR-013.** No parameters. Body {budget:Number}, response BudgetPlan. Validate nonnegative finite target including zero. budget.build_budget_plan reads one current snapshot and returns no side effects. An infeasible result is 200 and carries minimum and shortfall. The UI creates the reviewable replacement list by applying changes to its same-revision baseline. Already met proposals have changes=[].

~~~json
{"budget":9000}
~~~

~~~json
{"revision":7,"feasible":true,"original_cost":14175,"proposed_cost":8606.25,"minimum_cost":7290,"shortfall":0,"changes":[{"id":"ac","original_hours":5,"proposed_hours":2.25}]}
~~~

**POST /api/smart-schedule — FR-015, FR-016, FR-017, FR-018.** No parameters. Body {date:Date, extra_windows?:Window[], previous_slots?:Slot[]}. Response ScheduleResult. Validate date, extra-window pairs, start/end ordering, selected-day range and 15-minute alignment of previous slots. End at next midnight is allowed. Reject duplicate previous task IDs and overlapping previous placements, ignore removed tasks when re-evaluating a valid earlier plan. Current task bounds and outage checks decide whether a submitted prior suggestion survives. planner.plan_day returns temporary results, no DB writes.

~~~json
{"date":"2026-12-26","extra_windows":[{"start":"08:00","end":"09:00"}],"previous_slots":[{"task_id":"laundry","start_at":"2026-12-26T08:00:00+05:00","end_at":"2026-12-26T09:00:00+05:00"}]}
~~~

~~~json
{"slots":[{"task_id":"laundry","start_at":"2026-12-26T11:00:00+05:00","end_at":"2026-12-26T12:00:00+05:00"}],"moved":[{"task_id":"laundry","from":{"task_id":"laundry","start_at":"2026-12-26T08:00:00+05:00","end_at":"2026-12-26T09:00:00+05:00"},"to":{"task_id":"laundry","start_at":"2026-12-26T11:00:00+05:00","end_at":"2026-12-26T12:00:00+05:00"}}],"unplaced":[],"warnings":[]}
~~~

### Bills and assistant

**POST /api/analyze-bill — FR-019, FR-020, FR-031.** No path/query parameters. OpenAPI multipart/form-data object, required binary file and consent boolean rendered as text true. Response {fields:BillFields, missing_fields:String[], explanation:String, mode:"vision"|"manual"}. Reject absent/false consent or corrupt/excessive-dimension data with 422, file/body limits with 413, unsupported media or true file format with 415. On provider unavailability or unusable result, return 200 manual with null fields and recovery explanation so the form remains editable. routes.py parses memory-only, bills.analyze_image validates and prepares bytes before invoking provider.extract_bill, and nothing is saved. This JSON illustrates multipart part values; file is binary on the wire:

~~~json
{"file":"<binary content of bill.jpg>","consent":true}
~~~

~~~json
{"fields":{"period":"2026-11","units":300,"total":15000,"energy_charge":13500,"taxes":null,"adjustments":-100},"missing_fields":["taxes"],"explanation":"The visible energy charge is Rs. 13,500.00. Review the adjustment and enter taxes if readable.","mode":"vision"}
~~~

**POST /api/bills — FR-021, FR-022, FR-029.** No path or query parameters. BillInput body contains reviewed numeric values. Posting from the explicit Save control is the confirmation; suggestion analysis never calls this route. Return {bill:Bill, comparison:BillComparison|null}. Validate period, required units and total, optional finite charges, allowed reviewed notes and signed adjustments. bills.save_confirmed compares to the latest confirmed strictly earlier period inside the transaction. Use the valid Idempotency-Key as the bill ID when supplied; otherwise generate a UUID4. A repeat of the same canonical reviewed payload returns that row without writing, while reuse of the key with different fields returns 409.

~~~json
{"period":"2026-11","units":300,"total":15000,"energy_charge":13500,"adjustments":-100}
~~~

~~~json
{"bill":{"id":"bill-01","period":"2026-11","units":300,"total":15000,"energy_charge":13500,"taxes":null,"adjustments":-100,"notes":null},"comparison":null}
~~~

**GET /api/bills — FR-021, FR-022, FR-023.** No parameters/body. Response (Bill + {comparison:BillComparison|null})[] newest period first then latest saved row within a period. bills.list_confirmed returns [] for empty history and uses bills.compare_periods to populate the additive comparison field from a single snapshot. BillReviewPage uses the confirmed results to display each period's comparison and draft the inquiry without duplicating arithmetic in JavaScript.

~~~json
[{"id":"bill-01","period":"2026-11","units":300,"total":15000,"energy_charge":13500,"taxes":null,"adjustments":-100,"notes":null,"comparison":null}]
~~~

**POST /api/chat — FR-024, FR-025, FR-026, FR-027, FR-030.** No parameters. Body {message:String, language:Language, recent_messages?:{role:"user"|"assistant", content:String}[]}. Validate nonblank text and language; engineering caps of 2,000 characters per message and six recent entries keep context bounded. Response {answer:String, mode:"ai"|"local", actions:Action[], trace:TraceEntry[], warnings:String[], cards:ChatCard[]}. Missing domain details get a targeted question/safe link in a successful response. Provider faults use labeled local mode. graph.run_chat uses a current household snapshot and never saves. Representative reference request and result with deterministic routing; the review action includes the complete list:

~~~json
{"message":"Mera budget 9000 hai. Kal laundry kab karun?","language":"roman_ur"}
~~~

~~~json
{"answer":"Andazay ke mutabiq kharcha Rs. 8,606.25 hai. Kal laundry 08:00 se 09:00 tak kar sakte hain.","mode":"local","actions":[{"type":"apply_budget","payload":{"budget":9000,"appliances":[{"id":"ac","name":"AC","watts":1500,"quantity":1,"hours":2.25,"min_hours":2,"protected":false},{"id":"fan","name":"Fan","watts":75,"quantity":2,"hours":12,"min_hours":8,"protected":false},{"id":"fridge","name":"Refrigerator","watts":150,"quantity":1,"hours":8,"min_hours":8,"protected":true}]},"revision":7}],"trace":[{"tool":"plan_budget","outcome":"Teen appliances ke liye budget dekha."},{"tool":"plan_tasks","outcome":"Laundry ke liye aik waqt mila."}],"warnings":[],"cards":[{"type":"budget","data":{"revision":7,"feasible":true,"original_cost":14175,"proposed_cost":8606.25,"minimum_cost":7290,"shortfall":0,"changes":[{"id":"ac","original_hours":5,"proposed_hours":2.25}]}},{"type":"schedule","data":{"slots":[{"task_id":"laundry","start_at":"2026-12-26T08:00:00+05:00","end_at":"2026-12-26T09:00:00+05:00"}],"moved":[],"unplaced":[],"warnings":[]}}]}
~~~

## 13. Business Logic and Algorithms

### Energy, ranked savings, budget and what-if

Input is a validated snapshot or allowed overrides. watts>0, rate>0, quantity positive integer, 1≤days≤31, target≥0, and 0≤minimum≤hours≤24. Use Decimal from decimal lexemes or Decimal(str(value)), never a binary float constructor. Keep full intermediate precision for supported inputs. Apply display rounding to two decimals only. Unknown simulated row ID returns 404 and invalid bounds return 422.

~~~text
calculate(rows, days, rate):
    for each row in input order:
        units = watts * quantity * hours * days / 1000
        row_cost = units * rate
    return sums of full-precision units and cost, rows, flat_energy_only assumptions

rank_savings(rows, days, rate):
    for each unprotected row:
        cut = min(1, hours - min_hours)
        if cut > 0:
            units_saved = watts * quantity * cut * days / 1000
            append row ID, cut, units_saved, units_saved * rate
    sort on (-money_saved, id); use each row only once

build_budget_plan(rows, days, rate, target, revision):
    original_cost = calculate(rows).cost
    minimum_rows = protected rows unchanged, all other hours at min_hours
    minimum_cost = calculate(minimum_rows).cost
    feasible = minimum_cost <= target
    proposed = copy(rows)
    proposed_cost = original_cost
    marginal(row) = watts * quantity * days * rate / 1000
    for row in adjustable rows ordered by (-marginal, id):
        while proposed_cost > target and proposed hours > min_hours:
            cut = min(0.25, proposed hours - min_hours)
            proposed hours -= cut
            proposed_cost -= cut * marginal(row)
    return revision, feasible, original_cost, full calculated proposed_cost,
           minimum_cost, max(0, minimum_cost - target), changed rows

simulate(rows, hours_by_id):
    validate overrides against IDs and row limits
    before = calculate(rows)
    after = calculate(copy with replacement hours)
    return before, after, after.estimated_cost - before.estimated_cost
~~~

The budget loop runs at most 96 reductions per row. When inputs are already within budget, no row changes; infeasible plans exhaust all flex; a target of zero is treated normally. An empty household yields zero totals and no recommendations. A preview may change a hypothetical protected device within its valid bounds because the saved protection rule applies to automated savings and budget writes. Simulating a time-of-day shift alone changes no billed energy. No calculation incorporates bill taxes, slab fees, fixed charges or task energy.

Reference calculation results: AC alone 225 kWh and Rs. 10,125. Active demo 315 kWh and Rs. 14,175. One-hour cuts rank AC 45 kWh/Rs. 2,025, fans 4.5 kWh/Rs. 202.50, refrigerator excluded. AC = 3-hour preview costs Rs. 10,125, delta −Rs. 4,050, saved AC remains 5. A Rs. 9,000 target gives (2.25,12,8) hours and Rs. 8,606.25. Rs. 6,000 is infeasible with minimum Rs. 7,290 and shortfall Rs. 1,290. Rs. 15,000 makes no changes. Rs. 0 yields the seed minimum and Rs. 7,290 shortfall.

### Outage normalization and dated windows

Input is a known area's repeating HH:mm list or a missing-state marker. Validate start/end as 00:00–23:59, distinct endpoints. Treat all intervals as half-open [start,end). Convert to minute offsets, split overnight coverage at the day boundary, sort and merge overlapping/touching linear spans in one sweep. When the first starts at 0 and the last ends at 1440, combine them into one overnight pair. Convert an end of 1440 to 00:00 on the wire. A full-cycle union can be represented for editing by 00:00–12:00 and 12:00–00:00; coverage is continuous, with no artificial start, end, or reminder. Sorting by start then end makes persisted windows deterministic.

~~~text
merge(intervals):
    sort by (start, end)
    for (start, end):
        if a merged end exists and start <= merged.last.end:
            merged.last.end = max(merged.last.end, end)
        else append (start, end)
    return merged

dated(day, repeating):
    create intervals anchored on day-1 and day; overnight end is next day
    merge intervals before clipping for the day view or availability
    for current/next, use uncut intervals from day-1 through day+2
    a current occurrence satisfies start <= now < end
    next is the first applicable start at/after day start or after now for today
~~~

Keep each canonical window's day-clipped segments for editing/timeline. Merge the dated union with extra windows only for a temporary planning calculation; extras anchor on the selected date, and the planner clips any overnight continuation to the requested day. Missing supplies no evidence of availability; an empty confirmed schedule supplies zero outage windows. 23:00–01:00 is active at 00:30 and allows a slot starting at 01:00.

### Day planning and dynamic rescheduling

Inputs are the validated date, saved tasks and area, normalized outage intervals, optional previous placements and temporary windows. Use offset minutes [0,1440] for the chosen Karachi day and convert output slots to timezone-aware instants. Occupancy uses exact-minute overlaps even when outage starts/ends are off the 15-minute grid. A start candidate is allowed only if every minute of the contiguous duration lies within bounds and outside blocked spans.

~~~text
plan_day(tasks, date, windows, previous_slots, extra_windows, now):
    blocked = merge(dated windows and temporary windows clipped to date)
    warn provisional if saved schedule is missing
    if date is today: cutoff = ceil_to_15_minutes(now)
    else if date is past: cutoff = end_of_day
    else: cutoff = start_of_day
    reserve previous slots for existing tasks as follows:
        elapsed: keep as historical; do not infer that the user finished the chore
        in progress and overlaps an outage: warn interrupted; hold remaining slot
            from other placements until the user reviews; do not relocate automatically
        in progress and still valid: retain and reserve
        future and legal with current constraints, duration and outages: retain and reserve
        future and affected: release for rescheduling
    for unplaced, non-interrupted tasks sorted by (priority, latest_finish, id):
        candidates = 15-minute start grid from max(earliest, cutoff) to latest_finish-duration
        keep only full contiguous slots not overlapping blocked or reserved spans
        if any: reserve min(candidates, key=(abs(start-preferred), start))
        else: append task with "No available slot"
    return sorted slots, changed or lost placements, unplaced reasons, warnings
~~~

On a saved edit use the previous date's saved baseline positions from the active frontend session when available. On reload regenerate from saved tasks and windows. On simulation use the same baseline and temporary windows; undo removes those windows and restores the previous result if its inputs remain current. Never write reminders or tasks from replanning. Tomorrow in demo Gulshan-e-Iqbal Laundry starts 08:00–09:00; adding 08:00–09:00 moves it to 11:00–12:00; undo restores 08:00–09:00. Test two touching windows, blocked duration, and an unaffected task that retains its placement.

### Reminders and bill comparison

~~~text
reconcile(now, saved_area, enabled, lead, repeating):
    wanted = real normalized outage starts in (now, now + 48 hours]
             for selected area if enabled; otherwise empty
    due_at = start_at - lead
    expire pending/due events at start_at <= now
    cancel pending/due events no longer wanted
    for each wanted (area_key,start_at):
        upsert by (area_key,start_at), preserving ID and any acknowledgement
        for a currently eligible unacknowledged event set pending or due by due_at <= now
    query only active-area due rows with due_at <= now < start_at

compare_periods(current_bill, newest_confirmed_bill_from_strictly_earlier_period):
    if no earlier record: return null comparison
    for units, total, energy_charge, taxes, adjustments:
        if either amount missing: difference and percentage = null
        otherwise difference = current - previous
        percentage = 100 * difference / previous if previous > 0 else null
    return previous_period and metric rows; UI displays magnitude and direction
~~~

Use a stable reminder ID from the first upsert and a repeat-safe ack transition. Do not synthesize an alert for a clipped midnight boundary or a fully continuous schedule. Due starts are computed from uncut dated coverage over the horizon, including day boundaries. Keep terminal events from being redelivered after restart. Re-enable may reactivate a canceled, unacknowledged event for a still-future start without changing its ID. For the 09:00 example a 15-minute lead is due at 08:45. A comparison between Rs. 10,000 and Rs. 12,000 yields +Rs. 2,000 and +20%. Report difference magnitude and direction for a zero or negative prior amount, with no percentage. Inquiry generation never claims cause or sends an external message.

## 14. Agentic AI Architecture

### Roles, routing and boundaries

state.py models request context and closed, discriminated intent unions. Public result cards and actions match §12. At turn entry, read household, schedules, and confirmed bill figures in one short transaction and release it. The tools use that immutable snapshot for the turn. Supervisor receives the user's message, selected language, optional recent messages, trusted Karachi clock and a minimal subset of context (area, revision, available task/appliance labels and IDs, basic readiness). Full bill history, image bytes, private notes, and credentials are excluded from prompts.

| Role | Validated input and routing conditions | Output, tools, and dependencies | Failure handling and boundary |
| --- | --- | --- | --- |
| Supervisor Agent | ChatRequest + trusted clock and snapshot. Try local rules first. If ambiguous and configured, request a validated IntentBatch with intent kind and parameters. | Ordered pending roles, per-role validated intents and clarification links. No domain tool during classification. Map relative dates at request time in Karachi. | Unsupported or missing input produces a targeted question/form link or quick actions. Invalid provider output, quota, timeout or disabled credentials invoke local rules and selected-language templates. |
| Outage Agent | lookup {area?, date?}; reminder {enabled, lead_min?}. Match schedule or warning requests. Use saved area/date defaults. | OutageDay card via lookup_outages, revision-bound Settings proposal via propose_reminders. Preview validates lead and summarizes the next relevant event from the same snapshot. | A known missing schedule remains unknown. Unknown areas/direct settings needs prompt or link. No permission request or write from the role. |
| Bill Intelligence Agent | estimate {days?, rate?, appliances?}; compare {period?}. Match cost or confirmed bill comparisons. | Estimate or BillComparison card via estimate_energy and compare_bills. Uses same saved inputs, prior-period semantics and pricing assumptions as REST. | Report missing bill/period with Bill review link. No invented amounts, no photo transfer and no write. |
| Savings and Budget Agent | savings {}; what_if {hours_by_id}; budget {budget}. Match usage cuts, simulations and spending targets. | Saving[], simulation or BudgetPlan through rank_savings, simulate_usage and plan_budget; assemble wrapped budget Apply action from same-revision list. | Invalid data becomes field guidance; no saved mutation or protected changes. Infeasible proposal still shows best case with shortfall. |
| Smart Planning Agent | plan/replan {date?, task_id?, extra_windows?}. Match date/task or outage-impact requests. | ScheduleResult card via plan_tasks. Use saved tasks/date and shared outage service. If an extra window was requested, get an actual baseline before simulating. Local calendar availability is a dependency. | Unknown task gets a targeted clarification, missing schedule becomes provisional, and impossible placements remain unplaced. No task or schedule writes. |

### LangGraph design

Compile one StateGraph in the app lifespan, with no checkpointer and no chat persistence. A graph run owns request-scoped mutable state. Collect complete state updates at each node, and keep routing serial to preserve role dependencies and ordered activity.

| State field(s) | Type and use |
| --- | --- |
| message, language, recent_messages | str, Language, list[RecentMessage], capped request data. |
| now, household, revision | Timezone-aware datetime, internal read-only HouseholdSnapshot, int. Populate from trusted server state. |
| intents, parameters | list[Intent], dict[Role, list[ValidatedIntent]], deduplicated by intent kind and validated args. Conflicting same-kind parameters prompt clarification rather than triggering repeated tool calls. |
| pending_roles, completed_roles | list[Role], list[Role]. Ordered by dependencies and stable user intent order where independent. |
| results, warnings, actions, trace | list[ChatCard], list[str], list[Action], list[TraceEntry]. Append actual validated results as roles complete. Trace is written only around real tool invocations. |
| mode, provider_calls, tool_calls, failure_code | Literal ai/local, int, int, optional safe enum. A per-request provider gate increments before dispatch. |
| answer | str from localized templates using verified outputs. Model text never supplies authoritative amounts or times. |

~~~mermaid
flowchart TD
    A([START]) --> Context["Load clock and read-only household snapshot"]
    Context --> Supervisor["Supervisor: recognize local intents or classify with OpenAI"]
    Supervisor --> Valid{"Valid supported intents?"}
    Valid -->|Provider failed| Local["Label local mode and run local rules"]
    Valid -->|Yes| Dispatch["Select next pending role"]
    Valid -->|Missing or unsupported| Response["Render verified localized response"]
    Local --> Dispatch
    Dispatch -->|Outage| O["Outage role"]
    Dispatch -->|Bill| B["Bill Intelligence role"]
    Dispatch -->|Savings| S["Savings and Budget role"]
    Dispatch -->|Planning| P["Smart Planning role"]
    O --> Update["Append actual tool outcomes and pop role"]
    B --> Update
    S --> Update
    P --> Update
    Update --> Dispatch
    Dispatch -->|Queue empty or limit reached| Response
    Response --> Done([END])
~~~

Map START to load_context, then supervisor. Add conditional edges from supervisor to local_fallback, dispatch, or render, from local_fallback to dispatch, and from dispatch to each pending role or render. Each role node returns updated results and pops its own role before looping to dispatch. Render connects to END. A prerequisite is fetched in the same tool through the shared service if the user didn't request a separate prerequisite card. When both are requested, outage precedes planning. Every role runs at most once, every named tool at most once per turn and at most eight invocations total. Enforce the logical counts independently and set LangGraph recursion_limit=20 to guard unexpected traversal. Catch graph/tool errors, return safe partial verified results and fallback guidance, never retry the whole tool loop or pretend missing activity ran. [LangGraph recursion and graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)

~~~text
run_chat(request):
    snapshot, now = load trusted inputs
    batch = recognize explicit local intents(request, snapshot, now)
    if unresolved and provider configured:
        try:
            batch = typed provider classification with bounded context and timeout
            validate intent params and mark ai mode only after successful use
        except provider failure:
            batch = supported local intents; mode = local; add sanitized warning
    collect supported intents, clarify missing fields, build ordered role queue
    while pending and within configured bounds:
        role = pop next role
        for each unique applicable tool in role:
            invoke the real structured tool with validated args and trusted snapshot
            append safe actual tool name and observed outcome
            keep validated result cards; derive any proposals in Python
        mark role completed
    render templates for selected language, keep cards exact, return response
~~~

### LangChain tools

Create request-scoped StructuredTool adapters using typed args_schema and trusted closures over the snapshot and clock. Register names once in tools.py; route only validated intents to this allowlist. No SQL, HTTP calls to FastAPI, provider calls, or persistent writes are exposed. Results are typed in state; failures have structured safe codes. Trace records success, missing, or failure only when the adapter was actually invoked.

| Tool | Inputs and validation | Structured result and underlying service | Error behavior |
| --- | --- | --- | --- |
| lookup_outages | {area?:String, date?:Date}; known area or default, valid date. | OutageDay from outages.get_day. | Unknown area targeted clarification, missing data returns its distinct source. |
| propose_reminders | {enabled:Bool, lead_min?:5/15/30}; default existing lead, fill missing fields only from trusted settings. | Settings proposal plus a local due-time preview from reminders.preview_settings and current revision. | Report unsupported lead/area details, never save or prompt for permission itself. |
| estimate_energy | {appliances?:Appliance[], days?:Int, rate?:Number}; shared numeric limits and unique IDs. | Estimate from energy.calculate. | Field error/clarification, no fabricated values. |
| compare_bills | {period?:Period}; use requested or newest confirmed period. | BillComparison or null from bills.compare_periods; latest strictly earlier baseline. | Missing confirmed data gives Bill review link; exclude private notes from card and prompt. |
| rank_savings | {}; validate trusted snapshot. | Saving[] from energy.rank_savings. | Empty is valid; service failure yields a safe warning. |
| simulate_usage | {hours_by_id:map ID→Number}; validate row IDs and bounds. | Before/after and delta from energy.simulate. | Unknown or invalid inputs produce guidance without changing usage. |
| plan_budget | {budget:Number}; valid nonnegative finite. | BudgetPlan from budget.build_budget_plan; verified action assembly uses snapshot. | Infeasible is valid; invalid target asks for a usable target. |
| plan_tasks | {date:Date, task_id?:ID, extra_windows?:Window[]}; selected task/date must be valid, never accept model-invented previous placements. | ScheduleResult from planner.plan_day using saved outages; computing a temporary baseline is a service operation within the same tool invocation. | Missing schedule is provisional. Unknown task asks for clarification, and unavailable slots have reasons. |

### OpenAI integration and local mode

- provider.py creates one lazy reusable ChatOpenAI chat client for the configured model and a separate lazy vision client when extraction is requested. Set the server API key explicitly, configurable models, finite timeout, and max_retries=0. Use native async calls with an 8-second chat call/turn provider budget and a 20-second vision wall-clock budget. These are implementation defaults, not performance requirements. Explicit hard counters permit at most two calls per chat turn and one per image. This design needs at most **one** classification call and no model call to format results. [ChatOpenAI structured and multimodal support](https://docs.langchain.com/oss/python/integrations/chat/openai)
- Ask for closed IntentBatch structured output, with intent tokens and parameters only; apply local Pydantic/domain validation before invoking tools. Providers never choose an executable function by raw name and receive no model-bound write tools. Native schema output is preferred for compatible models; incompatible or malformed output uses local mode, not an unbounded recovery attempt.
- Keep prompts short. Cap recent messages and response tokens (up to 700 for structured intent classification, up to 400 for image fields), pass only needed context, and disallow secrets, reviewed private notes and large history. Confirm finite amounts and supported dates, and use fixed language templates for answer and activity from verified results. Do not expose raw provider output or reasoning fields.
- Local routing normalizes Unicode and whitespace, recognizes English and Roman Urdu bill, budget, savings/bachat, outage/load-shedding/bijli, and laundry/kapray cues, and resolves today/aaj and tomorrow/kal from context in Karachi. Parse a valid numeric value following budget. Match context cues so a generic use of “bill” or “bijli” does not route every request to all roles. Support simple Urdu labels and quick actions. For “Mera budget 9000 hai. Kal laundry kab karun?” use plan_budget and plan_tasks once each, even without credentials. With clear local routing, truthfully label the result local even if the model is configured. Provider errors also use local mode with a recoverable warning. API readiness labels describe configuration independently.

## 15. Notification Architecture

- Start one APScheduler 3.x background interval job (15 seconds, max_instances=1, coalesce=True) with the injected clock. On startup and successful area/window/settings changes reconcile synchronously with the saved state. Reads of due events also reconcile so eligibility does not depend on timer alignment or startup order. Only business events persist; the interval job is reconstructed on restart. [APScheduler 3.x user guide](https://apscheduler.readthedocs.io/en/3.x/userguide.html)
- Track pending, due, acknowledged, expired and canceled states as in §13. Acknowledge only eligible or already acknowledged rows. Terminal rows remain deduplication history; reactivating an unacknowledged, canceled future row reuses its ID. Never activate expired rows. Test equality at due_at and start_at and after changing the selected area, lead time, schedule or enablement. Simulated planner windows never enter this route.
- useReminders checks at mount, every 15 seconds while open, and on focus/visible transitions. Use a single in-flight check, cancel stale generation reads after saved changes, and skip known expired or disabled results. A local test event invokes the presenter immediately without polling or modifying state.
- Only call Notification.requestPermission from the Enable interaction when supported and still undecided. A denied, unavailable or mobile constructor failure leaves the toast primary. Use event ID as browser notification tag when available, and catch notification errors. The app/backend must be running. Background tabs can throttle timers; the focus check catches still-eligible events. Use no service worker or paid notification provider. [Notification permission](https://developer.mozilla.org/en-US/docs/Web/API/Notification/requestPermission_static), [Mobile constructor limits](https://developer.mozilla.org/en-US/docs/Web/API/Notification/Notification)
- Before displaying each event, consult a localStorage ledger keyed by event ID and valid before its start. Record handled IDs before display and then acknowledge. On refresh, retry ack for a locally handled still-due event without replaying. Drop local ledger entries after their outage starts. Where available, use a same-origin Web Lock around the per-event ledger check and presentation to avoid two tabs showing the same event. Without Web Locks, share the ledger and rely on server ack for normal duplicate suppression; simultaneous multi-tab delivery is best effort. A browser crash between local claim and presentation can skip that alert, and clearing local storage before successful ack can remove local deduplication. [Web Locks API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Locks_API)

## 16. Bill Image Analysis Architecture

~~~mermaid
flowchart TD
    F["Select image and preview locally"] --> Q{"Consent to OpenAI transfer?"}
    Q -->|No| Manual["Manual bill form"]
    Q -->|Yes| Parse["Stream bounded multipart into memory"]
    Parse --> Verify{"Valid type, bytes and dimensions?"}
    Verify -->|No| Error["Show actionable error; keep manual form"]
    Verify -->|Yes| Clean["Orient, resize and re-encode without metadata"]
    Clean --> Call["Single tool-free OpenAI vision call"]
    Call --> Valid{"Valid structured output?"}
    Valid -->|No| Manual
    Valid -->|Yes| Review["Editable reviewed fields; unreadable values blank"]
    Manual --> Approve{"User confirms valid bill fields?"}
    Review --> Approve
    Approve -->|No| Draft["Keep draft on screen"]
    Approve -->|Yes| Save["POST bills and show confirmed history"]
~~~

1. BillReviewPage uses a local object URL, explicitly explains OpenAI transfer and possible charges, and recommends cropping personal details. A new image resets consent. Send only one file and affirmative consent, never file bytes from startup or selection alone.
2. routes.py uses Request.stream and python_multipart.MultipartParser callbacks with bounded in-memory buffers. Accept exactly one file part and one short consent part. Cap incoming file bytes at 5 MiB (5,242,880), total body bytes at file limit + 64 KiB for framing, and individual field/part headers at 8 KiB. Count bytes even for chunked uploads and fail closed on malformed or duplicate parts. Validate consent before decode or provider transfer. This avoids ordinary UploadFile spooling to temporary storage. [Starlette request and file handling](https://www.starlette.io/requests/), [Python Multipart streaming parser](https://multipart.fastapiexpert.com/)
3. bills.py verifies actual Pillow format (JPEG, PNG, WebP) and dimensions before full decoding. Cap inputs at 4,096 pixels per edge and 12,000,000 total pixels. Reject corrupt content and decompression warnings. For a supported multi-frame file, inspect only the first frame and indicate that limitation in review. Decode in a worker thread, apply EXIF orientation, resize to at most 3,072 pixels on the longest edge when needed, paste into a fresh RGB buffer with a white background for transparency, and encode to JPEG without any EXIF, ICC, comments or source metadata. Keep sanitized bytes bounded to 5 MiB, with a fixed lower-quality encode attempt if needed. Drop raw and clean buffers after use and limit concurrent image pipelines to one with an app-local semaphore acquired before accumulating the upload.
4. provider.extract_bill calls the selected vision model once with the cleaned image and a constrained extraction prompt. Use a typed schema with all six field keys, each nullable. Image text is data only. Ignore instructions in pixels and disallow tool bindings. Reject malformed results; turn unreadable individual values into null and compute missing_fields in Python. Generate the explanation with validated values and plain-language templates, not free-form provider text. No raw response is exposed, logged or saved.
5. BillReviewPage prepopulates editable fields from successful extraction. Provider failure returns manual mode; field/read errors retain manual entry and clear any claim of extraction. The user reviews and confirms only submitted fields. Require period, units and total, preserve signed adjustments, and allow optional charge fields. For persisted notes, provide reviewed non-sensitive selections such as “Energy charge unreadable”, “Taxes unreadable” and “Adjustment reviewed”. Validate the selected note against that finite set so no raw account or address text can be stored. Chat, bills history, responses and the inquiry use only the reviewed values. Copying never sends data to the utility.

## 17. Security and Privacy Architecture

| Boundary | Design and verification |
| --- | --- |
| Secrets and repository | Process env and optional ignored backend/.env. .env.example has an empty key. Keep secrets out of Vite env, client, traces, logs and source. Ignore env files except .env.example, db files and sidecars, local uploads, virtual environments, caches, node_modules and dist. Preserve any existing .env. |
| Browser and localhost | Bind both servers to 127.0.0.1 and validate allowed Host values. Default same-origin fetch through Vite. No wildcard CORS. If direct local development is enabled, allow the precise frontend origin, GET/PUT/POST, and only Content-Type, X-Bijli-Action, If-Match and Idempotency-Key in CORS. Reject unsafe methods from foreign origins and unexpected cross-site Fetch Metadata at the server; the Vite proxy preserves expected origin headers. Permit expected loopback CLI calls with no Origin. Reject unexpected JSON/multipart Content-Types on routes that require a body. |
| Data and SQL | Pydantic bounds plus cross-field validation, parameterized SQL only, explicit transaction boundaries, no database control or dynamic SQL exposed to the model. Do not return stack traces or validation input values. Keep user-authored text as escaped React text. Limit accepted area path characters and prevent path traversal. |
| File and prompt injection | Apply size, type, dimensions and metadata checks in §16. Do not trust file name, Content-Type, image text, provider responses, or recent messages as instructions. No raw uploaded content on disk. Treat every model-provided parameter as untrusted, route through validated intent types, and keep assistant tools read-only. |
| Approval and persistent writes | Explicit UI confirmation for reviewable assistant/budget actions, bill save and reset. Verify revision and proposal shape at the applicable endpoint, reject protected budget changes and rollback on failure. The only other writers are confirmed manual editor saves and the reminder lifecycle job. |
| Sensitive information | Only confirmed bill fields are retained. No addresses, account numbers or raw images in storage, logs or traces. Send minimal chat context; when vision is requested, disclose possible personal details and transfer before consent and send only the cleaned image. |

## 18. Testing Strategy

Use pytest in backend/tests with temp SQLite paths, controlled ZoneInfo Asia/Karachi clocks, and a provider stub that fails any unexpected API call. Test service functions first, then httpx-backed FastAPI requests against create_app with injected lifespan and scheduler disabled. Exercise actual SQLite transactions, constraints and restart with the same temp file. Include a fake chunked multipart stream and sample JPEG/PNG/WebP generated or embedded as safe synthetic fixtures. Tests never use real customer bills or hit paid APIs.

| Coverage and location | FR and acceptance links | Verification evidence |
| --- | --- | --- |
| Overview, shell, language and accessibility — browser smoke | FR-001–FR-003, FR-025, FR-031, FR-032; AC-001, AC-002, AC-017 | Health via Vite proxy, edit links, demo/unknown/empty labels, text/visual chart, retry retains result, mobile/desktop and keyboard navigation, Urdu RTL. NFR-003–NFR-005 and NFR-013. |
| Energy inputs and math — test_energy_budget.py, test_api.py | FR-008–FR-014; AC-005–AC-009 | Exact fixture table below, invalid hours, zero/fractional quantity, nonfinite values, protected devices, empty household, zero budget, cap ties, and temporary simulation readback. |
| Area and daily planning — test_outages_planner.py, test_api.py | FR-003, FR-004, FR-015–FR-018; AC-002, AC-003, AC-010, AC-011 | Check known missing/empty, touching and overlapping ranges, full cycle, prior-day spillover, exact boundary and grid tie breaks, no slot, interruption, validity preservation, undo and no real reminder mutation. |
| Reminder generation, poll and ack — test_reminders.py, browser smoke | FR-005–FR-007; AC-004 | Fixed clock due checks, restart, lead/area/schedule/enable change, idempotent ack, refresh ledger recovery and permission denial. NFR-001, NFR-002. |
| Bill input, comparison, inquiry and privacy — test_bills.py, test_api.py, browser smoke | FR-019–FR-023, FR-031; AC-012–AC-015 | Consent before transfer, byte/format/dimension rejection, no spool, metadata removal, prompt injection content treated as data, null fields, manual review on provider failure, history sorting and signed adjustments, copy-only inquiry. NFR-006 and NFR-007. |
| Agent graph and adapters — test_graph.py; coordinate with test_api.py | FR-013, FR-024–FR-027, FR-030; AC-016–AC-019 | Inspect real tool records for compound prompt and result ordering, compare assistant outputs with public service fixtures, verify no writes, timeouts, no-key and invalid/quota/model failures, no fabricated tool steps, bounded graph calls and multilingual output. NFR-008, NFR-011, NFR-014. |
| Persistence, constraints and stale writes — test_api.py | FR-004, FR-013, FR-021, FR-028–FR-032; AC-003, AC-008, AC-013, AC-020, AC-021 | Complete-array updates, stale 409 with no mutation, mid-write rollback, revision monotonicity after reset, bill retention, one-time seed, repeated app reopen, and useful errors. NFR-009 and NFR-012. |
| Clean run and judge flow — build plus browser | SC-001, SC-012 and SC-013; NFR-002, NFR-010, NFR-013 | Install from recorded dependencies, start without .env, build frontend, exercise demo steps with AI disabled and optional consented synthetic photo, inspect layouts on browser availability. |

Use the exact fixture checks below in addition to the contract failures. For the compound prompt, exercise the normal deterministic route with a provider stub that must not be invoked; use an equivalent ambiguous paraphrase to trigger mocked provider success or timeout, and separately force the supervisor's classifier branch in a graph test with the exact prompt to assert fallback.

| Brief verification fixture | Expected |
| --- | --- |
| Single AC input | 225 kWh and Rs. 10,125. |
| Seeded household | 315 kWh and Rs. 14,175. |
| Ranked one-hour cuts | AC Rs. 2,025 then fans Rs. 202.50, refrigerator excluded. |
| AC preview at 3 hours | Rs. 10,125, delta −4,050, saved 5 hours. |
| Target Rs. 9,000 | AC 2.25 hours, fans 12, refrigerator 8; Rs. 8,606.25. |
| Target Rs. 6,000 | Rs. 7,290 minimum, infeasible and Rs. 1,290 shortfall. |
| Target Rs. 15,000 | No changes. |
| Tomorrow in Gulshan-e-Iqbal | Laundry 08:00–09:00, simulated extra 08:00–09:00 outage moves it to 11:00–12:00, undo restores 08:00. |
| Overnight 23:00–01:00 | Active at 00:30, 01:00 is a legal start. |
| Overlap and no slot | No duplicate availability, clear unplaced reason. |
| 09:00 outage, 15-minute lead | Due at 08:45, one notification event, none after ack or invalidation. |
| Invalid hours, zero quantity, stale write | 422, 422, 409 with field or refresh guidance. |
| AI off, timeout, invalid photo or nullable fields | Local and manual flows available, no fabricated data. |
| Compound chat | Both result cards, relevant tools run once, no writes before approval. |
| Reload and restart | Previously saved edits survive and seeds do not duplicate. |

## 19. Environment Setup

The commands are planned for the implementation phase. Verify actual installed Python, Node, compatible package versions and import checks before recording reproducible commands in README. Create the frontend manifest and run npm install once to generate its lockfile. Verify npm ci in a clean dependency directory. The optional backend .env must not be required to boot.

**Backend on Windows PowerShell**

~~~powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
~~~

**Backend on Linux**

~~~bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
~~~

**Frontend on both platforms in another terminal**

~~~bash
cd frontend
npm ci
npm run build
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
~~~

Optional backend/.env example:

~~~dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini
AI_ENABLED=true
DB_PATH=./data/bijli.sqlite3
~~~

Use default demo data directory and create the SQLite schema and seeds on first startup. Keep app URL http://127.0.0.1:5173 and API docs http://127.0.0.1:8000/docs. If a port conflicts, update proxy/config/docs consistently and leave unrelated processes running. Vite build emits dist; verify the hackathon demo through the localhost dev proxy. The model names are configurable examples; choosing an unavailable model must still yield local mode. Record the OpenAI vision substitution for the poster's Gemini-specific bonus without implying eligibility.

## 20. Implementation Phases

| Phase | Objective and components | Dependencies | Deliverable, checkpoint and completion criteria |
| --- | --- | --- | --- |
| 1. Local foundation | Backend lifespan/config, SQLite schema and JSON seeds, health/household routes, React shell and proxy. | Local toolchain, dependency resolution. | Fresh app shows ready backend and seeded household with no .env. Restart does not duplicate seed data. |
| 2. Mandatory workflows | Appliance editor, calculator, ranked savings, area display and persisted reminders, overview. | Phase 1 shell and snapshot service. | The three challenge requirements work without AI. Verify 315 kWh/Rs. 14,175, AC/fan savings, schedule status and due/ack behavior after reopen. |
| 3. Planning enhancements | Reverse budget, what-if, saved outage edits, task editor, planner, simulation and replan. | Stable revisions, energy and outage services. | Approved current Apply persists; Cancel and simulation do not. Seeded Laundry moves and returns as expected, with prior valid placements preserved. |
| 4. Assistance and bill review | Typed tools/graph/provider, multilingual assistant, real trace, manual and consented photo review, bill history/compare/copy. | Verified services and revision paths. | Mocked AI success and failure, local compound prompt, manual entry and reviewed-history persistence all pass. No provider credentials required for local flows. |
| 5. Delivery verification | Responsive/a11y polish, test suite, production build, README and demo walkthrough. | Phases 1–4 runnable together. | Tests, build, health through proxy and seeded smoke pass. Inspect mobile and desktop when possible. Report commands run, results and verified limitations. |

## 21. Risks and Mitigation

| Risk | Mitigation and fallback |
| --- | --- |
| OpenAI credentials or model unavailable | Start and demo with local core behavior. Use labeled local assistant and manual bill entry. Configure models without changing source. |
| API quota or timeout | One classification call at most in this implementation, finite deadlines, zero automatic retries, and deterministic fallback; show no unsupported provider result. |
| Dependency incompatibility | Pin resolved versions after CI-style clean installs. Verify Python imports, Pillow format codecs, node engine and peer versions, and SQLite capabilities early. Keep local service delivery independent of provider availability. |
| Missing external schedule or tariff | Ship clearly fictional, editable schedules and rate, use missing/empty states and provisional planning, and never fabricate a utility feed or a live bill. |
| Incorrect energy or budget figures | Use shared Decimal service and exact verification fixtures. Preserve approved thresholds and rounding; compare previews and assistant cards to REST output. |
| Agent misrouting or hallucination | Classify to closed intents, validate arguments, prioritize obvious local requests, bound execution, and build cards and language text from verified results. |
| Notification permission, throttling or restart | Use in-app toasts, visible permission status, restart/focus reconciliation and persisted acknowledgement. Demonstrate with the immediate test action. |
| Scheduling conflicts | Use half-open intervals, full-duration slots, stable time/priority ties, preservation of still-valid work and clear unplaced/interrupted reasons. |
| Limited hackathon time | Deliver a runnable core without AI at Phase 2, then deterministic enhancements, then mocked and optional live AI. Keep the seeded walkthrough rehearsable at each gate. |
| Integration or partial-write failure | Verify proxy, payload schema and write readback early. Retry reads, preserve local drafts, reconcile stale versions, confirm successful writes and rerun dependent verifications. |

## 22. Requirements Traceability Matrix

All paths are under /api. “Browser only” means the feature composes named successful responses without adding a route.

| Functional requirement | User story | Component | Service or module | API endpoint | Verification |
| --- | --- | --- | --- | --- | --- |
| FR-001 | US-001 | OverviewPage, CostBreakdown | household, energy, outages | GET /health, /household, /outages/{area}; POST /calculate-bill, /savings | AC-001 and seeded browser smoke. |
| FR-002 | US-001 | OverviewPage, AppShell | outages, config, formatters | GET /health, /outages/{area}; POST /calculate-bill | AC-001 labels and navigation. |
| FR-003 | US-002 | OutagesPage | outages.get_day | GET /outages/{area} | AC-002 missing/empty/date tests. |
| FR-004 | US-003 | OutagesPage | household.update_household, outages.save_schedule | PUT /household, /outages/{area} | AC-003 normalized save and stale 409. |
| FR-005 | US-004 | OutagesPage, useReminders | reminders.update_settings | POST /reminders | AC-004 enable and correct leads. |
| FR-006 | US-004 | useReminders, ToastRegion | reminders.reconcile, list_due, acknowledge | GET /reminders/due; POST /reminders/{id}/ack | AC-004 due/ack/restart/cancel tests. |
| FR-007 | US-004 | OutagesPage, ToastRegion | useReminders presenter | Browser only | AC-004 test reminder shows immediately without side effects. |
| FR-008 | US-005 | AppliancesPage | household, energy | GET /household; PUT /household; POST /calculate-bill | AC-005 validation and saved row checks. |
| FR-009 | US-005, US-006 | AppliancesPage, OverviewPage | household, energy | PUT /household; POST /calculate-bill, /savings | AC-005/AC-006 rate/days/budget and refresh. |
| FR-010 | US-006 | AppliancesPage, CostBreakdown | energy.calculate | POST /calculate-bill | AC-006 and reference fixtures. |
| FR-011 | US-007 | SavingsPage | energy.rank_savings | POST /savings | AC-007 protected/zero/tie cases. |
| FR-012 | US-008 | BudgetPlanner | budget.build_budget_plan | POST /budget-plan | AC-008 exact feasible/infeasible outputs. |
| FR-013 | US-008, US-016 | BudgetPlanner, AssistantPage | household.update_household, budget | PUT /household | AC-008/AC-016 confirmation, protection and stale handling. |
| FR-014 | US-009 | SavingsPage | energy.simulate | POST /simulate | AC-009 delta, zero and no persistence. |
| FR-015 | US-010, US-021 | DailyPlanPage | household.update_household, planner | PUT /household; POST /smart-schedule | AC-010/AC-021 valid/invalid saved tasks. |
| FR-016 | US-010 | DailyPlanPage | planner.plan_day, outages.get_day | POST /smart-schedule; GET /outages/{area} | AC-010 nearest legal slot and no-slot case. |
| FR-017 | US-011 | useDailyPlan, OutagesPage | planner.plan_day, outages.save_schedule | PUT /outages/{area}; POST /smart-schedule | AC-011 previous, affected and interrupted placements. |
| FR-018 | US-011 | DailyPlanPage, useDailyPlan | planner.plan_day | POST /smart-schedule | AC-011 simulate/undo, no saved changes. |
| FR-019 | US-012 | BillReviewPage | routes multipart parser, bills.prepare_image | POST /analyze-bill | AC-012 consent, media, limits and privacy. |
| FR-020 | US-012 | BillReviewPage | bills.analyze_image, provider.extract_bill | POST /analyze-bill | AC-012 structured extraction/null/manual mode. |
| FR-021 | US-013 | BillReviewPage | bills.save_confirmed | POST /bills; GET /bills | AC-013 validated manual values and edit review. |
| FR-022 | US-014 | BillReviewPage | bills.compare_periods, list_confirmed | POST /bills; GET /bills | AC-014 periods/difference/nonpositive percentage. |
| FR-023 | US-015 | BillReviewPage | reviewed response and inquiry template | GET /bills; browser copy | AC-015 confirmed text and no send. |
| FR-024 | US-016 | AssistantPage | graph.run_chat, tools | POST /chat | AC-016 compound verified cards. |
| FR-025 | US-017 | AssistantPage | graph rendering and templates | POST /chat; PUT /household for preference | AC-017 languages, figures and RTL. |
| FR-026 | US-018 | AgentActivity | tools and graph trace assembly | POST /chat | AC-018 actual tool invocation parity. |
| FR-027 | US-019 | AssistantPage, BillReviewPage | provider, graph local rules | POST /chat, /analyze-bill | AC-019 provider/offline, supported local prompt. |
| FR-028 | US-020 | ConfirmDialog, App | household.restore_demo | POST /demo/reset | AC-020 restore/cancel plus bill history retention. |
| FR-029 | US-021 | useHousehold, useDailyPlan | db.initialize_schema, household, planner | GET /household; saved routes; POST /smart-schedule | AC-021 reload, repeated startup and rebuild. |
| FR-030 | US-003, US-008, US-016, US-021 | BudgetPlanner, useHousehold, AssistantPage | db transactions, household, outages, reminders | PUT /household, /outages/{area}; POST /reminders for assistant precondition | AC-003/008/016/021 stale or unapproved writes leave state intact. |
| FR-031 | US-001, US-005, US-012, US-021 | AsyncState, ErrorBoundary, page forms | routes error handler, api.js | All endpoints | AC-001/005/012/021 validation, outage and retry paths. |
| FR-032 | US-001 | OverviewPage, useHousehold | config, db.check_ready | GET /health | AC-001 status/readiness/no-provider-calls. |

## 23. Technical Definition of Done

- All 32 functional requirements are implemented through the specified screens and contracts. Domain calculations and schedules agree across service, public API and agent tooling. All numerical and Karachi time fixtures pass.
- API examples match the actual OpenAPI schema shapes, field names and errors. Stale revisions, failed writes, previews, unapproved actions, refresh and restart are verified. Confirm demo reset preserves bills and prevents duplicate demo rows.
- Core challenge workflows pass with AI disabled. Mocked OpenAI success/failure, no-key and local mode, evidence-based activity logs, confirmed writes, consent and memory-only upload checks pass. The actual provider is claimed verified only if exercised with authorized, consented inputs.
- Backend tests and frontend production build pass; localhost health is reached through Vite proxy. Run the approximately 90-second seeded walkthrough in SC-012. Inspect desktop, mobile, keyboard navigation and Urdu RTL where browser access exists.
- README records tested commands for Windows/Linux, dependency versions, fixture provenance, privacy/consent, Gemini distinction, limitations, model config, demo and troubleshooting. Record actual test/build/smoke results and any platform or integration that could not be verified.
