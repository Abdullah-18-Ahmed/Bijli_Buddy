# AGENTS.md

These instructions apply across the Bijli Buddy AI repository. Imperatives and **must** statements are mandatory. **Prefer** and **recommended** identify defaults that may be adapted to the existing code.

## 1. Project Overview

- **Bijli Buddy AI** is a local, single-household electricity planning app for Karachi families, built for CodeStorm Hack Day Karachi, Task 5, “Power at home.”
- Help households answer when an outage is scheduled, what appliance usage could cost, and which changes could bring their estimated energy cost within budget.
- Deliver the appliance cost estimate, ranked savings, and area outage schedules with reminders first. All three must work without an OpenAI key. Keep each stage runnable as budget planning, simulation, daily scheduling, bill review, and multilingual assistance are added.
- Limit the app to localhost, one household, local persistence, fictional demo defaults, and user-entered data. Label schedules by source and energy costs as flat-rate estimates. Bill review handles user-supplied or user-confirmed information.

## 2. Project Documentation Hierarchy

| File | Authority and purpose |
| --- | --- |
| `Project_Brief.md` | Original product requirements, scope, delivery order, and acceptance examples. |
| `AGENTS.md` | Persistent repository-wide engineering and coding-agent instructions. |
| `spec.md` | Functional specification derived from the brief, including expected behavior and contracts. |
| `plan.md` | Technical implementation plan that implements the specification within the engineering boundaries. |
| `tasks.md` | Executable work items and verified completion status derived from the plan. |
| `README.md` | Verified setup, usage, and handoff information for developers and judges. |

- Follow applicable higher-priority system and developer instructions, then the user's current explicit directions, then applicable repository guidance. Apply more specific directory guidance within its scope, subject to higher-priority instructions.
- Use the brief to resolve product scope and requirements, and this file to resolve engineering practice. Carry those decisions through the specification, plan, and tasks. A downstream document may refine a requirement within scope. Changing a requirement or an engineering boundary requires explicit approval.
- If a material contradiction remains, identify the conflicting passages and continue unaffected work. Ask for a decision only when the conflict blocks work that would change scope, behavior, or an engineering boundary.

## 3. Approved Technology Stack

| Area | Approved stack |
| --- | --- |
| Frontend | React.js, Vite, JavaScript JSX, Tailwind CSS with its matching Vite integration, Lucide React, Recharts, React state and a shared data hook, native Fetch API. |
| Backend | Python 3.11+, FastAPI, Uvicorn, Pydantic, SQLite through `sqlite3`, python-dotenv, python-multipart, Pillow, and tzdata. |
| Agent and vision | LangChain, langchain-openai, LangGraph, and the OpenAI API. |
| Scheduling and data | APScheduler 3.x, Browser Notifications API, and local JSON datasets. |
| Tests | Pytest and httpx for backend and HTTP tests, plus the Vite production build and end-to-end smoke verification. |

- Keep dependencies within the approved stack unless an explicit decision authorizes an addition. Use project-local installs, verify compatibility and imports, record tested Python dependencies, and commit the npm lockfile during implementation.
- OpenAI is the sole approved AI provider. Keep model IDs configurable, and keep the core workflows independent of credentials. Document the OpenAI vision substitution for the poster's Gemini photo bonus in the README. Never claim Gemini bonus eligibility.

## 4. Architectural Principles

- Keep React responsible for presentation, input, previews, and feedback. Keep FastAPI responsible for the REST contract, validation, and dispatch to backend services. Use relative `/api` requests through the Vite proxy.
- Put calculations, outage normalization, reminder lifecycle, planning, and bill comparisons in reusable Python services. REST endpoints and LangChain tools must call those services directly.
- Treat SQLite as the canonical source of saved household state and its revision. Use local JSON for fictional seeds and reference defaults. Seed once and preserve edits across reloads and restarts.
- Keep calculations and slot selection deterministic. Use `Decimal` internally for energy and cost calculations, round money at display, and handle schedule dates and times in `Asia/Karachi`.
- Limit agent orchestration to intent selection, validated tool calls, summaries, and proposals. Prefer modules with clear responsibilities and simple call paths.

## 5. Repository Structure Guidelines

Prefer the brief's layout for new code. Adapt existing compatible files in place.

| Location | Responsibility |
| --- | --- |
| `frontend/src/App.jsx`, `api.js`, `styles.css` | App shell, shared API client, and shared styles. |
| `frontend/src/components/`, `pages/`, `hooks/` | Reusable UI, views, and shared household data hooks. |
| `backend/main.py`, `schemas.py`, `db.py` | FastAPI entry point and lifespan, Pydantic contracts, and SQLite initialization and queries. |
| `backend/services/` | Energy, budget, outage, planning, reminder, and bill business rules. |
| `backend/agents/` | Typed state, graph orchestration, LangChain tools, and OpenAI provider setup. Keep tool adapters in `tools.py` while that remains readable. |
| `backend/data/`, `backend/tests/` | Local JSON datasets and Pytest coverage with isolated temporary databases. |
| `backend/requirements.txt`, `backend/.env.example`, frontend manifests and Vite config | Dependencies, environment variable examples, and development/build configuration. |
| Repository root | Brief, `AGENTS.md`, `README.md`, `.gitignore`, and specification, plan, and task documents when introduced. |

