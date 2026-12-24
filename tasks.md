# Bijli Buddy AI — Implementation Tasks

## 1. Implementation Overview

- **Project** — Bijli Buddy AI, CodeStorm Hack Day Karachi, Task 5, Power at home.
- **Sources** — [Project_Brief.md](Project_Brief.md), [AGENTS.md](AGENTS.md), [spec.md](spec.md), and [plan.md](plan.md). Use the brief for scope, the specification for acceptance, the plan for design and this file for execution order.
- **Objective** — Deliver a runnable single-household app for electricity estimates, ranked savings and outage schedules with reminders first. Then deliver budget planning, previews, daily scheduling, multilingual assistance and reviewed bills.
- **Task conventions** — T001 onward are stable task IDs. Each `[US-nnn]` names the primary story; §7 also lists shared coverage. `After` names direct dependencies in addition to phase prerequisites. `[P]` permits parallel execution only within the listed groups in §5 when prerequisites are verified. Paths are relative to the repository root.
- **Priorities** — P1 is the mandatory offline MVP and its foundations, P2 is planning and manual review, and P3 is the assistant and optional-provider workflow. All approved features are required for delivery.
- **Execution rules** — Read `AGENTS.md` first and follow `spec.md` and `plan.md`. Inspect existing files and preserve unrelated work and secrets. Execute in dependency order, one logical group at a time. Verify the real entry point and record commands, observed results and any blockers in the progress log. Mark `[x]` and update phase counts only after verification. Diagnose and fix recoverable errors independently and continue unaffected work when a dependency is blocked. Record the concrete blocker, affected task IDs and missing evidence. Keep failed or unverified tasks unchecked and stay within approved scope.

## 2. Prerequisites

- Have the four source documents in the root and a local PowerShell or Linux shell. Inspect repository status before implementation. Commands that depend on Git apply when a checkout is present.
- Use Python 3.11+, local `backend/.venv`, SQLite with the features in plan.md §11, Node.js 22.12+ on the Node 22 line, npm, and a modern browser. Install the approved packages through project manifests during implementation.
- Use localhost only. The frontend development origin is `http://127.0.0.1:5173`, the backend is `http://127.0.0.1:8000`, and the API docs are at `http://127.0.0.1:8000/docs`. Keep the Vite proxy aligned with the backend port and leave unrelated processes running.
- OpenAI is optional at runtime. Core workflows, deterministic fallback and manual bills run without credentials or `backend/.env`. For optional live chat/vision, use server-side `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_VISION_MODEL` and `AI_ENABLED` as in `backend/.env.example`. Photo transfer requires explicit consent. Automated tests use local doubles with zero live API calls.

### Command notation for later execution

Run backend commands from `backend` and npm commands from `frontend` in separate terminals. In the phase checks, `bbpy` invokes Python from `backend/.venv`. Define it once per backend terminal after creating the virtual environment.

**Windows PowerShell**

~~~powershell
cd backend
python -m venv .venv
function bbpy { & .\.venv\Scripts\python.exe @args }
bbpy -m pip install -r requirements.txt
bbpy -m pip check
bbpy -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
~~~

**Linux**

~~~bash
cd backend
python3 -m venv .venv
bbpy() { .venv/bin/python "$@"; }
bbpy -m pip install -r requirements.txt
bbpy -m pip check
bbpy -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
~~~

**Frontend on either platform**

~~~bash
cd frontend
npm ci
npm run build
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
~~~

The initial manifest task uses `npm install` once to generate the lockfile before verifying `npm ci`. Start Uvicorn and run the build after their entry points exist. Check health through the proxy with `Invoke-RestMethod http://127.0.0.1:5173/api/health` in PowerShell or `curl --fail http://127.0.0.1:5173/api/health` on Linux.

## 3. Implementation Phases

Phases 1–2 cover foundation, 3–6 mandatory workflows, 7–9 planning enhancements, 10–14 assistance, bill review and final integration, and 15–17 delivery verification. The seeded dashboard lands before the MVP gate. Custom window editing joins planning in Phase 9. Confirmed bill comparison is a prerequisite to the Phase 10 tool.

### Phase 1. Project Initialization

**Objective** — Establish the approved local toolchain and reproducible manifests without creating feature stubs.

**Dependencies** — Start from the repository root and use the project documents in §2.

**Related requirements** — Setup only. See plan.md §§3, 6, 7 and 19; no user story applies to toolchain or directory setup.

**Tasks**

- [x] T001 Inspect the root, applicable `AGENTS.md`, tracked changes if Git is initialized, and any existing manifests before selecting the established paths in `plan.md` §7. Record existing work and compatibility constraints in the implementation session.
- [x] T002 Prepare the planned `backend/services`, `backend/agents`, `backend/data`, `backend/tests`, `frontend/src/pages`, `frontend/src/components`, and `frontend/src/hooks` directories as their files are introduced; initialize `backend/services/__init__.py` and `backend/agents/__init__.py`. (After T001.)
- [x] T003 [P] Add root `.gitignore` rules for local environment files, databases and sidecars, uploads, environments, caches and npm build artifacts; keep `backend/.env.example` eligible for source control. (After T002.)
- [x] T004 [P] Write `backend/.env.example` with a blank OpenAI key, configurable chat and vision models, `AI_ENABLED`, and the backend-relative default database path. (After T002.)
- [x] T005 [P] Declare only the approved Python runtime and test dependencies in `backend/requirements.txt`; follow the Python 3.11 minimum, Pydantic 2 and APScheduler 3.x constraints. (After T002.)
- [x] T006 [P] Declare the React, Vite, Tailwind, Lucide and Recharts toolchain and `dev`/`build` scripts in `frontend/package.json`; align React, React DOM and react-is and compatible Vite plugins. (After T002.)
- [x] T007 [P] Create local `backend/.venv`, install `backend/requirements.txt`, run `bbpy -m pip check` and validate imports for FastAPI, Pydantic, APScheduler, Pillow, python-multipart and the AI libraries; record tested package versions in the manifest. (After T003, T005.)
- [x] T008 [P] Generate `frontend/package-lock.json` with `npm install` in `frontend`, verify a clean `npm ci` and `npm ls --depth=0`, and retain the resolved lockfile. (After T003, T006.)
- [x] T009 Configure the JSX and Tailwind Vite plugins, 127.0.0.1 development binding, and an unrewritten `/api` proxy to `http://127.0.0.1:8000` in `frontend/vite.config.js`; add the Tailwind import to `frontend/src/styles.css` and the root mount to `frontend/index.html`. (After T008.)

**Verification** — Run `python --version`, `node --version`, `npm --version`, `git status --short` if the directory is a Git checkout, `bbpy -m pip check`, and `npm ls --depth=0` in `frontend`. Confirm the Vite configuration retains the exact localhost proxy target and the example key is blank.

**Checkpoint** — Python and npm environments resolve the approved packages, the npm lockfile supports `npm ci`, and local data and credentials are ignored.

### Phase 2. Foundational Infrastructure

**Objective** — Start both local services with a seeded household, canonical storage and a navigable shell that exposes only working views.

**Dependencies** — Phase 1 package and proxy checks (T007, T009).

**Related requirements** — US-001, US-002, US-005, US-006, US-021. FR-001, FR-002, FR-008, FR-009, FR-029, FR-030, FR-031, FR-032. BR-001, BR-002, BR-023, BR-025, BR-026, BR-027, BR-028, BR-033, BR-034.

**Tasks**

