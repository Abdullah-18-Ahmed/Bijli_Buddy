# Bijli Buddy AI | Codex CLI implementation brief

**Build the working app in this repository.** This file is the complete product specification for CodeStorm Hack Day Karachi, Task 5, Power at home. A family should be able to answer “When will power go out, what will our appliances cost, and what can we change to stay under budget?”

## 1. Instructions for the coding agent

Inspect the repository, existing instructions, package manifests and git status first. Preserve unrelated work and secrets. Adapt existing compatible code. In an empty folder create the structure below. Make routine choices independently using this brief. Implement, run, debug and verify each stage. Continue through all stages without waiting for approval between them. A plan or mockup alone is incomplete.

- Prioritize the three poster requirements first. Each must work without an OpenAI key. Then implement the enhancements and AI integration. Keep a runnable app after each stage.
- Use a local single-household app. No sign-in, hardware, cloud database, external utility integration, paid notification provider or deployment required. Exclude UPS and battery features entirely, including navigation and agent tools.
- OpenAI is the only AI provider requested. API usage may cost money. The poster specifically names Gemini for the photo bonus. Implement the equivalent with OpenAI and disclose the distinction in README. Do not claim Gemini bonus eligibility.
- If a dependency or API fails, diagnose it, keep independent features working, and continue. Do not invent live results. Report any unverified functionality precisely at handoff.

## 2. Build order and completion gates

| Stage | Deliverable | Check before moving on |
|---|---|---|
| 1 | FastAPI, SQLite, sample JSON, React shell, Vite proxy | Opening the dashboard shows backend status and seeded household |
| 2 | Appliance editor, monthly estimate, ranked savings, area schedules, reminders | All three challenge requirements work with AI disabled and persist after refresh |
| 3 | Reverse budget, what-if simulator, daily task planner, outage edits | A changed outage moves an affected task and displays the change |
| 4 | LangGraph workflow, LangChain tools, multilingual assistant, photo review and history | Mocked AI success and outage paths both pass |
| 5 | Responsive polish, tests, README, demo script | Clean install instructions, backend tests, frontend build and end-to-end smoke test verified |

## 3. Technology and files

- Frontend uses React, Vite, JavaScript JSX, Tailwind CSS with its matching Vite integration, Lucide React, Recharts and native fetch. Use React state and a shared data hook. Simple tab navigation is enough.
- Backend uses Python 3.11+, FastAPI, Uvicorn, sqlite3, Pydantic, python-dotenv, python-multipart, Pillow, tzdata, APScheduler 3.x, LangChain, langchain-openai and LangGraph. Test with pytest and httpx. Use compatible versions, verify imports, record tested dependencies and commit the npm lockfile. No global installs.
- Target localhost on Windows PowerShell and Linux. Resolve data and environment paths relative to the backend files. Use one backend worker and a FastAPI lifespan for initialization and scheduler shutdown. Keep SQLite connections short and use parameterized SQL.
- Route browser requests through Vite's /api proxy to http://127.0.0.1:8000. Use relative URLs throughout. If direct calls are needed, allow only the exact local development origins. Bind locally.

Suggested layout, adaptable to the existing repo

| Location | Contents |
|---|---|
| backend/main.py, schemas.py, db.py | FastAPI app, typed contracts, schema initialization and queries |
| backend/services/ | energy.py, budget.py, outages.py, planner.py, reminders.py, bills.py |
| backend/agents/ | state.py, graph.py, tools.py, provider.py |
| backend/data/ | appliances.json, schedules.json, tariffs.json, demo.json |
| backend/tests/ | service, route, graph and fallback tests with isolated temporary databases |
| frontend/src/ | App.jsx, api.js, components/, pages/, hooks/, styles.css |
| repository root | README.md, .gitignore, this brief |
| backend/ | requirements.txt, .env.example, local ignored .env |