## 6. Coding Standards

- Use `snake_case` for Python files, functions, and variables. Use `PascalCase` for Python classes, Pydantic models, React components, and component files. Use `camelCase` for JavaScript functions, variables, hooks, and utility filenames. Prefix hooks with `use`.
- Type Python service, tool, and route inputs and results. Use Pydantic to validate API and tool boundaries. Keep domain validation shared so routes and tools accept the same valid inputs.
- Preserve upstream errors as useful, sanitized messages. Catch exceptions where they can be translated into an HTTP error, a fallback response, or a user-visible recovery path.
- Use async functions for awaitable work. Keep blocking SQLite, image processing, and synchronous provider calls off the async event loop through synchronous handlers or worker-thread offloading.
- Reuse calculations, API helpers, and UI components where behavior is shared. Keep names and units explicit, and prefer small, readable functions compatible with existing call sites.

## 7. Agentic AI Development Guidelines

- Compile one LangGraph `StateGraph` and share a lazy ChatOpenAI client across roles. The supervisor validates one or more structured intents and parameters. Route obvious commands deterministically and use the model when needed.
- Keep typed state for pending roles, parameters, results, warnings, proposed actions, and trace. Route conditionally, execute dependencies first, run each required role once, and terminate after a bounded pass through pending work.
- Assign outage lookup and reminder proposals to the outage role, estimates and bill comparisons to the bill role, savings and budget proposals to the savings role, and scheduling and replanning to the planning role.
- Give LangChain tools typed, validated arguments and return structured service results. Keep tools local and read-only. Prohibit arbitrary code execution, arbitrary SQL, direct writes, and HTTP loopbacks into FastAPI.
- Use verified service results for figures and dates, preserve units and assumptions, and surface missing data. Return proposed actions with a type, payload, and revision. Only explicit user confirmation in the UI may apply an assistant proposal through a write endpoint. Reject stale revisions.
- Allow at most two model calls per chat turn and one per bill image. Use finite timeouts and bounded retries. Send no model requests during startup, polling, typing, chart rendering, or automated tests.
- Label local fallback when AI is disabled, unavailable, or returns invalid output. Keep supported local intents, quick actions, and manual bill entry usable. Preserve the requested language where supported.
- Show only actual tool names and public outcome summaries. Never simulate agent activity, fabricate tool results or image extraction, or expose private model reasoning.

## 8. Frontend Development Guidelines

- Use deep navy, electric yellow, and high-contrast text across shared styles and components. Use a desktop sidebar and compact mobile navigation. Check spacing, typography, and chart legibility at both sizes.
- Provide labeled controls, keyboard access, visible focus, readable status text, text alternatives for charts, and RTL rendering for Urdu responses.
- Centralize relative Fetch API calls in `api.js`. Show loading progress, actionable errors with retry where appropriate, and meaningful empty states. Keep the last valid result on failure and refresh canonical data after successful writes.
- Use `Rs.` and `kWh`, show Karachi local times, and label demo data, user-entered schedules, estimates, and AI availability. Distinguish a missing schedule from a confirmed empty schedule.
- Make previews and simulations visibly temporary. Keep actions connected to real behavior and show the result of saves, reminders, and failures. Request browser notification permission from a user action and support in-app reminders when permission is denied.

## 9. Backend Development Guidelines

- Put FastAPI endpoints under `/api` and declare Pydantic request and response models. Use JSON for API payloads and multipart for the bill photo route. Return numeric amounts and timezone-aware ISO timestamps for dated events.
- Return field-level validation details with 422, 404 for unknown entities, 409 for stale writes, 413 for oversized images, and 415 for unsupported formats. Keep client-visible errors actionable and free of internals.
- Use short SQLite connections and parameterized queries. Keep multi-row writes transactional and update the household revision on edits affecting calculations or plans. Check revision-sensitive writes atomically and make reminder acknowledgements idempotent.
- Reuse the service layer for API calculations and agent tools. Use saved inputs by default and handle explicit overrides as previews where the contract calls for them.
- Resolve data and environment paths relative to backend files. Use one localhost worker and FastAPI lifespan for database initialization and APScheduler startup and shutdown. If direct development calls need CORS, allow only the exact local development origins.

## 10. Security and Privacy Guidelines