- [x] T010 [P] Implement typed environment loading in `backend/config.py`, giving process variables precedence and resolving the optional `.env`, JSON data and SQLite paths relative to `backend`; provide the no-key defaults and injected Karachi clock boundary. (After T004, T007.)
- [x] T011 [P] [US-005] Write all ten BR-027 wattage presets with stable IDs in `backend/data/appliances.json`; keep the preset list separate from active rows. (After T002.)
- [x] T012 [P] [US-002] Write the three fictional Karachi areas and exact BR-026 repeating windows with demo provenance in `backend/data/schedules.json`. (After T002.)
- [x] T013 [P] [US-006] Write the fictional 30-day, Rs. 45/kWh and Rs. 9,000 flat energy-only inputs in `backend/data/tariffs.json`. (After T002.)
- [x] T014 [P] [US-021] Write Gulshan-e-Iqbal, the BR-027 active AC/fans/refrigerator rows, BR-028 Laundry, English, and reminder defaults of off and 15 minutes in `backend/data/demo.json`. (After T002.)
- [x] T015 [P] Define the shared Household, Appliance, Preset, Task, Settings and Error response/request models in `backend/schemas.py` with strict boundary types, finite numeric serialization and offset timestamps; add feature-specific models with their routes later. (After T007.)
- [x] T016 Implement the eight-table SQLite model from `plan.md` §11 in `backend/db.py`, including prepared queries, foreign keys, indexes, WAL, busy timeout, user_version and short read/immediate-write transaction primitives. (After T010, T015.)
- [x] T017 [US-021] Implement one-transaction schema initialization and seed validation in `backend/db.py`; insert the singleton and related seed rows once, and reuse the same validated inputs for later restore. (After T011, T012, T013, T014, T016.)
- [x] T018 [US-021] Implement snapshot reads and the shared revision-checked patch path in `backend/services/household.py` and `backend/db.py`; preserve stable IDs, increment revision once per meaningful change and make supplied arrays atomic whole-list replacements. (After T017.)
- [x] T019 [US-001] Add GET `/api/health` and GET/PUT `/api/household` adapters and common sanitized error handling in `backend/routes.py`; expose numeric amounts and readiness from configuration and SQLite without contacting OpenAI. (After T018.)
- [x] T020 [US-001] Expose `create_app` and `app` in `backend/main.py` with lifespan seed initialization, dependency injection, local Host/Origin checks, and route-template logging; allow the exact configured local origin when direct development access is enabled. (After T019.)
- [x] T021 [P] [US-021] Build temporary-file SQLite, fixed Karachi clock and fail-on-network provider fixtures in `backend/tests/conftest.py`; verify health, initialization, revision conflicts and complete rollback on a failing write in `backend/tests/test_api.py`. (After T020.)
- [x] T022 [P] [US-001] Implement the shared relative Fetch client in `frontend/src/api.js` with JSON/form handling, normalized errors, AbortSignal and health/household operations. (After T009, T020.)
- [x] T023 [P] [US-001] Create `frontend/src/components/AppShell.jsx`, `frontend/src/components/AsyncState.jsx`, `frontend/src/components/ErrorBoundary.jsx`, `frontend/src/components/ConfirmDialog.jsx`, and `frontend/src/components/ToastRegion.jsx` for layout, loading/empty/error/retry, render recovery, focus-safe confirmation and announcements. (After T009.)
- [ ] T024 [US-021] Implement `frontend/src/hooks/useHousehold.js` with initial health/household loading, request ordering, revision-aware writes, canonical refresh and preservation of prior verified data or drafts on failure. (After T022.)
- [ ] T025 [US-001] Mount `frontend/src/main.jsx` and `frontend/src/App.jsx`; register the seven planned hashes as the route model and expose only implemented destinations. Render readiness, seeded household and recovery in `frontend/src/pages/OverviewPage.jsx`. (After T023, T024.)

**Verification** — From `backend`, run `bbpy -m pytest -q tests/test_api.py`. Start both services using §2. Fetch `/api/health` and `/api/household` through the Vite origin, open Overview without `.env`, and restart the backend using the same database. Verify one household, three active appliances, one Laundry task and no duplicate rows.

**Checkpoint** — Health shows data readiness and configuration status without network calls. The seeded Overview renders through the proxy, restart preserves state, and foundation tests pass.

### Phase 3. Area-Based Load-Shedding Schedules

**Objective** — Deliver the P1 area and date lookup, including trustworthy current/next results. Custom window writes are introduced in Phase 9 with the P2 replanning work.

**Dependencies** — Phase 2 snapshots and navigation (T018, T025), with seeded windows from T012.

**Related requirements** — US-001, US-002, US-003. FR-001, FR-002, FR-003, FR-004, FR-029. BR-001, BR-010, BR-011, BR-012, BR-023, BR-026, BR-033, BR-034.

**Tasks**

- [x] T026 [P] [US-002] Implement cyclic schedule validation and normalization in `backend/services/outages.py`; reject matching endpoints, merge touching/overlapping coverage across midnight and handle continuous day coverage without a fabricated outage start. (After T017.)
- [x] T027 [P] [US-003] Implement normalized area registration/selection in `backend/services/household.py` and `backend/db.py`; a newly named area has no schedule until windows are explicitly saved. (After T018.)
- [x] T028 [P] [US-001] Add Rs., kWh, Asia/Karachi instant and schedule-source display helpers in `frontend/src/formatters.js` with explicit missing and continuous-coverage labels. (After T025.)
- [x] T029 [US-002] Implement dated projection and current/next lookup in `backend/services/outages.py` using elapsed and future Karachi dates, prior-day spillover, half-open bounds, source and missing/empty states. (After T026, T027.)
- [x] T030 [US-002] Wire GET `/api/outages/{area}` in `backend/routes.py` with typed OutageDay/date handling in `backend/schemas.py`; return 404 for an unknown area and a successful missing state for a registered area. (After T020, T029.)
- [x] T031 [P] [US-002] Exercise seeded windows, touching/overlapping intervals, continuous coverage and 23:00–01:00 spillover at 00:30/01:00 in `backend/tests/test_outages_planner.py`; cover missing, empty, unknown and bad date responses in `backend/tests/test_api.py`. (After T021, T030.)
- [x] T032 [P] [US-002] Connect area/date calls in `frontend/src/api.js`; build `frontend/src/pages/OutagesPage.jsx` and register it in `frontend/src/App.jsx` with today/tomorrow timelines, an area picker and custom area name, current end/next start and source labels. (After T025, T028, T030.)

**Verification** — From `backend`, run `bbpy -m pytest -q tests/test_outages_planner.py tests/test_api.py`. In the app, switch demo and a newly named area, inspect today and tomorrow, and distinguish no supplied schedule from a confirmed-empty fixture.

**Checkpoint** — Known-area lookup, selected area persistence, dated timelines, provenance and boundary behavior work without an OpenAI key.

### Phase 4. Outage Reminders

**Objective** — Deliver durable due events and browser/in-app presentation without an external notification dependency.

**Dependencies** — Phase 3 area model and normalized outages (T029, T032), with SQLite transitions from T016.

**Related requirements** — US-004. FR-005, FR-006, FR-007, FR-029, FR-030. BR-016, BR-017, BR-018, BR-023, BR-034.

**Tasks**

- [x] T033 [US-004] Implement reminder settings and event upsert/query/ack SQL in `backend/db.py`, preserving unique area/start and stable event IDs with terminal history and guarded state transitions. (After T016, T029.)
- [x] T034 [US-004] Implement `backend/services/reminders.py` with a rolling 48-hour horizon, due/expiry clocks, cancelled and reactivated events, idempotent acknowledgement and transactional settings/area reconciliation. (After T033.)
- [x] T035 [US-004] Add typed POST `/api/reminders`, GET `/api/reminders/due` and POST `/api/reminders/{id}/ack` in `backend/routes.py` and `backend/schemas.py`; reconcile reads, validate 5/15/30-minute leads and enforce assistant reminder action headers and revision when present. (After T030, T034.)
- [x] T036 [US-004] Start and stop the one APScheduler 3.x reconciliation job in `backend/main.py`; use startup reconciliation, 15-second coalesced runs, one job instance and the injectable disabled scheduler for tests. Reconcile area changes within `backend/services/household.py` writes. (After T020, T035.)
- [x] T037 [P] [US-004] Add deterministic timing, restart, stale assistant precondition, duplicate, expiry, settings/area invalidation and repeat-ack cases to `backend/tests/test_reminders.py`. (After T021, T036.)
- [x] T038 [P] [US-004] Implement `frontend/src/hooks/useReminders.js` and its request helpers in `frontend/src/api.js`; poll at startup, focus and every 15 seconds with one in-flight request, use a local handled-event ledger and supported Web Locks, and retry acknowledgement without replay. (After T032, T035.)
- [x] T039 [US-004] Wire enable/disable, lead time, click-triggered browser permission, optional browser notification and in-app toast fallback in `frontend/src/pages/OutagesPage.jsx` and `frontend/src/App.jsx` and `frontend/src/hooks/useReminders.js`; use the same presenter for immediate, nonpersisted test reminders. (After T036, T038.)
- [ ] T040 [US-004] Run the targeted fixed-clock check for the single 08:45 event and no post-ack, disabled or changed-area delivery in `backend/tests/test_reminders.py`; confirm the permission-denied test toast and refresh deduplication through `frontend/src/pages/OutagesPage.jsx`. (After T037, T039.)

