# Bijli Buddy AI

Bijli Buddy is a localhost electricity dashboard for one Karachi household, built for CodeStorm Hack Day Karachi. It combines appliance estimates, ranked savings, recurring outage windows, reminders, budget and task planning, bill review, and a multilingual assistant.

## Start the app

Use separate terminals at the repository root. Python 3.12 and Node.js 22.12+ are recommended; the Windows verification uses Python 3.12.16 and Node.js 26.5.1. Python dependencies are pinned in [backend/requirements.txt](backend/requirements.txt); the frontend uses [frontend/package-lock.json](frontend/package-lock.json).

**Backend on Windows PowerShell**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

**Backend on Linux**

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

If a project virtual environment already exists, start with the Uvicorn command. In another terminal, run:

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open [the dashboard](http://127.0.0.1:5173/) or [the API reference](http://127.0.0.1:8000/docs). [Health through the frontend proxy](http://127.0.0.1:5173/api/health) should show `db_ready: true`. The backend seeds SQLite on first start.

## Verify the demo

1. Open **Overview** and check **315 kWh** and **Rs. 14,175.00**. If the household was edited, use **Restore demo** after reviewing what it replaces. Confirmed bills stay in history.
2. Open **Savings & budget**. Check AC savings of **Rs. 2,025.00**, followed by fans at **Rs. 202.50**. Preview a **Rs. 9,000** target and check **Rs. 8,606.25**, with the refrigerator protected. Cancel the proposal.
3. Set the AC what-if slider to **3 h/day** and check **Rs. 10,125.00** and a **−Rs. 4,050.00** change. Reset the preview. In **Daily plan**, select **Tomorrow**, simulate **08:00–09:00**, and check Laundry moves from **08:00–09:00** to **11:00–12:00**. Undo to restore the first slot.
4. In **Outages**, select **Test reminder**. An in-app toast should appear immediately. Scheduled reminders need the browser tab and backend running.
5. In **Assistant**, select **Roman Urdu** and send “Mera budget 9000 hai. Kal laundry kab karun?” Look for both the budget and scheduling results and the matching tool activity. Usage changes only after you review and confirm Apply.
6. In **Bill review**, enter a period, units and actual total manually and save the reviewed bill. Save a second period to verify comparison. Draft an inquiry and confirm it is copyable. The app does not send it.

### Automated checks

From `backend` on PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

From `backend` on Linux, run `.venv/bin/python -m pytest -q`. From `frontend`, run `npm run build`. If your terminal cannot write to the system temporary folder, append `--basetemp=../.cache/pytest-bijli` to the pytest command. Use that path only for test output, since pytest replaces the contents of its base temporary directory.

### Recorded verification

- **Backend:** 34 tests passed through the in-process FastAPI test client. The API schema contains all 18 planned operations. The tests covered the exact demo calculations, restart/restore, reminder acknowledgement, local assistant, and mocked bill extraction.
- **Frontend:** A clean npm install, production build, and in-process rendering of all seven views passed on Windows.
- **Live run:** This session's Windows runtime stalled on asyncio's loopback initialization and could not reach the Vite listener from the terminal. The in-process backend run used a socket-free test event loop. Use the commands above in regular terminals to verify the live proxy and browser walkthrough. Desktop/mobile interaction and live OpenAI were not verified in this session.

## Configuration and privacy

No `backend/.env` is needed for estimates, schedules, reminders, budget and task planning, manual bills, or the local assistant. For optional OpenAI use, copy [backend/.env.example](backend/.env.example) to `backend/.env` only if one does not exist, and configure `OPENAI_API_KEY`, `OPENAI_MODEL` and `OPENAI_VISION_MODEL`. Restart the backend after changes. Set `AI_ENABLED=false` for local mode. No automated tests make live OpenAI calls.

Bill photos are transferred to OpenAI only after affirmative consent, may incur provider charges, and are processed in memory. Crop private details before selecting a photo. Manual entry is available if vision is unavailable. The implementation uses OpenAI vision for the photo workflow. The event's Gemini-specific bonus may have different eligibility.

The demo schedules and **Rs. 45/kWh** rate are fictional. Estimates model flat-rate energy only and exclude taxes, slabs, fixed fees and adjustments. Browser notifications depend on browser support and system settings. In-app alerts remain available when browser permission is denied.

## Deploy the fictional demo on Vercel with Supabase

1. Keep the Supabase **Transaction pooler** connection string in `backend/.env` as `DATABASE_URL`. From `backend`, install the pinned requirements and run `python -m migrate --check` with the project virtual environment's Python. The backend requires SSL and disables prepared statements for this pooler.
2. Run `python -m migrate` with the same interpreter. This creates the versioned `bijli_buddy` Postgres schema and seeds fictional demo data once. Rerunning it leaves saved edits in place. To use local SQLite, run without a configured `DATABASE_URL`. The migration leaves the SQLite file untouched.
3. In Vercel, create one project from the **repository root**, using [vercel.json](vercel.json). The configuration builds `frontend/` as Vite and runs `backend/main.py` as FastAPI. The shared deployment routes `/api/*` to FastAPI. Keep the Vercel system environment variables enabled so the backend can recognize the project’s deployment URLs. If you add a custom domain, set `FRONTEND_ORIGIN` to its exact origin, such as `https://demo.example.com`.
4. In the Vercel project settings, save `DATABASE_URL` as a sensitive server-side environment variable in the environment you are deploying. Set `AI_ENABLED=false` for a public demo. Keep the URL out of Git and frontend environment variables. Use a separate database if preview and production should have separate data.
5. Deploy, then open `/api/health` on the Vercel URL and confirm `db_ready: true`. Check the seeded **315 kWh / Rs. 14,175** estimate. Save a small demo edit, reload, and verify it persists across deployment instances. Keep the page open to verify reminder polling and test manual bill entry.

The hosted app reconciles reminders on browser polls and skips the local background scheduler. The public demo shares one household, so use fictional data. If you enable bill photo analysis later, choose images under 4 MB for Vercel's default Function request limit. Manual bill entry stays available. [Vercel Services](https://vercel.com/docs/services) · [Request limits](https://vercel.com/docs/functions/limitations)

## Troubleshooting

- If Overview waits for the backend, check [proxy health](http://127.0.0.1:5173/api/health) and confirm both servers use the same ports as the Vite proxy configuration.
- If a port is occupied, inspect the running process and align the chosen backend port with [frontend/vite.config.js](frontend/vite.config.js). Leave unrelated processes running.
- If saving reports a stale revision, review the refreshed settings, then regenerate the proposal or discard and reopen the affected editor before saving again.
- If the assistant shows **Local mode** or the bill form offers manual entry, the main workflows are available. Review optional model settings only if you want provider-backed assistance.

## Architecture

React calls FastAPI through the relative `/api` proxy. SQLite owns household state. Deterministic Python services calculate estimates, budgets, outages and schedules. The bounded LangGraph workflow uses typed read-only LangChain tools over those same services. APScheduler reconciles persisted reminders and the browser polls for due alerts. See [plan.md](plan.md) and [tasks.md](tasks.md) for the contracts and verification checklist.