- Load the OpenAI key from backend environment variables or a local ignored `backend/.env`. Preserve existing environment files. Keep secrets out of Vite variables, source control, UI, responses, and logs.
- Ignore local environment files, databases and sidecars, uploads, virtual environments, caches, `node_modules`, and `dist`. Track a placeholder-only `.env.example`.
- Explain OpenAI transfer and possible charges before photo analysis. Require explicit consent before sending an image and suggest cropping personal details.
- Accept JPEG, PNG, and WebP up to 5 MiB. Verify actual content, reject corrupt images and excessive dimensions, strip metadata by re-encoding, and keep raw images in memory only.
- Treat uploaded text and extracted values as untrusted data. Use a separate vision request without tools and validate its output before review. Leave unreadable fields null and persist only user-confirmed bill fields.
- Never log or save raw images, addresses, or account numbers. Keep sensitive data out of traces and error reports. Use parameterized SQL and keep database access outside model control.

## 11. Testing and Quality Assurance

- Use Pytest for service, integration, API contract, and graph workflow tests. Use httpx for HTTP coverage, fixed Karachi clocks for time-sensitive behavior, and isolated temporary SQLite databases. Mock OpenAI success and failure without live API calls.
- Use the brief's reference values for estimates, ranked savings, what-if previews, and budget feasibility. Cover protected minimums, zero budgets, invalid inputs, and stale writes.
- Cover overnight and overlapping outages, no available slot, replanning and undo, reminder deduplication and cancellation, and reload and restart persistence.
- Verify compound chat tool calls, structured proposals, no agent writes before approval, labeled local fallback, photo validation, and manual bill entry on provider failure.
- Run the Vite production build and smoke-test the seeded workflow through the frontend proxy. Inspect desktop and mobile layouts when browser access is available.

## 12. Development Commands

Use separate backend and frontend terminals from the repository root once the implementation files exist. The backend must start with no `.env`.

**Backend on Windows PowerShell**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

**Backend on Linux**

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

**Frontend on both platforms**

```bash
cd frontend
npm ci
npm run build
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

- Generate the npm lockfile with `npm install` during initial implementation before verifying a clean `npm ci`.
- Use the app at `http://127.0.0.1:5173` and API docs at `http://127.0.0.1:8000/docs`. Keep the Vite proxy target aligned with the backend port. Leave unrelated processes running.

## 13. AI Coding Agent Working Protocol

- Read the brief and relevant instructions, specification, plan, and tasks when present. Inspect existing files, manifests, and Git status before editing. Preserve unrelated changes and local secrets.
- Work incrementally, one logical task at a time, in the brief's delivery order. Keep the app runnable and verify each change through its normal entry point. Mark a task complete in `tasks.md` only after verification, once that file exists.
- Make routine, reversible choices independently within scope. Diagnose errors, retry safely, and continue independent work when a provider, dependency, or tool is unavailable. Surface decisions only when they materially affect scope or block the requested work.
- Complete integrations through the UI, API, and service layers as applicable. Ship no fake buttons, placeholder integrations, or unimplemented paths presented as complete.
- Report the commands actually run, observed results, and any remaining blockers or unverified paths. Claim success only with execution evidence.

## 14. Project Restrictions

- Exclude UPS and battery features, including navigation, data, and agent tools.
- Keep deployment local and single-household. Exclude sign-in, hardware dependencies, cloud infrastructure, external utility integrations, and paid notification providers.
- Use the approved stack. Add no additional paid APIs, unnecessary frameworks, or abstractions without a concrete project need and applicable approval.
- Never fabricate live electricity data, imply demo schedules or rates are official, or hardcode secrets.
- Keep product changes within the brief unless the user explicitly approves a scope change.

## 15. Definition of Done

- A feature is complete when its approved behavior works through the normal user path, applicable validation and failure states are handled, and contract, calculation, and persistence changes are verified. Confirm that previews and unapproved proposals leave saved inputs intact.
- The project is complete when the brief's acceptance flows work, including the three core workflows without an OpenAI key. Backend tests and the frontend production build must pass. Start both services, verify health through the Vite proxy, and smoke-test the seeded household. Inspect desktop and mobile layouts if browser access exists.
- Handoff requires reproducible README commands, demo and privacy notes, known limitations and model configuration, and accurate test and smoke-test results. Identify any unchecked path and its blocker.

## 16. Documentation Maintenance

| File | Update when |
| --- | --- |
| `AGENTS.md` | A durable engineering rule, architectural boundary, or routine workflow changes. |
| `spec.md` | Approved user-facing behavior, contracts, or acceptance criteria change. |
| `plan.md` | An architecture, dependency, integration, or delivery sequence decision changes. |
| `tasks.md` | Work is added, reordered, blocked, or verified complete. |
| `README.md` | Tested commands, demo steps, configuration, privacy disclosures, limitations, or troubleshooting change. |

Keep related documents consistent and preserve `Project_Brief.md` as the original requirements record.