**Verification** — From `backend`, run `bbpy -m pytest -q tests/test_reminders.py tests/test_api.py`. Use a fixed clock for the 09:00 event due at 08:45 with a 15-minute lead. In the app, deny browser permission, check immediate test toast, then check refresh and acknowledgement behavior.

**Checkpoint** — One scheduled event is shown per ID through normal refresh, due and expiry boundaries pass, and settings changes suppress obsolete alerts.

### Phase 5. Appliance Management and Bill Estimation

**Objective** — Enable household appliance edits and deterministic itemized monthly energy and cost estimates.

**Dependencies** — Phase 2 canonical patch/seed (T018, T011) and Phase 4 integrated local shell (T040).

**Related requirements** — US-001, US-005, US-006. FR-001, FR-008, FR-009, FR-010, FR-029, FR-031. BR-001, BR-002, BR-003, BR-004, BR-023, BR-025, BR-027, BR-034.

**Tasks**

- [x] T041 [US-005] Add appliance/rate/days/budget validation and budget-zero handling in `backend/schemas.py` and `backend/services/household.py`; preserve full-array revision rules, manual protected-row edits and preset suggestions. (After T018, T036.)
- [x] T042 [US-006] Implement `calculate` and shared Decimal marginal/row helpers in `backend/services/energy.py` with no intermediate unit rounding, numeric results, empty-list zero totals and flat energy-only assumptions. (After T041.)
- [x] T043 [US-006] Expose POST `/api/calculate-bill` in `backend/routes.py` and `backend/schemas.py`; fill omitted fields from the saved snapshot and treat explicit overrides and an empty array as previews. (After T035, T042.)
- [x] T044 [P] [US-006] Add 225 kWh/Rs. 10,125 single-AC and 315 kWh/Rs. 14,175 demo checks, zero usage, numeric response assertions, invalid hours and quantity 422, and array replacement rollback coverage in `backend/tests/test_energy_budget.py` and `backend/tests/test_api.py`. (After T043.)
- [x] T045 [P] [US-005] Build `frontend/src/pages/AppliancesPage.jsx` and the relevant `frontend/src/api.js` operations for preset/custom add, edit and delete, minimum/protection, rate/days/budget, equivalent runtime guidance, form errors and saved estimate refresh. (After T028, T039, T043.)
- [x] T046 [P] [US-006] Create reusable `frontend/src/components/CostBreakdown.jsx` with Recharts bars from the estimate and an equivalent text breakdown; use a responsive container and an explicit empty state. (After T008, T028.)
- [x] T047 [US-001] Add appliance breakdown, monthly cost/kWh, budget gap and assumptions to `frontend/src/pages/OverviewPage.jsx`; register `frontend/src/pages/AppliancesPage.jsx` in `frontend/src/App.jsx` and link the estimate card to it. (After T045, T046.)

**Verification** — From `backend`, run `bbpy -m pytest -q tests/test_energy_budget.py tests/test_api.py`. In Appliances, add a preset and a custom device, edit and delete, then refresh. Check invalid hours and zero quantity show field errors without replacing the last save.

**Checkpoint** — The single AC yields 225 kWh and Rs. 10,125; the demo yields 315 kWh and Rs. 14,175. The list and calculation inputs persist and the chart matches the results.

### Phase 6. Ranked Savings Recommendations

**Objective** — Rank realistic reductions and close the no-key mandatory MVP gate.

**Dependencies** — Phases 3–5 outage/reminder and estimate flows (T040, T044, T047).

**Related requirements** — US-001, US-002, US-004, US-005, US-006, US-007. FR-001, FR-002, FR-003, FR-006, FR-008, FR-010, FR-011, FR-032. BR-001, BR-003, BR-004, BR-005, BR-010, BR-018, BR-025, BR-027, BR-033.

**Tasks**

- [x] T048 [US-007] Implement `rank_savings` in `backend/services/energy.py` using the shared calculation, a cut of at most one hour within minimums, protected/zero exclusions and sorting by savings then ID. (After T042.)
- [x] T049 [US-007] Expose POST `/api/savings` through `backend/routes.py` with empty-input and ranked Saving output schemas in `backend/schemas.py`. (After T043, T048.)
- [x] T050 [P] [US-007] Cover AC Rs. 2,025, fans Rs. 202.50, protected refrigerator, ties, minimum-capped cuts and no recommendations in `backend/tests/test_energy_budget.py`. (After T044, T049.)
- [x] T051 [P] [US-007] Implement `frontend/src/pages/SavingsPage.jsx` and the savings request in `frontend/src/api.js`; display ranked per-appliance hours, kWh and money saved with an explicit empty state. (After T032, T047, T049.)
- [x] T052 [US-001] Register Savings in `frontend/src/App.jsx` and complete the mandatory `frontend/src/pages/OverviewPage.jsx` summary with selected area, next outage/countdown, top saving, status labels and direct editor links. (After T039, T047, T051.)
- [ ] T053 [US-001] Run SC-001 through `frontend/src/pages/OverviewPage.jsx`, `frontend/src/pages/OutagesPage.jsx`, `frontend/src/pages/AppliancesPage.jsx` and `frontend/src/pages/SavingsPage.jsx` with OpenAI unavailable. Confirm 315 kWh/Rs. 14,175, the two savings, area display, reminder behavior and persistence across refresh. (After T031, T040, T050, T052.)

**Verification** — From `backend`, run `bbpy -m pytest -q tests/test_energy_budget.py tests/test_outages_planner.py tests/test_reminders.py tests/test_api.py`; from `frontend`, run `npm run build`. Start the app with no key and complete T053.

**MVP checkpoint** — All three mandatory hackathon workflows function without OpenAI, and reported estimates, savings, selected area and applicable reminder settings survive refresh.

### Phase 7. Reverse Budget Planner

**Objective** — Build a reviewable reverse budget proposal with server-validated application and no silent writes.

**Dependencies** — Mandatory MVP gate T053. Use the energy helpers from T042 and transaction path from T018.

**Related requirements** — US-008. FR-012, FR-013, FR-030, FR-031. BR-002, BR-007, BR-008, BR-009, BR-023, BR-034.

**Tasks**

- [x] T054 [US-008] Implement `build_budget_plan` in `backend/services/budget.py` with nonnegative Decimal targets, independent minimum cost, frozen protected rows, marginal-cost and ID order, 0.25-hour reductions, infeasibility/shortfall and changed-row results. (After T053.)
- [x] T055 [US-008] Define BudgetPlan and POST `/api/budget-plan` in `backend/schemas.py` and `backend/routes.py`; quote the source revision, validate zero and positive targets, and leave the saved household intact. (After T049, T054.)
- [x] T056 [US-008] Implement `X-Bijli-Action: budget-apply` in `backend/routes.py` and `backend/services/household.py`; rederive against the transaction's snapshot, compare the reviewed complete array and budget, reject stale/altered or protected-row changes and retain ordinary manual edits. (After T055.)
- [x] T057 [P] [US-008] Add zero, Rs. 9,000/6,000/15,000, minimum-step boundary, protected rows, preview readback, stale 409 and atomic Apply cases to `backend/tests/test_energy_budget.py` and `backend/tests/test_api.py`. (After T050, T056.)
- [x] T058 [P] [US-008] Build `frontend/src/components/BudgetPlanner.jsx` and connect it through `frontend/src/pages/SavingsPage.jsx` and `frontend/src/api.js`; show original/proposed usage and totals, heuristic, minimum, feasibility and shortfall, with explicit Apply/Cancel and stale regeneration. (After T051, T056.)
- [ ] T059 [US-008] Verify AC-008 through `frontend/src/components/BudgetPlanner.jsx`: Cancel leaves saved values intact, current Apply refreshes them, and a stale or altered proposal is rejected and can be regenerated. (After T057, T058.)

**Verification** — Run `bbpy -m pytest -q tests/test_energy_budget.py tests/test_api.py` from `backend`. Preview all three budget fixtures, Cancel, Apply a current proposal, and repeat with a stale revision.

**Checkpoint** — Rs. 9,000 yields Rs. 8,606.25; Rs. 6,000 yields minimum Rs. 7,290/shortfall Rs. 1,290; Rs. 15,000 changes nothing. Only approved, matching proposals save.

### Phase 8. What-If Energy Simulator