Example backend/.env.example

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
OPENAI_VISION_MODEL=gpt-4o-mini
AI_ENABLED=true
DB_PATH=./data/bijli.sqlite3
```

Model names are configurable suggestions. Handle unavailable models gracefully. Never expose the key in Vite variables, logs, UI, responses or git. Ignore .env, databases and sidecars, uploads, virtual environments, caches, node_modules and dist. Never overwrite an existing .env.

## 4. Product experience

Use deep navy, electric yellow and high-contrast text, with readable labels for every status. Use a desktop sidebar and compact mobile navigation. Support keyboard input, visible focus, labeled fields, loading indicators, inline actionable errors, empty states and retry. Keep the previous valid result on failed requests. Format money as Rs. with separators and energy as kWh. Show Karachi local times. Avoid fake charts and decorative data.

1. **Overview** shows area, next outage and countdown, projected monthly energy cost, units, budget gap, top saving and a Recharts cost breakdown with a text alternative. Link directly to each relevant editor. Display “Demo schedule”, “User-entered schedule”, “Estimated energy cost” and AI availability where applicable.

2. **Outages** shows area picker, today's timeline, next day, current outage end, editable repeating windows, reminder lead time, enable/disable and test reminder. Distinguish “No schedule supplied” from confirmed empty windows. Never suggest that sample times are official.

3. **Appliances** supports add, edit, delete, presets and custom devices. Show quantity, average operating watts, equivalent daily running hours, protected minimum hours, per-device units and cost. Include editable rate, month length and budget. Explain that cycling devices need equivalent runtime. Recompute all dependent views on save.

4. **Savings & budget** shows ranked actions, a what-if slider for each appliance, before/after totals, a target budget field, proposed changes, a feasibility explanation and Apply/Cancel. Drafts do not mutate saved usage. Applying saves the revised hours and refreshes totals.

5. **Daily plan** accepts household tasks with duration, preferred start, earliest start, latest finish and priority. Show grid availability, proposed slots, moved tasks and unplaced reasons. Include a “Simulate outage” control with a reversible temporary window, separate from saved schedules.

6. **Bill review** supports a photo preview, manual entry, editable extraction, save after review, history, comparison and copyable discrepancy inquiry. Separate the actual bill total from modeled energy cost.

7. **Assistant** accepts English, Urdu script and Roman Urdu. Provide language selection, RTL for Urdu responses and sample prompts. Show a concise activity log of actual tool names and results. No hidden reasoning or simulated agent activity.

## 5. Data defaults and persistence

Seed once on first run. Reopening must preserve edits. Provide a separately confirmed “Restore demo household” action with an explicit summary of what is replaced. Keep saved bill history intact.

- SQLite tables can use validated JSON text for nested fields. Store household(id=1, area, rate, days, budget, language, revision), appliances(id, name, watts, quantity, hours, min_hours, protected), schedules(area, windows_json, source), tasks(id, name, duration_min, earliest, preferred, latest_finish, priority), reminder_settings(enabled, lead_min), reminders(id, area, start_at, due_at, status), bills(id, period, units, total, energy_charge, taxes, adjustments, notes). Use stable IDs. Unique reminder per area and dated outage start. Store only user-confirmed bill fields.
- Increment household revision on edits affecting calculations or plans. Use transactions for multi-row saves. Rebuild plans from saved tasks and windows on reload. Chat history can remain in browser memory.
- All following examples are fictional. Use Asia/Karachi, PKR, 30 days, Rs. 45/kWh and Rs. 9,000 budget. Never call this an official tariff. Exclude taxes, fixed fees, slabs and adjustments from the simulated flat-rate estimate. Show this assumption next to totals.
- Seed Gulshan-e-Iqbal 09:00–11:00 and 14:00–16:00, North Nazimabad 10:00–12:00 and 18:00–20:00, Saddar 13:00–14:00. Allow a custom area. Store repeating local 24-hour HH:mm pairs. Overnight windows end next day. Reject identical endpoints. Merge overlaps and touching windows before use.
- Seed preset wattages for AC 1500, fan 75, LED 12, refrigerator 150, washer 500, water motor 750, iron 1000, router 15, TV 100 and laptop 65. Presets are suggestions.
- Load exactly these three active appliance rows for the demo. Other presets stay inactive.

| id | name | watts | quantity | hours/day | min_hours | protected |
|---|---|---:|---:|---:|---:|---|
| ac | AC | 1500 | 1 | 5 | 2 | false |
| fan | Fan | 75 | 2 | 12 | 8 | false |
| fridge | Refrigerator | 150 | 1 | 8 | 8 | true |

Seed “Laundry” for 60 minutes, earliest 08:00, preferred 09:00, finish by 13:00, priority 1. Tasks are scheduling requests only. Do not add their consumption again to appliance totals.

## 6. Business logic shared by APIs and agent tools

### Energy and savings

Validate positive finite watts and rate, positive integer quantities, nonnegative budget, 1–31 integer days and 0 ≤ minimum ≤ hours ≤ 24. Use Decimal internally. Round display money to two decimals, never round intermediate units. Treat zero budget as a real target.

- Monthly kWh = watts × quantity × hours/day × days ÷ 1000. Cost = kWh × rate. Return per-row and aggregate values.
- For each adjustable row suggest reducing by up to one hour/day, capped at hours minus minimum. Exclude protected rows and zero savings. Rank descending by monthly PKR saved, tie by id. Show hours, kWh and money saved. Avoid double-counting alternative changes.
- What-if replaces selected hours in a copy, then reruns the same calculator. Show signed cost change and reset. Moving the same load to a different time saves zero under a flat rate.

### Reverse budget planner

Start at current usage. Freeze protected rows. For other rows compute cost per daily hour and sort highest first, tie by id. Reduce in 0.25-hour steps, allowing a shorter final step only to reach the minimum. Stop at or below target or when all flexibility is exhausted. Compute the minimum possible cost separately. Return original and proposed totals, per-item changes, feasible flag, minimum cost and remaining shortfall. Explain this as a heuristic. Never promise exact savings. If already under budget, change nothing. If infeasible, show the best achievable plan and gap. Require explicit approval to apply any plan. Reject stale revisions and regenerate.

### Scheduling and reminders

- Work on a chosen Karachi calendar date with half-open intervals [start,end). Include previous-day overnight spillover. Validate tasks fit within one day, use 15-minute increments and permit 24:00 only as a day-end boundary. Lower priority number goes first, then earlier deadline, then id.
- For each task enumerate contiguous available slots on a 15-minute grid within constraints. Skip outages and previously allocated tasks. Prefer the closest start to the preferred time, earlier on ties. Use one task at a time for this prototype. For today avoid past slots. Do not silently shorten a task. Show “No available slot” when necessary.
- On outage change preserve completed tasks and valid future placements where possible. Replan affected future tasks and show old → new times. Flag interrupted tasks for review. Simulations never change real reminders. Use a future day in the demo for repeatability.
- Default reminders off, lead options 5/15/30 minutes. On enable, request browser permission from a user click. Generate dated events for the next 48 hours. APScheduler periodically replenishes and marks due events. React polls every 15 seconds while open, displays a toast and optionally a browser notification, then acknowledges the event. Deduplicate by event ID across refresh. Expire events once the outage starts. Cancel obsolete alerts on area, lead time, schedule or enablement changes. Recheck on startup and tab focus. Show in-app reminders when permission is denied. Explain that the app and backend must be running. Test reminder fires immediately without changing the schedule.

## 7. FastAPI contract

Prefix every path below with /api. Define Pydantic request and response models. Keep all frontend calls in api.js. Use JSON except for image upload. GET /household returns the canonical saved inputs. Computation routes use those inputs unless the request explicitly supplies overrides. Return JSON numbers for amounts. Return validation details with field names, 404 for unknown entities, 409 for stale writes, 413 for oversized images and 415 for unsupported formats. Handle non-2xx responses visibly in React.

| Method and path | Request | Successful result |
|---|---|---|
| GET /health | none | status, db_ready, ai_configured, vision_configured, server_time |
| GET /household | none | revision, area, rate, days, budget, language, appliances, tasks, reminder_settings, presets, areas |
| PUT /household | revision and changed fields only, arrays replace entire lists | updated household |
| POST /demo/reset | confirm=true | restored household |
| GET /outages/{area} | URL-encoded area, optional date YYYY-MM-DD | source, windows, current, next, date |
| PUT /outages/{area} | revision, windows array of start/end objects | normalized schedule and revision |
| POST /reminders | enabled, lead_min | saved settings, next_due_at |
| GET /reminders/due | none | events with id, start_at, area, message |
| POST /reminders/{id}/ack | empty object | idempotent acknowledged status |
| POST /calculate-bill | optional appliances, days, rate | monthly_units, estimated_cost, items, assumptions |
| POST /savings | empty object | ranked actions with id, hours_cut, units_saved, money_saved |
| POST /simulate | hours_by_id map | before, after, delta_cost |
| POST /budget-plan | budget | revision, feasible, original_cost, proposed_cost, minimum_cost, shortfall, changes |
| POST /smart-schedule | date, optional extra_windows and previous_slots | slots, moved, unplaced, warnings |
| POST /analyze-bill | multipart field file and explicit consent=true | editable fields, missing_fields, explanation, mode |
| POST /bills | confirmed bill fields and period YYYY-MM | saved record and comparison with prior period |
| GET /bills | none | confirmed records newest first |
| POST /chat | message, language, optional recent messages | answer, mode, actions, trace, warnings |

Apply a budget proposal through PUT /household with the reviewed complete appliances array, budget and matching revision. Re-fetch state after writes. Reject protected row changes from budget actions. Manual household edits remain possible. Use ISO timestamps with timezone offsets for dated events.

Example request for POST /calculate-bill

```json
{
  "days": 30,
  "rate": 45,
  "appliances": [
    {
      "id": "ac",
      "name": "AC",
      "watts": 1500,
      "quantity": 1,
      "hours": 5,
      "min_hours": 2,
      "protected": false
    }
  ]
}
```

Expected response

```json
{
  "monthly_units": 225,
  "estimated_cost": 10125,
  "items": [
    {
      "id": "ac",
      "units": 225,
      "cost": 10125
    }
  ],
  "assumptions": {
    "days": 30,
    "rate": 45,
    "pricing": "flat_energy_only"
  }
}
```

Example request for POST /chat

```json
{
  "message": "Mera budget 9000 hai. Kal laundry kab karun?",
  "language": "roman_ur"
}
```

Expected behavior with the seeded profile is a budget proposal and tomorrow's laundry plan. Show both cards and offer Apply for the budget. Do not save changes just because the assistant suggested them.

## 8. LangChain, LangGraph and OpenAI

Compile one LangGraph StateGraph. Share a lazy ChatOpenAI client across roles. Use LangChain tools with typed arguments that call the same Python services as HTTP routes. Do not send HTTP requests back to the same server from tools. Keep arithmetic and slot selection in Python.

1. Supervisor takes message, language (en, ur, roman_ur), current Karachi time, minimal household snapshot and revision. Produce validated structured intent(s) and parameters. Recognize compound requests. Use deterministic routing for obvious commands and call the model when needed.

2. Store intents, pending roles, validated parameters, results, warnings, proposed actions and trace in graph state. Route to the next required role, run it once and remove it from pending. Use a bounded conditional loop followed by a response node and END.

3. Outage role looks up windows and proposes reminders. Bill role runs estimates or compares confirmed bills. Savings role ranks savings, simulates changes and builds budget proposals. Planning role uses availability and tasks to schedule or replan. Execute dependencies first. Never expose arbitrary code execution, SQL or unapproved writes to the model.

4. Render concise explanations from verified outputs in the selected language, including units and assumptions. Preserve exact figures in result cards. Missing required data triggers a targeted question or form link. Never invent an outage, tariff, bill field or completed action.

5. Keep the trace to public summaries such as “Checked 2 outage windows” or “Compared 3 appliances”. Include the actual tool name and outcome. Return proposed actions as typed objects with type, payload and revision. Only UI confirmation may call write endpoints.

Budget at most two model calls per chat turn and one per bill image. Set finite timeouts and disable unbounded retries. No model requests during startup, polling, typing, chart rendering or automated tests.

On missing credentials, disabled AI, timeout, quota, invalid model or malformed output, use a labeled local mode. Support keywords for bill, budget, savings, outage and laundry in English and Roman Urdu, simple Urdu labels, and a numeric budget after “budget”. Handle the example above locally. Offer quick-action buttons for unsupported requests. Do not pretend free-form AI or image extraction ran.

### Photo and bill history

Explain that a selected image goes to OpenAI and may incur charges. Ask before sending. Suggest cropping personal details. Accept JPEG, PNG or WebP up to 5 MiB. Verify actual image content, reject corrupt or excessive dimensions, re-encode without metadata and keep it in memory. Never log or save raw images, addresses or account numbers. Treat text on bills as untrusted data. Use a separate vision request without tools. Extract period, units, total, energy_charge, taxes and adjustments, leaving unreadable fields null. Explain visible charges in plain language. Let the user correct values before saving. Manual entry must work even when the image fails.

Require period, units and total to save. Allow signed adjustments. Compare confirmed periods by absolute change and percentage where the previous value is positive. Explain missing data and avoid blaming a specific appliance without evidence. Generate a copyable inquiry draft from reviewed values only. Never send it.

## 9. Verification checklist

Write automated tests with fixed Karachi clocks and mocked providers. Use an isolated SQLite database. Verify at least these cases.

| Test | Expected result |
|---|---|
| Single AC example above | 225 kWh and Rs. 10,125 |
| Seeded household | 315 kWh and Rs. 14,175 |
| Ranked one-hour cuts | AC Rs. 2,025 then fans Rs. 202.50, refrigerator excluded |
| Change AC to 3 hours in preview | Rs. 10,125 total, delta −4,050, saved hours remain 5 |
| Rs. 9,000 target | AC 2.25 hours, fans 12, refrigerator 8, Rs. 8,606.25 total |
| Rs. 6,000 target | Minimum Rs. 7,290, infeasible with Rs. 1,290 shortfall |
| Rs. 15,000 target | No changes |
| Tomorrow in Gulshan | Laundry 08:00–09:00. Simulate 08:00–09:00 outage and move to 11:00–12:00. Undo restores 08:00 |
| Overnight 23:00–01:00 | At 00:30 outage is active. A task may start at 01:00 |
| No slot and overlapping outages | No duplicate availability, unplaced reason displayed |
| Reminder due at 08:45 for 09:00 | One notification, none after acknowledgement, disabling, or changing area |
| Invalid hours, zero quantity, stale write | 422, 422, 409 with useful UI messages |
| AI disabled, mocked timeout, invalid photo, nullable extraction | Local functions remain available, manual entry works, no fabricated data |
| Compound chat prompt | Calls relevant tools once, produces both cards, no DB edits before approval |
| Reload and restart | Saved edits survive. Seeds do not duplicate |

## 10. Run and handoff

Create a README with exact commands tested in this repo. Provide the equivalent of these two terminal sessions from the project root. Use PowerShell syntax below and include the POSIX virtual environment path in README. A missing .env must be supported.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Frontend

```powershell
cd frontend
npm ci
npm run build
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Generate the lockfile with npm install during implementation before testing npm ci. For POSIX use .venv/bin/python. Document http://127.0.0.1:5173 and http://127.0.0.1:8000/docs. If a port conflicts, keep frontend proxy and backend ports consistent. Do not terminate unrelated processes.

### 90-second judge demo

Start with the demo household. Show the Rs. 14,175 estimate, compare savings and preview the Rs. 9,000 target. Show the protected refrigerator and the lower estimate. Select tomorrow, simulate the extra outage and watch laundry move. Trigger a test reminder. Ask the Roman Urdu example. Finish with manual bill review or a consented sample photo if vision is available.

### Definition of done

Run backend tests and frontend production build. Start both services, check health through the proxy, exercise the seeded workflow and inspect mobile and desktop layouts if browser access exists. Fix failures and rerun.

Include README sections for setup, demo data, privacy, limitations, model configuration and troubleshooting.

Finish with a short report of implemented features, commands run, results, start instructions and any remaining blockers. Never claim tests or live integrations passed without evidence.