**Objective** — Expose temporary appliance usage overrides with a shared calculator and a provably unchanged saved baseline.

**Dependencies** — Confirmed appliance and budget behaviors (T043, T059).

**Related requirements** — US-009. FR-014, FR-030. BR-002, BR-003, BR-004, BR-006, BR-023.

**Tasks**

- [x] T060 [US-009] Implement `simulate` in `backend/services/energy.py` to validate known IDs and legal hours, calculate before/after from a copy and return signed cost delta. (After T059.)
- [x] T061 [US-009] Expose POST `/api/simulate` in `backend/routes.py` and `backend/schemas.py` with `hours_by_id`, before, after and delta_cost; return 404 for unknown IDs and 422 for invalid overrides. (After T056, T060.)
- [x] T062 [P] [US-009] Test the exact AC preview fixture, empty overrides, invalid IDs/hours and persisted baseline readback in `backend/tests/test_energy_budget.py` and `backend/tests/test_api.py`. (After T057, T061.)
- [x] T063 [P] [US-009] Add per-appliance what-if sliders, 250 ms debouncing, cancellation of superseded reads, before/after totals and Reset in `frontend/src/pages/SavingsPage.jsx` and `frontend/src/api.js`. (After T058, T061.)
- [ ] T064 [US-009] Verify AC-009 through `frontend/src/pages/SavingsPage.jsx`, including reset and reload with no saved usage change. (After T062, T063.)

**Verification** — Run `bbpy -m pytest -q tests/test_energy_budget.py tests/test_api.py` from `backend`. Change demo AC to 3 hours through Savings, inspect the signed delta, reset, then reload saved appliances.

**Checkpoint** — The preview shows Rs. 10,125 and −Rs. 4,050; reset restores the baseline and the saved AC remains at 5 hours.

### Phase 9. Smart Household Scheduler

**Objective** — Save custom repeating schedules and household tasks, derive full-duration slots, and replan with a reversible temporary outage.

**Dependencies** — Area lookup/normalization T029, reminder reconciliation T034, revision-checked saves T018, and Phase 8 verification T064.

**Related requirements** — US-002, US-003, US-004, US-010, US-011, US-021. FR-003, FR-004, FR-006, FR-015, FR-016, FR-017, FR-018, FR-029, FR-030. BR-010, BR-011, BR-012, BR-013, BR-014, BR-015, BR-017, BR-018, BR-023, BR-026, BR-028, BR-034.

**Tasks**

- [x] T065 [US-003] Implement revision-checked `save_schedule` in `backend/services/outages.py` and `backend/db.py`; write normalized user-entered or confirmed-empty windows atomically and reconcile real reminders in the same transaction. (After T029, T034, T064.)
- [x] T066 [US-003] Add PUT `/api/outages/{area}` in `backend/routes.py` and `backend/schemas.py`; return normalized windows and revision and reject unknown areas, equal endpoints and stale writes. (After T065.)
- [x] T067 [P] [US-003] Add the repeating-window editor and confirmed empty-list save to `frontend/src/pages/OutagesPage.jsx` and its update client in `frontend/src/api.js`; preserve drafts on validation/409 and refresh the saved source after success. (After T039, T066.)
- [x] T068 [P] [US-010] Implement household Task validation in `backend/schemas.py` and `backend/services/household.py` for stable IDs, same-day 15-minute fields, priority, valid bounds and optional 24:00 day-end; persist task list edits through the existing whole-array write. (After T018, T066.)
- [x] T069 [US-010] Implement `plan_day` slot selection in `backend/services/planner.py`; combine normalized dated outages and contiguous task duration on a 15-minute grid, order by priority/deadline/ID and select closest start with earlier tie break, with provisional and unplaced reasons. (After T029, T068.)
- [x] T070 [US-011] Extend `backend/services/planner.py` to use prior placements, retain historical and still-valid slots, flag interrupted tasks, reallocate affected future work, and apply temporary extra windows without writing saved inputs. (After T069.)
- [x] T071 [US-010] Wire POST `/api/smart-schedule` in `backend/routes.py` and `backend/schemas.py` with validated date, extra windows and previous slots, returning slots, moves, unplaced reasons and warnings. (After T066, T070.)
- [x] T072 [P] [US-011] Add custom-window save, overlap/overnight, no-slot, stable priority, unaffected positions, interruption, tomorrow/Laundry/undo, real reminder isolation and restart task persistence cases in `backend/tests/test_outages_planner.py`, `backend/tests/test_reminders.py` and `backend/tests/test_api.py`. (After T031, T037, T062, T071.)
- [x] T073 [P] [US-011] Implement baseline and temporary scenario handling in `frontend/src/hooks/useDailyPlan.js`; connect planner requests in `frontend/src/api.js` and reconcile saved area or outage changes with previous placements and revision-aware refresh. (After T067, T071.)
- [x] T074 [US-010] Build `frontend/src/pages/DailyPlanPage.jsx` and register it in `frontend/src/App.jsx`; connect task editor, date, availability, slots, unplaced/interrupted reasons, old/new positions, Simulate outage and Undo. (After T073.)
- [ ] T075 [US-011] Verify AC-003, AC-010 and AC-011 through `frontend/src/pages/OutagesPage.jsx` and `frontend/src/pages/DailyPlanPage.jsx`, including previous slots, stale writes, exact demo move and unchanged real schedules/reminders. (After T072, T074.)

**Verification** — Run `bbpy -m pytest -q tests/test_outages_planner.py tests/test_reminders.py tests/test_api.py` from `backend`. Save touching and overnight windows, confirm stale-write recovery, and run the tomorrow/Laundry scenario and Undo from Daily plan.

**Checkpoint** — Normalized edits persist and reconcile reminders. Tomorrow's Laundry moves 08:00–09:00 → 11:00–12:00 for the simulation and returns on undo, with real reminders and the saved schedule intact.

### Phase 10. LangChain Tools and OpenAI Integration

**Objective** — Prepare verified service adapters, a lazy provider and deterministic local intent handling. Land the bill comparison service here so its tool has a real dependency.

**Dependencies** — All deterministic energy, outage and planner services are verified (T059, T064, T075). Bill schema/storage exists from T016.

**Related requirements** — US-014, US-016, US-019. FR-022, FR-024, FR-027, FR-030. BR-019, BR-020, BR-021, BR-029, BR-030, BR-031, BR-032.

**Tasks**

- [x] T076 [P] [US-014] Implement confirmed bill read/write queries in `backend/db.py` and deterministic `list_confirmed`/`compare_periods` in `backend/services/bills.py`; choose the latest strictly earlier period, emit nulls for missing comparisons and percentage only for positive previous values. (After T016, T075.)
- [x] T077 [P] [US-019] Implement the lazy chat adapter in `backend/agents/provider.py` for configured `ChatOpenAI` structured intent classification, finite deadline, zero automatic retries, request call counter and sanitized missing-key/model/quota/timeout/invalid-output failures. (After T007, T010, T075.)
- [x] T078 [P] [US-016] Define discriminated Intent and IntentBatch models plus validated tool argument/result variants in `backend/agents/state.py`; keep revision, provider budget and trusted snapshot separate from user or model arguments. (After T015, T075.)
- [x] T079 [US-019] Implement deterministic English/Roman Urdu cues, supported Urdu labels, numeric budget extraction, Karachi relative dates, clarifications and quick actions in `backend/agents/graph.py`; cover the exact compound demo request without a model call. (After T077, T078.)
- [x] T080 [US-016] Implement typed `estimate_energy`, `rank_savings`, `simulate_usage` and `plan_budget` adapters in `backend/agents/tools.py`; bind a trusted snapshot, reuse energy/budget services and deny all write inputs. Keep SQL, executable code and HTTP loopbacks outside the tool boundary. (After T054, T060, T078.)
- [x] T081 [US-016] Add `lookup_outages`, `propose_reminders`, `compare_bills` and `plan_tasks` to `backend/agents/tools.py`; wire the shared outage, read-only reminder preview, bill-comparison and planner services and map safe typed failures. Add the read-only settings preview to `backend/services/reminders.py`. (After T034, T070, T076, T080.)
- [x] T082 [P] [US-014] Add no-prior, missing-value, nonpositive prior, signed difference and Rs. 10,000 → Rs. 12,000 comparison (+Rs. 2,000 and +20%) cases to `backend/tests/test_bills.py`. (After T076.)
- [x] T083 [P] [US-016] Add `backend/tests/test_graph.py` coverage for the eight tool contracts, service parity, validated arguments, privacy-safe failures, zero writes and provider-adapter missing-key/timeout behavior with no live model calls. (After T021, T079, T081.)

**Verification** — Run `bbpy -m pytest -q tests/test_bills.py tests/test_graph.py` from `backend`. Verify each tool uses its real service against a fixed snapshot, with a provider double that fails unexpected network calls.

**Checkpoint** — Eight read-only tool adapters invoke deterministic services, checked with typed inputs and outputs. Provider absence has no effect on core services.

### Phase 11. LangGraph Multi-Agent Workflow

**Objective** — Compile one bounded graph that runs required capabilities once, derives proposals safely, and reports actual public tool outcomes.

**Dependencies** — Phase 10 validated tools, local router and provider (T081, T079, T083, T082).

**Related requirements** — US-016, US-017, US-018, US-019. FR-013, FR-024, FR-025, FR-026, FR-027, FR-030. BR-009, BR-029, BR-030, BR-031, BR-032.

**Tasks**

- [x] T084 [US-016] Complete graph state in `backend/agents/state.py` with pending/completed roles, validated parameters, request-scoped snapshot, results, warnings, revision-bound actions, actual trace, mode and counters. (After T078, T083.)
- [x] T085 [US-016] Implement Supervisor in `backend/agents/graph.py`: prefer local routing, classify unresolved requests with the typed provider, validate unique intents, ask for missing inputs and order prerequisites before dependent roles. (After T079, T084.)
- [x] T086 [US-016] Implement Outage and Bill Intelligence nodes in `backend/agents/graph.py`, executing only allowlisted tools and retaining source, confirmed fields, explainable local results and reviewable reminder proposals. (After T081, T085.)
- [x] T087 [US-016] Implement Savings/Budget and Smart Planning nodes in `backend/agents/graph.py`, producing verified cards and complete revision-bound budget actions without writes. (After T086.)
- [x] T088 [US-016] Add StateGraph entry, conditional dispatch, role completion, fallback/error edges and termination in `backend/agents/graph.py`; enforce four roles, eight tool calls, recursion limit 20, the two-call chat ceiling and at most one classifier call in this design. (After T087.)
- [x] T089 [US-018] Implement actual invocation trace and localized response assembly in `backend/agents/graph.py`; use verified outputs for figures, dates and warnings, and omit private reasoning or unexecuted steps. (After T088.)
- [x] T090 [US-016] Compile one graph during lifespan in `backend/main.py` and inject request-time clock/provider/DB snapshots through `backend/agents/graph.py`; ensure startup makes zero model calls. (After T036, T089.)
- [x] T091 [US-016] Add `backend/tests/test_graph.py` cases for actual tool and order parity, English/Urdu/Roman Urdu, controlled provider success/timeout/quota/model/malformed-output, exact compound local result, graph bounds and no mutation before approval. (After T083, T090.)

**Verification** — Run `bbpy -m pytest -q tests/test_graph.py` from `backend`. Assert the exact compound prompt has two cards, actual budget/plan traces once each and an unchanged revision; run ambiguous provider-success and forced classification fallback cases.

**Checkpoint** — One graph compiles per app lifespan, respects role/tool/model limits and produces only verified answers, typed proposals and actual activity in success and fallback modes.

### Phase 12. AI Assistant

**Objective** — Expose the graph in a multilingual assistant with real activity, typed cards and explicit review actions.

**Dependencies** — Compiled and verified graph T091, confirmed approval T056 and reminder settings T035.

**Related requirements** — US-004, US-008, US-016, US-017, US-018, US-019. FR-005, FR-013, FR-024, FR-025, FR-026, FR-027, FR-030, FR-031. BR-009, BR-016, BR-029, BR-030, BR-031, BR-032, BR-033, BR-034.

**Tasks**

- [x] T092 [US-016] Expose POST `/api/chat` in `backend/routes.py` and `backend/schemas.py` with language, bounded recent messages, mode, typed cards/actions, warnings and public trace; pass request context to the compiled graph. (After T071, T091.)
- [x] T093 [P] [US-016] Add httpx-backed success and local-fallback chat cases to `backend/tests/test_api.py`; compare exact card numbers/slots and true tool outcomes, assert no saved revision change on chat, and cover stale reminder/budget approvals. (After T072, T092.)
- [x] T094 [P] [US-018] Create `frontend/src/components/AgentActivity.jsx` to render only actual tool names and safe outcomes, including an honest no-activity state when applicable. (After T023, T092.)
- [x] T095 [US-017] Build `frontend/src/pages/AssistantPage.jsx`, register it in `frontend/src/App.jsx`, and add chat requests in `frontend/src/api.js`. Use session-only messages, selected/saved language, English/Urdu/Roman Urdu, RTL Urdu, suggested prompts, labeled mode, quick actions and renderable card/error states. (After T074, T092, T094.)
- [x] T096 [US-016] Connect budget actions to `frontend/src/components/BudgetPlanner.jsx` and reminder actions to explicit review/permission controls in `frontend/src/pages/AssistantPage.jsx` and `frontend/src/hooks/useReminders.js`; send the action headers and If-Match where specified and recover from stale proposals. (After T039, T058, T095.)
- [ ] T097 [US-019] Verify AC-016–AC-019 through `frontend/src/pages/AssistantPage.jsx` with no key and with controlled provider results; check the two-card local prompt, language selection, honest activity and zero writes until approval. (After T093, T096.)

**Verification** — Run `bbpy -m pytest -q tests/test_api.py tests/test_graph.py` from `backend`. Submit the exact Roman Urdu demo prompt, verify both cards and one trace item per actual tool, check English and RTL Urdu, and compare saved state before and after an explicit action.

**Checkpoint** — POST /api/chat and the Assistant view show supported responses, cards, honest fallback, safe activity and no writes without UI approval.

### Phase 13. Electricity Bill Image Analysis

**Objective** — Complete manual bill entry and confirmed history before adding consented image extraction and review.

**Dependencies** — Phase 10 bill domain (T076, T082), provider adapter T077, and Phase 12 review surfaces T097.

**Related requirements** — US-012, US-013, US-014, US-015, US-019. FR-019, FR-020, FR-021, FR-022, FR-023, FR-027, FR-029, FR-031. BR-004, BR-009, BR-019, BR-020, BR-021, BR-022, BR-023, BR-031, BR-032, BR-034.

**Tasks**

- [x] T098 [US-013] Implement `save_confirmed` in `backend/services/bills.py` and complete its write queries in `backend/db.py`. Validate required reviewed period/units/total, allow signed adjustments and safe note choices, and make UUID4 retry keys return the same row or 409 on different reviewed data. (After T076, T097.)
- [x] T099 [US-013] Expose POST and GET `/api/bills` in `backend/routes.py` and `backend/schemas.py`; return confirmed history newest-first and validated prior-period comparison results with no raw image fields. (After T092, T098.)
- [x] T100 [P] [US-013] Build manual entry and confirmed save flows in `frontend/src/pages/BillReviewPage.jsx`, `frontend/src/App.jsx` and `frontend/src/api.js`; include reviewed charge fields and safe note choices, retain the draft on error, reuse the retry key, and distinguish actual bill totals from cost estimates. (After T095, T099.)
- [x] T101 [P] [US-014] Verify verified-field persistence, signed adjustments, history ordering and comparison, absent prior values, idempotent retries and restart readback in `backend/tests/test_bills.py` and `backend/tests/test_api.py`. (After T082, T093, T099.)
- [x] T102 [US-015] Add history, difference and percentage display, drill-down and a copy-only inquiry derived from reviewed values in `frontend/src/pages/BillReviewPage.jsx`; omit unavailable fields and unsupported appliance claims. (After T100, T101.)
- [x] T103 [P] [US-012] Implement in-memory image preparation in `backend/services/bills.py`: verify actual JPEG/PNG/WebP type, 5 MiB input and 4,096 px per edge and 12,000,000 total pixels, reject corrupt or excessively large images, use only the first frame of a supported multi-frame file, orient and re-encode without metadata, and drop temporary buffers. (After T098.)
- [x] T104 [P] [US-012] Implement a separate lazy, tool-free vision extraction call in `backend/agents/provider.py` and nullable field types in `backend/agents/state.py`; enforce the one-call/20-second bounds and sanitize invalid or unavailable provider outcomes. (After T077, T098.)
- [x] T105 [US-012] Implement POST `/api/analyze-bill` with bounded streaming multipart `file` and `consent=true` handling in `backend/routes.py` and the analyze response in `backend/schemas.py`; call `backend/services/bills.py` for cleaned image extraction, field/missing-field validation and manual fallback without saving or spooling raw files. (After T099, T103, T104.)
- [x] T106 [P] [US-012] Add local photo preview, URL cleanup, transfer/cost disclosure, affirmative per-image consent, editable extraction with any first-frame limitation and labeled manual fallback in `frontend/src/pages/BillReviewPage.jsx` and `frontend/src/api.js`. (After T102, T105.)
- [x] T107 [P] [US-012] Cover consent before transfer, chunked/parser/size/type/dimension inputs, invisible-image instructions as untrusted data, no disk spooling, metadata removal, nullable extraction, provider timeout and no save on analyze in `backend/tests/test_bills.py` and `backend/tests/test_api.py`. (After T101, T105.)
- [ ] T108 [US-015] Verify AC-012–AC-015 through `frontend/src/pages/BillReviewPage.jsx`: no-key manual save, comparison, copy without send, edited extraction, fallback and retained confirmed history. (After T106, T107.)

**Verification** — Run `bbpy -m pytest -q tests/test_bills.py tests/test_api.py` from `backend`. Save and compare two manual periods without credentials, copy an inquiry, and review a synthetic mocked extraction with a null field. Check denial and timeout and invalid upload recovery.

**Checkpoint** — A successful reviewed save survives restart and retry without duplication. Manual bills work without AI; consent, bounds, no raw-image spooling and null extraction fields are verified.

### Phase 14. Dashboard Integration

**Objective** — Synchronize Overview with all completed workflows and expose the separately confirmed demo restore.

**Dependencies** — Mandatory dashboard T052, saved planning T075, assistant T097, and confirmed bill history T108.

**Related requirements** — US-001, US-020, US-021. FR-001, FR-002, FR-028, FR-029, FR-030, FR-031, FR-032. BR-001, BR-003, BR-004, BR-010, BR-023, BR-024, BR-025, BR-026, BR-027, BR-028, BR-033, BR-034.

**Tasks**

- [x] T109 [US-020] Implement confirmed transactional demo restore in `backend/services/household.py` and `backend/db.py` using the validated seed data. Add POST `/api/demo/reset` in `backend/routes.py` and `backend/schemas.py`; bump revision, restore demo/custom-area state, turn reminders off, retain terminal ledger and keep confirmed bills. (After T036, T065, T098, T108.)
- [x] T110 [P] [US-020] Add missing confirmation, cancellation/readback, failed-write atomicity, monotonic revision, retained bill history and one-time seed restart checks to `backend/tests/test_api.py`. (After T107, T109.)
- [x] T111 [P] [US-020] Wire Restore demo household through `frontend/src/App.jsx`, `frontend/src/components/ConfirmDialog.jsx` and `frontend/src/api.js`; list affected data and bill-history preservation before explicit confirmation and refresh the canonical household afterward. (After T106, T109.)
- [x] T112 [US-001] Finish revision-bracketed grouped refresh in `frontend/src/hooks/useHousehold.js` and connect the exact post-write values and last-valid state in `frontend/src/pages/OverviewPage.jsx`; verify clock offset countdown, budget gap, AI/vision indicators, provenance, chart and deep links after editor saves. (After T052, T073, T095, T111.)
- [ ] T113 [US-001] Verify AC-001, AC-020 and AC-021 through `frontend/src/pages/OverviewPage.jsx` and `frontend/src/pages/BillReviewPage.jsx`: refresh, restart, status and saved revisions align; cancel and confirmed restore keep existing history intact. (After T110, T112.)

**Verification** — Run `bbpy -m pytest -q tests/test_api.py` from `backend`; edit appliances and selected area, change a schedule and return to Overview. Save a bill, adjust household values, test restore Cancel and then confirmed Apply, and verify retained history.

**Checkpoint** — Overview reports a coherent post-save revision and clear demo/current-mode labels. Restore resets the disclosed household scope, keeps confirmed bill history and remains atomic.

### Phase 15. UI/UX Refinement

**Objective** — Apply the approved design system and verify accessible, responsive behavior across all seven views.

**Dependencies** — End-to-end functional screens and synchronized dashboard T113.

**Related requirements** — US-001, US-005, US-017, US-021. FR-001, FR-002, FR-008, FR-025, FR-031. BR-001, BR-010, BR-033, BR-034.

**Tasks**

- [x] T114 [US-001] Apply `plan.md` §9 navy/yellow palette, system fonts, spacing, radii, focus/contrast, reduced motion and breakpoints to `frontend/src/styles.css`. (After T113.)
- [x] T115 [P] [US-001] Finalize desktop sidebar, compact mobile navigation, history/hash transitions and focus after navigation in `frontend/src/components/AppShell.jsx` and `frontend/src/App.jsx`. (After T114.)
- [x] T116 [P] [US-021] Unify loading skeletons, recovery/empty states, modal focus and toast announcements in `frontend/src/components/AsyncState.jsx`, `frontend/src/components/ErrorBoundary.jsx`, `frontend/src/components/ConfirmDialog.jsx` and `frontend/src/components/ToastRegion.jsx`. (After T114.)
- [x] T117 [P] [US-017] Finish responsive chart/text alternatives in `frontend/src/components/CostBreakdown.jsx` and Urdu logical layout, `lang`/`dir` and number/time isolation in `frontend/src/pages/AssistantPage.jsx`. (After T114.)
- [x] T118 [P] [US-005] Check and correct field labels, visible errors, draft retention, control hit targets and success/reset feedback in `frontend/src/pages/OutagesPage.jsx`, `frontend/src/pages/AppliancesPage.jsx`, `frontend/src/pages/SavingsPage.jsx`, `frontend/src/pages/DailyPlanPage.jsx` and `frontend/src/pages/BillReviewPage.jsx`. (After T114.)
- [ ] T119 [US-001] Run the seven-screen responsive, keyboard, RTL and recovery walkthrough through `frontend/src/App.jsx` and verify the production build. Capture any specific accessibility or mobile gaps for regression verification. (After T115, T116, T117, T118.)

**Verification** — Run `npm run build` in `frontend`. At desktop and narrow/mobile widths, keyboard-navigate all seven views at normal and 200% zoom, test visible focus, text chart alternatives, Urdu RTL, denied browser notifications, and loading/error/empty transitions.

**Checkpoint** — Screens use the planned visual system and responsive navigation. Primary actions are operable, feedback is readable with keyboard and assistive semantics, and no mock controls or decorative data are present.

### Phase 16. Testing and Quality Assurance

**Objective** — Verify the complete delivery with repeatable tests, acceptance fixtures, no-key end-to-end smoke and security/persistence checks.

**Dependencies** — All feature, integration and UI gates, including T119, T113, T108 and T091.

**Related requirements** — US-001, US-012, US-016, US-019, US-021. FR-001–FR-032. BR-001–BR-034.

**Tasks**

- [x] T120 Run all suites under `backend/tests` with `bbpy -m pytest -q`; cross-check the brief §9 exact calculations, budget cases, Karachi scheduling/alerts, 422/409 cases, provider outages, compound chat and reload/restart results. (After T037, T044, T072, T093, T107, T110, T119.)
- [ ] T121 [US-001] Run `npm run build` using `frontend/package.json` and check the running localhost `/api/health` through `frontend/vite.config.js`, with no OpenAI key and no `.env` in an isolated verification checkout. (After T120.)
- [ ] T122 [US-021] Exercise saved edit/reload/restart, mandatory estimates/savings/outages/reminders, budget review, simulation undo, seeded replanning and demo restore from `frontend/src/App.jsx`; verify unchanged drafts on failure and history preserved. (After T053, T113, T121.)
- [ ] T123 [US-019] Exercise the no-key compound assistant, actual activity and explicit approval through `frontend/src/pages/AssistantPage.jsx`, then verify manual bills, comparison and copy through `frontend/src/pages/BillReviewPage.jsx`. Use mocks for vision/provider failure and never require a live key for this check. (After T097, T108, T122.)
- [x] T124 [US-012] Audit `backend/config.py`, `backend/routes.py`, `backend/services/bills.py`, `backend/agents/provider.py` and `.gitignore` against BR-019/020/030/032 and NFR-006/007: no key in client/logs, exact local origins, no raw image writes or retained personal data, and blocks on unauthorized proposals and transfer. (After T123.)
- [ ] T125 Resolve reproduced failures from the preceding gates in their owning plan files using the linked FR/AC test as the first check. Add a regression case in the relevant `backend/tests` suite if existing tests would miss it; rerun that suite, `bbpy -m pytest -q`, `npm run build` and the affected browser paths before closing the phase. (After T124.)

**Verification** — Run `bbpy -m pytest -q` in `backend` and `npm run build` in `frontend`, then the health-through-proxy and full no-key browser flow. Compare results to the brief §9 and spec SC-001–SC-013.

**Checkpoint** — Targeted and full regression suites pass, normal user paths succeed without an OpenAI key, and evidence either verifies optional checks or names the concrete blocker.

### Phase 17. Documentation and Hackathon Preparation

**Objective** — Publish reproducible setup and demo instructions, then verify the project as a judge will use it.

**Dependencies** — Phase 16 regression gate T125, with observed results from T120, T121, T122 and T123.

**Related requirements** — US-001, US-004, US-008, US-011, US-012, US-013, US-016, US-020. FR-001–FR-032. BR-001–BR-034.

**Tasks**

- [ ] T126 Write `README.md` with verified Windows PowerShell/Linux setup, exact commands and the observed verification results, tested package versions, optional config and local endpoints, architecture and API docs pointers, demo data/reset, privacy, limitations, troubleshooting and the OpenAI/Gemini bonus distinction. (After T125.)
- [x] T127 [US-020] Add the approximately 90-second judge walkthrough to `README.md`: restore demo, show Rs. 14,175 and ranked savings, preview Rs. 9,000 and the protected refrigerator, simulate tomorrow's outage and undo, test a reminder, ask the Roman Urdu prompt, and finish with manual bill review or a consented sample photo. (After T126.)
- [ ] T128 Rehearse `README.md` from the seeded demo and verify the final Definition of Done. Record the commands and results, platform/browser coverage, and any unverified optional provider path in `README.md` and the progress log in `tasks.md`. (After T119, T125, T127.)

**Verification** — Follow `README.md` from a clean local setup, check both platform command variants where available, open `/docs` and the frontend via localhost, rehearse SC-012 and record observed results and unchecked optional paths.

**Checkpoint** — README accurately documents installation, configuration, limitations and verification, and a fresh seeded demo is reproducible without an AI key.

## 4. Task Dependency Graph

The arrows show phase gates. Task-level prerequisites are listed after each task in §3.

~~~mermaid
flowchart TD
    P1["Project Initialization"]
    P1 --> P2["Foundational Infrastructure"]
    P2 --> P3["Area-Based Load-Shedding Schedules"]
    P3 --> P4["Outage Reminders"]
    P4 --> P5["Appliance Management and Bill Estimation"]
    P5 --> P6["Ranked Savings and Offline MVP"]
    P6 --> P7["Reverse Budget Planner"]
    P7 --> P8["What-If Energy Simulator"]
    P8 --> P9["Smart Household Scheduler"]
    P9 --> P10["LangChain Tools and OpenAI Integration"]
    P10 --> P11["LangGraph Multi-Agent Workflow"]
    P11 --> P12["AI Assistant"]
    P12 --> P13["Electricity Bill Image Analysis"]
    P13 --> P14["Dashboard Integration"]
    P14 --> P15["UI/UX Refinement"]
    P15 --> P16["Testing and Quality Assurance"]
    P16 --> P17["Documentation and Hackathon Preparation"]
~~~

## 5. Parallel Execution Opportunities

Run the groups below only after every member's prerequisites are verified. Finish earlier serial work before starting the next group. Apply the active session's permissions and delegation rules.

| Parallel tasks | Independence |
| --- | --- |
| T003, T004, T005, T006 | Ignore rules, the environment example and the two manifests are separate files. |
| T007, T008 | Backend dependency resolution and npm dependency resolution use separate manifests and environments. |
| T010, T011, T012, T013, T014, T015 | Configuration, schema models and the four seed datasets are separate files. |
| T021, T022, T023 | Backend verification fixtures, browser request adapter and shared presentation components use separate paths. |
| T026, T027, T028 | Cyclic interval calculation, saved area persistence and display formatting use separate paths. |
| T031, T032 | With lookup and formatting ready, backend tests and the view use separate files. |
| T037, T038 | Committed reminder endpoints allow concurrent backend event tests and frontend polling. |
| T044, T045, T046 | Backend tests, appliance editing, and the standalone chart have separate paths. |
| T050, T051 | A fixed ranking contract allows concurrent backend tests and frontend rendering. |
| T057, T058 | Verified Apply semantics allow concurrent backend cases and frontend approval controls. |
| T062, T063 | The simulation contract supports independent backend cases and slider interactions. |
| T067, T068 | Window editing consumes the existing contract while task validation changes backend schemas and household services. |
| T072, T073 | Backend schedule tests and frontend baseline coordination have separate paths. |
| T076, T077, T078 | Deterministic bill logic, the lazy provider and typed intents own separate files. |
| T082, T083 | Bill comparison tests and agent/tool fixture tests use separate suites. |
| T093, T094 | HTTP integration tests and the activity panel are independent once the chat contract exists. |
| T100, T101 | Browser manual entry and backend persistence tests are independent after bills endpoints. |
| T103, T104 | Image sanitization and model extraction are separate modules until the upload route joins them. |
| T106, T107 | After image analysis is wired, browser review and server upload tests use separate files. |
| T110, T111 | Backend restore checks and frontend confirmation are independent once Restore is callable. |
| T115, T116, T117, T118 | After CSS tokens are ready, navigation, feedback, chart/RTL and form refinements have disjoint write paths. |

Keep shared-file edits sequential. SQLite initialization follows schema and fixtures (T016 → T017 → T018). Introduce route contracts before dependent clients and tests. Complete reminder reconciliation before installing the job (T034 → T035 → T036) and approval defenses before wiring frontend saves. Keep the graph sequence T084 → T085 → T086 → T087 → T088 → T089 → T090 → T091. Rehearse after regression passes.

## 6. Critical Path

| Delivery gate | Critical sequence and minimum result |
| --- | --- |
| Mandatory MVP | T001–T009 → T010–T025 → T026–T032 → T033–T040 → T041–T047 → T048–T053. The seeded backend and shell, lookup and reminders, estimates and ranked savings come together at T053. All three workflows work without a key and applicable edits survive refresh. |
| Unique enhancements | T054–T059 → T060–T064 → T065–T075 for reverse budget, temporary what-if and daily replanning. T076 and T098–T102 deliver manual bill comparison and review, followed by demo restore and dashboard synchronization at T109–T113. |
| AI enhancements | T076–T083 → T084–T091 → T092–T097, then T103–T108 for consented vision plus manual fallback. Bill comparison precedes the corresponding tool. |
| Final polish | T114–T119 → T120–T125 → T126–T128. Verify accessible layouts, regression results, setup and the judge walkthrough. |

The MVP can be demonstrated after Phase 6. All approved later features remain in scope for final completion.

## 7. Requirements Traceability Matrix

The first matrix uses the specification's story, functional requirement and business rule relationships. Verification tasks cover the story acceptance criteria and applicable suites. The second table maps quality requirements and success criteria.

| User Story ID | Functional Requirement ID | Business Rule ID | Related task IDs | Acceptance and verification task IDs |
| --- | --- | --- | --- | --- |
| US-001 | FR-001, FR-002, FR-031, FR-032 | BR-001, BR-003, BR-004, BR-010, BR-025, BR-033, BR-034 | T019, T025, T028, T047, T052, T112, T115 | AC-001 · T021, T053, T113, T119, T121 |
| US-002 | FR-003 | BR-010, BR-011, BR-012, BR-026 | T012, T026, T029, T030, T032 | AC-002 · T031, T053, T075 |
| US-003 | FR-004, FR-030 | BR-010, BR-011, BR-012, BR-023, BR-034 | T027, T065, T066, T067 | AC-003 · T031, T072, T075 |
| US-004 | FR-005, FR-006, FR-007 | BR-016, BR-017, BR-018 | T033, T034, T035, T036, T038, T039 | AC-004 · T037, T040, T053 |
| US-005 | FR-008, FR-009, FR-031 | BR-002, BR-003, BR-027, BR-034 | T011, T041, T045, T047, T118 | AC-005 · T044, T053, T122 |
| US-006 | FR-009, FR-010 | BR-001, BR-002, BR-003, BR-004, BR-025 | T013, T042, T043, T045, T046, T047 | AC-006 · T044, T053, T120 |
| US-007 | FR-011 | BR-002, BR-005, BR-027 | T048, T049, T051, T052 | AC-007 · T050, T053 |
| US-008 | FR-012, FR-013, FR-030 | BR-002, BR-007, BR-008, BR-009, BR-034 | T054, T055, T056, T058 | AC-008 · T057, T059, T120 |
| US-009 | FR-014 | BR-002, BR-003, BR-004, BR-006 | T060, T061, T063 | AC-009 · T062, T064, T122 |
| US-010 | FR-015, FR-016 | BR-004, BR-012, BR-013, BR-014, BR-028 | T068, T069, T071, T073, T074 | AC-010 · T072, T075 |
| US-011 | FR-017, FR-018 | BR-011, BR-012, BR-014, BR-015, BR-018 | T065, T066, T070, T071, T073, T074 | AC-011 · T072, T075, T122 |
| US-012 | FR-019, FR-020, FR-031 | BR-019, BR-020, BR-031, BR-032, BR-034 | T022, T103, T104, T105, T106 | AC-012 · T107, T108, T124 |
| US-013 | FR-021 | BR-004, BR-009, BR-020 | T098, T099, T100 | AC-013 · T101, T108, T123 |
| US-014 | FR-022 | BR-020, BR-021 | T076, T099, T102 | AC-014 · T082, T101, T108 |
| US-015 | FR-023 | BR-021, BR-022, BR-030 | T076, T102 | AC-015 · T108, T123 |
| US-016 | FR-013, FR-024, FR-030 | BR-009, BR-029, BR-030, BR-032 | T078, T080, T081, T084, T085, T086, T087, T088, T090, T092, T096 | AC-016 · T083, T091, T093, T097 |
| US-017 | FR-025 | BR-029, BR-030, BR-031, BR-033 | T079, T089, T095, T117 | AC-017 · T091, T097, T119 |
| US-018 | FR-026 | BR-029, BR-030, BR-032 | T081, T089, T094 | AC-018 · T091, T093, T097 |
| US-019 | FR-027 | BR-030, BR-031, BR-032 | T077, T079, T085, T095, T105, T106 | AC-019 · T083, T091, T097, T107, T123 |
| US-020 | FR-028 | BR-009, BR-023, BR-024, BR-025, BR-026, BR-027, BR-028 | T017, T109, T111, T127 | AC-020 · T110, T113, T122, T128 |
| US-021 | FR-015, FR-029, FR-030, FR-031 | BR-009, BR-018, BR-023, BR-034 | T014, T016, T017, T018, T024, T073, T112, T116 | AC-021 · T021, T072, T101, T110, T113, T122 |

| Non-functional requirement or success criterion | Verification tasks |
| --- | --- |
| NFR-001, NFR-002 | T037, T040, T053, T122 |
| NFR-003, NFR-004, NFR-005 | T113, T119 |
| NFR-006, NFR-007 | T107, T124 |
| NFR-008 | T044, T050, T083, T091 |
| NFR-009 | T021, T072, T110, T122 |
| NFR-010, NFR-013 | T119, T121, T128 |
| NFR-011, NFR-014 | T083, T091, T107, T123 |
| NFR-012 | T021, T059, T110, T125 |
| SC-001, SC-002, SC-003 | T044, T050, T053 |
| SC-004, SC-005, SC-006, SC-007 | T040, T057, T059, T064, T075, T120 |
| SC-008, SC-009, SC-010 | T097, T107, T108, T123 |
| SC-011, SC-012, SC-013 | T113, T121, T122, T128 |

## 8. Progress Tracking

Update this table when a task changes from `[ ]` to `[x]`. Status values are Not started, In progress, Blocked and Complete. A blocked task remains unchecked.

| Phase | Total tasks | Completed tasks | Remaining tasks | Status |
| --- | ---: | ---: | ---: | --- |
| 1. Project Initialization | 9 | 9 | 0 | Complete |
| 2. Foundational Infrastructure | 16 | 14 | 2 | Blocked |
| 3. Area-Based Load-Shedding Schedules | 7 | 7 | 0 | Complete |
| 4. Outage Reminders | 8 | 7 | 1 | Blocked |
| 5. Appliance Management and Bill Estimation | 7 | 7 | 0 | Complete |
| 6. Ranked Savings Recommendations | 6 | 5 | 1 | Blocked |
| 7. Reverse Budget Planner | 6 | 5 | 1 | Blocked |
| 8. What-If Energy Simulator | 5 | 4 | 1 | Blocked |
| 9. Smart Household Scheduler | 11 | 10 | 1 | Blocked |
| 10. LangChain Tools and OpenAI Integration | 8 | 8 | 0 | Complete |
| 11. LangGraph Multi-Agent Workflow | 8 | 8 | 0 | Complete |
| 12. AI Assistant | 6 | 5 | 1 | Blocked |
| 13. Electricity Bill Image Analysis | 11 | 10 | 1 | Blocked |
| 14. Dashboard Integration | 5 | 4 | 1 | Blocked |
| 15. UI/UX Refinement | 6 | 5 | 1 | Blocked |
| 16. Testing and Quality Assurance | 6 | 2 | 4 | Blocked |
| 17. Documentation and Hackathon Preparation | 3 | 1 | 2 | Blocked |
| **Total** | **128** | **111** | **17** | **Blocked on live verification** |

### Verification and blocker log

- 2026-12-25 — Installed and checked the pinned Python packages with project-local uv, ran a clean `npm ci` and `npm ls --depth=0`, and passed `npm run build` on Node.js 26.5.1. All seven React pages and their navigation rendered in-process. The OpenAPI schema exposes all 18 approved operations.
- 2026-12-25 — 34 backend tests passed using the in-process FastAPI test client and a socket-free test event loop. Exact estimates, savings, budget and Karachi planning fixtures, reminder identity and expiry, SQLite reopen and rollback, local/controlled AI, and image validation/manual fallback were verified. No live OpenAI calls were made.
- 2026-12-25 — Live verification is blocked in this Windows session. The standard Uvicorn process stalled creating asyncio's loopback socket. The Vite listener was announced, but terminal connections to localhost were refused and browser control expired before it could inspect the dashboard. Browser interaction, live proxy health, the full judge rehearsal, Linux execution and live OpenAI remain unverified. Follow the regular-terminal steps in README.md and record the observed receipts before closing the remaining tasks.
- Supabase/Vercel follow-up — Applied PostgreSQL migration 001 to a dedicated schema, then reran it to confirm idempotency. Verified the seeded estimate, a saved edit across app restarts, stale revision rejection, exact origin checks and reminder polling through FastAPI against Supabase. Restored the original demo budget after the check. The 38-test backend suite passed in-process, and the production frontend build passed. A signed-in Vercel project with a server-side `DATABASE_URL` is required to verify the hosted URL.

## 9. Final Definition of Done

The checks below summarize the completion gates. Mark the linked execution tasks on observed evidence.

- ☐ Mandatory estimates, ranked savings, area schedules and reminders work without OpenAI (T053, T122).
- ☐ All approved enhancements work end to end, including custom windows, budget Apply/Cancel, what-if reset, scheduling/replanning and confirmed bill review, history and copy-only inquiry (T059, T064, T075, T108).
- ☐ Frontend/backend integrations use real endpoints, with working navigation, meaningful loading/error states and no placeholder controls (T122, T123, T119).
- ☐ Approved agent capabilities, three language modes, actual tool summaries, revision-safe approvals and local fallback pass mocked and no-key checks (T091, T097, T123).
- ☐ All brief calculation, Karachi time and reminder fixtures pass with the unit, API, graph and regression suites (T120, T125).
- ☐ Backend starts on localhost, health is reachable through the frontend proxy and the frontend production build passes (T121).
- ☐ Database survives reload/restart, rejects stale or partial changes and restores demo state while preserving confirmed bill history (T110, T113, T122).
- ☐ No hardcoded secrets, raw photo persistence, unauthorized model writes or unresolved critical errors remain (T124, T125).
- ☐ `README.md` is complete and the seeded judge walkthrough succeeds. Optional paths that could not be verified have a documented blocker (T126, T127, T128).
