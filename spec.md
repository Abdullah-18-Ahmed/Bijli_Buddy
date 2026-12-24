# Bijli Buddy AI — Software Requirements Specification

## 1. Specification Metadata

| Field | Value |
| --- | --- |
| Project | Bijli Buddy AI |
| Title | Household Electricity Budgeting and Outage Planning |
| Created | 2026-12-25 |
| Version | 1.0 |
| Status | Draft for review |
| Sources | [Project_Brief.md](Project_Brief.md) for product requirements and verification examples. [AGENTS.md](AGENTS.md) for applicable engineering constraints. |

This specification defines observable behavior and acceptance evidence. P1 identifies the mandatory challenge workflows and shared foundations, P2 the planning and manual-review enhancements, and P3 the assistant and optional-provider experience. All specified priorities remain in scope for the complete hackathon prototype. Example values use an unmodified demo household unless a scenario says otherwise.

## 2. Executive Summary

Bijli Buddy AI helps Karachi households decide when to run electricity-dependent tasks, understand the estimated monthly cost of their appliances, and decide which usage changes fit a budget. Outages can disrupt chores, and a single bill total gives families little insight into the effect of changing appliance runtime.

For CodeStorm Hack Day Karachi, Task 5, **Power at home**, the app combines area-based outage schedules and reminders, an appliance-level energy calculator, and ranked savings recommendations. Its distinguishing features are a budget proposal that respects protected usage, an outage simulation that shows where a task moves, a reviewable bill workflow, and an assistant in English, Urdu script, and Roman Urdu. Local workflows remain available when external AI is unavailable.

## 3. Goals and Objectives

| Objective | Expected user benefit | Observable outcome |
| --- | --- | --- |
| Primary — understand scheduled outages | Plan around known windows and receive a warning before a selected outage. | The user can find the next outage, update a schedule, and receive one reminder for a due event (SC-001, SC-007). |
| Primary — understand appliance cost | See how runtime, quantity, and wattage contribute to monthly units and cost. | Reference inputs reproduce 315 kWh and Rs. 14,175, with a per-appliance breakdown (SC-002). |
| Primary — identify savings | See the highest-impact changes while preserving protected usage. | Reference savings are ranked AC first, fans second, with the protected refrigerator excluded (SC-003). |
| Secondary — explore and plan safely | Preview usage and outage changes before committing them. | Budget and daily plan scenarios show feasible changes or explain the shortfall or scheduling conflict (SC-004–SC-006). |
| Secondary — review bills and ask questions | Correct extracted data, compare confirmed periods, and get explanations in a preferred language. | Reviewed bills can be saved and compared, and a compound assistant request produces two actionable results in AI and supported local modes (SC-008–SC-010). |

## 4. Scope

### In Scope

- One local household with a seeded example, durable edits, and a separately confirmed restore action that retains bill history.
- Overview with backend and AI status, selected area, outage countdown, energy and budget summaries, chart and text breakdown, and shortcuts to relevant screens.
- Demo and custom areas, today's and the next day's outage windows, editable repeating schedules, active outage end, and in-app and optional browser reminders with a test control.
- Appliance presets and custom appliances, editable cost assumptions, monthly energy and cost estimates, ranked savings, what-if previews, and reviewable reverse budget planning.
- Daily household task planning, availability, replanning after outage changes, reversible outage simulation, and explanations for interrupted or unplaced tasks.
- Bill photo consent, preview and review, fallbacks, manual entry, confirmed bill history and comparison, and a copyable discrepancy inquiry.
- Multilingual assistant with sample prompts, compound requests, result cards, actual activity summaries, approval of proposed changes, and labeled local fallback.
- Responsive navigation, keyboard access, readable status and source labels, recovery from failed requests, and a reproducible judge demonstration.

### Out of Scope

- UPS and battery management, including controls, navigation, and assistant capabilities.
- Hardware integrations, utility account access, external utility feeds, official or fabricated live schedules and tariffs, and automatic meter readings.
- Sign-in, multiple households, cloud persistence, hosted deployment, and paid notification services.
- AI providers other than OpenAI, qualification claims for the Gemini-specific bonus, and automatic submission of bill inquiries.
- Modeling a utility's full billing tariff or attributing a discrepancy to a specific appliance without evidence.

## 5. Target Users and Personas

| Persona | Characteristics, goals, and pain points | Expected interactions and access needs |
| --- | --- | --- |
| Household budget keeper | Karachi resident tracking a shared monthly electricity budget. Knows the bill total and appliance routines, with limited visibility into per-device costs. | Enters equivalent runtime on a phone, reviews Rs. and kWh totals, protects essential usage, and previews a budget proposal. Needs plain labels, legible totals, and clear explanations of estimates. |
| Household task coordinator | Plans laundry or water pumping around repeating outages. May share a device or use the app while moving between chores. | Checks the next outage, turns on a reminder, and reviews changed or unavailable slots. Needs compact navigation, visible status text, and in-app reminders when browser permission is denied. |
| Roman Urdu or Urdu bill reviewer | Reviews a printed bill or asks short questions in a preferred script. A photo may have unreadable fields or contain private details. | Chooses a language, reviews a photo or enters fields manually, and copies an inquiry. Needs RTL Urdu answers, keyboard access, labeled fields, and clear consent and recovery messages. |

## 6. User Scenarios and User Stories

### US-001 — Orient from the overview (P1)

> As a household member, I want an overview of our schedule and energy budget, so that I can decide what needs attention.

- **Business value** — One view answers the three core challenge questions.
- **Preconditions** — A local household is available and an area is selected.
- **Main success scenario** — Open Overview, read the outage, estimate, budget gap, top saving, and cost breakdown, then open the relevant editor.
- **Alternatives** — Read the breakdown as text. See a missing or confirmed-empty schedule message when applicable.
- **Failures** — A failed refresh shows retry and retains the previous valid view when available.
- **Independent test** — Open the seeded overview with AI disabled and a fixed Karachi clock before a known outage.
- **AC-001** — Given the seeded household in Gulshan-e-Iqbal before 09:00 local time, when Overview loads, then it shows the 09:00 outage and countdown, 315 kWh, Rs. 14,175 estimated cost, Rs. 5,175 over budget, AC as the top saving, the chart and its text equivalent, source and AI status, and working editor links.

### US-002 — Check area outage schedules (P1)

> As a Karachi resident, I want to see windows for my area, so that I can plan around scheduled load-shedding.

- **Business value** — Identifies relevant windows and clearly communicates their source.
- **Preconditions** — Demo areas are available or a custom area has been selected.
- **Main success scenario** — Pick an area and inspect today's timeline, tomorrow's windows, and the current or next outage.
- **Alternatives** — Switch areas or check a schedule with zero confirmed windows.
- **Failures** — An area without a supplied schedule gets an explicit unknown-schedule message. A retrieval failure has a separate retry state.
- **Independent test** — Switch between a seeded area, a custom area without a schedule, and one with a saved empty schedule.
- **AC-002** — Given those three area states, when each area is selected, then the app displays the matching windows and source or the distinct missing/empty message. An active outage displays its end.

### US-003 — Maintain custom outage windows (P2)

> As a household task coordinator, I want to save repeating windows for my area, so that planning reflects my household's schedule.

- **Business value** — Supports household-entered schedules and corrections to demo data.
- **Preconditions** — The schedule editor has the current household revision.
- **Main success scenario** — Choose or enter an area, edit windows, and save the normalized schedule.
- **Alternatives** — Save an empty list to confirm no windows, enter an overnight window, or edit a seeded area.
- **Failures** — Invalid or identical endpoints are rejected. A stale save requires refresh and review.
- **Independent test** — Save touching windows and an overnight window in a custom area, then reload.
- **AC-003** — Given 09:00–10:00, 10:00–11:00 and 23:00–01:00, when saved, then 09:00–11:00 is shown as one window, the overnight window continues into the next day, and the saved source is user-entered after reload.

### US-004 — Receive an outage reminder (P1)

> As a household member, I want a warning before an outage, so that I can finish or defer a task.

- **Business value** — Makes the schedule actionable during the day.
- **Preconditions** — A scheduled outage exists and the app and backend are running.
- **Main success scenario** — Enable reminders from a user action, choose a lead time, and see a due reminder in-app and optionally in the browser.
- **Alternatives** — Deny browser permission and receive an in-app toast. Trigger an immediate test reminder.
- **Failures** — Disablement, area or schedule changes, or expiry prevent obsolete alerts. A failed settings save shows retry.
- **Independent test** — Set a fixed clock around the event's due time, then refresh and acknowledge.
- **AC-004** — Given a 09:00 outage and 15-minute lead, when the event becomes due at 08:45 and the app checks, then exactly one in-app alert is shown and at most one browser notification is issued for the event. After acknowledgement, refresh produces no repeat. Disabling reminders or switching areas before delivery suppresses it.

### US-005 — Manage household appliances (P1)

> As a household budget keeper, I want to maintain our appliances and usage, so that the estimate reflects our routines.

- **Business value** — Turns generic examples into household-specific figures.
- **Preconditions** — The appliance editor has loaded the current saved household.
- **Main success scenario** — Add a preset or custom appliance, edit its quantities or runtime, save, and see updated totals.
- **Alternatives** — Delete an appliance, change a rate assumption, or maintain a protected minimum.
- **Failures** — Invalid watts, zero or fractional quantity, or invalid hours are identified by field without committing the edit.
- **Independent test** — Add, edit, and delete a row using AI-disabled operation, then reload.
- **AC-005** — Given a 75 W fan preset, when two fans are saved at 12 hours/day for 30 days and Rs. 45/kWh, then their contribution is 54 kWh and Rs. 2,430. Submitting quantity zero leaves the last saved quantity intact and shows the field error.

### US-006 — Estimate monthly energy and cost (P1)

> As a household budget keeper, I want an itemized monthly energy estimate, so that I can see what drives the total.

- **Business value** — Makes energy use and the modeled budget directly comparable.
- **Preconditions** — Appliance inputs, month length, and rate are valid.
- **Main success scenario** — View per-device and aggregate kWh and estimated cost with the pricing assumptions.
- **Alternatives** — Edit rate or days, or view zero totals for an intentionally empty appliance list.
- **Failures** — Invalid inputs prevent a new estimate. A request failure retains the last valid estimate and offers retry.
- **Independent test** — Evaluate the single-AC reference fixture and separately the seeded household.
- **AC-006** — Given 1 × 1,500 W AC at 5 hours/day, 30 days, and Rs. 45/kWh, when estimated, then the result is 225 kWh and Rs. 10,125, with identical per-row and aggregate totals and a flat energy-only assumption.

### US-007 — Compare ranked savings (P1)

> As a household budget keeper, I want ranked usage reductions, so that I can consider the largest achievable savings first.

- **Business value** — Shows realistic options and their energy and money effects.
- **Preconditions** — A valid household estimate is available.
- **Main success scenario** — Open Savings & budget and compare proposed hours, units, and money saved.
- **Alternatives** — See a shorter cut when less than one hour is flexible, or an empty state when no reduction is available.
- **Failures** — A failed calculation request shows retry without substituting invented recommendations.
- **Independent test** — Request ranked savings for the seeded household, then use a fixture with equal savings.
- **AC-007** — Given the seeded rows, when savings are ranked, then the one-hour AC cut is first at Rs. 2,025 and 45 kWh, fans are second at Rs. 202.50 and 4.5 kWh, and the protected refrigerator is absent. Equal savings sort by appliance ID.

### US-008 — Plan to a monthly budget (P2)

> As a household budget keeper, I want a proposal for a target budget, so that I can decide which routines to change.

- **Business value** — Explains whether the household can meet its target under its own usage limits.
- **Preconditions** — Saved appliance usage and the current revision are available.
- **Main success scenario** — Enter a target, review proposed hours, totals, minimum possible cost and feasibility, then explicitly Apply or Cancel.
- **Alternatives** — Show no cuts when already within budget. For an infeasible or zero target, show the best possible proposal and shortfall.
- **Failures** — Refuse invalid budgets, stale revisions, and protected-row changes submitted as a budget action.
- **Independent test** — Request Rs. 9,000, Rs. 6,000 and Rs. 15,000 proposals against the same fresh fixture, then verify Cancel and approved Apply separately.
- **AC-008** — Given the seeded household, when planning for Rs. 9,000, then the proposal is AC 2.25, fans 12 and refrigerator 8 hours/day at Rs. 8,606.25. For Rs. 6,000 it is infeasible at a minimum of Rs. 7,290 with Rs. 1,290 shortfall. For Rs. 15,000 it proposes no cuts. Only confirmed Apply changes saved usage or budget.

### US-009 — Preview what-if usage (P2)

> As a household member, I want to preview different appliance hours, so that I can see the cost effect before changing saved usage.

- **Business value** — Enables safe experimentation across appliances.
- **Preconditions** — The saved baseline and applicable appliance limits are known.
- **Main success scenario** — Adjust one or more sliders, compare before and after totals and signed change, then reset the preview.
- **Alternatives** — Lower or raise valid hours. Shifting a load to another time without changing its usage creates no flat-rate saving.
- **Failures** — Invalid hours or unknown appliance IDs do not replace valid results.
- **Independent test** — Set the demo AC preview to 3 hours/day, reload saved household data, then reset the preview.
- **AC-009** — Given the seeded household, when AC preview hours become 3, then the total is Rs. 10,125, the change is −Rs. 4,050.00 and saved AC runtime is still 5 hours/day. Reset restores the preview baseline.

### US-010 — Schedule household tasks (P2)

> As a household task coordinator, I want tasks placed in available power windows, so that I can complete chores within my day.

- **Business value** — Turns outage information into a usable plan.
- **Preconditions** — A Karachi date and validated task constraints are available.
- **Main success scenario** — Enter a task and plan the day, then review availability and proposed slots.
- **Alternatives** — See per-task reasons when placement is impossible, or add another task with a different priority.
- **Failures** — Reject invalid duration or time bounds, and distinguish missing schedule information from confirmed empty windows.
- **Independent test** — Use the demo Laundry task and a future date in Gulshan-e-Iqbal, then repeat with all feasible slots blocked.
- **AC-010** — Given tomorrow's demo windows, when the Laundry task is planned, then it is placed at 08:00–09:00. When all legal slots are blocked, it is unplaced with “No available slot,” and its duration remains 60 minutes.

### US-011 — Replan after a changed or simulated outage (P2)

> As a household task coordinator, I want to see what moves when outages change, so that I can adjust the rest of my day.

- **Business value** — Shows the consequence of an outage without disturbing viable plans.
- **Preconditions** — An existing daily plan is available.
- **Main success scenario** — Save an outage edit or add a simulated window and review old and new task times.
- **Alternatives** — Undo the simulation, retain still-valid placements where possible, or review an interrupted task.
- **Failures** — An invalid window leaves the saved schedule unchanged. A failed replan shows retry and does not present old slots as newly confirmed.
- **Independent test** — Add and undo the demo simulation on tomorrow's date, and verify that real reminder settings and events do not change.
- **AC-011** — Given Laundry at 08:00–09:00, when tomorrow's 08:00–09:00 outage is simulated, then Laundry moves to 11:00–12:00 and both times are displayed. Undo returns it to 08:00–09:00 without changing the real outage schedule or reminders.

### US-012 — Review a bill photo (P3)

> As a bill reviewer, I want to review suggested fields from a photo, so that I can enter a bill faster and correct any errors.

- **Business value** — Reduces transcription work while keeping the user in control of personal data.
- **Preconditions** — A file is selected. OpenAI vision and explicit consent are required for extraction.
- **Main success scenario** — Preview the image, read the transfer and cost disclosure, consent, and review editable extracted fields and visible-charge explanations.
- **Alternatives** — Decline consent or replace the image and enter fields manually. Fill in fields reported as unreadable.
- **Failures** — Invalid images, an unavailable provider, or malformed results show a recoverable message and keep manual entry available.
- **Independent test** — Use a permitted sample image and a controlled successful response with one unreadable field, then repeat with consent off.
- **AC-012** — Given a valid photo, when consent is absent, then no image is sent. When consent is given and one field is unreadable, then the field is blank and identified as missing. Extraction alone creates no bill record.

### US-013 — Enter and confirm a bill manually (P2)

> As a bill reviewer, I want to enter a bill manually, so that I can save reviewed figures even without vision.

- **Business value** — Keeps bill review useful without photos or an AI key.
- **Preconditions** — The reviewer has the bill period, units, and actual total.
- **Main success scenario** — Enter required and available optional fields, review, and save the bill.
- **Alternatives** — Correct extracted fields before saving or enter a signed adjustment.
- **Failures** — Missing required fields or an invalid period prevent saving. A failed write preserves the draft and reports the failure.
- **Independent test** — Disable AI and save a manual bill with a negative adjustment.
- **AC-013** — Given a valid YYYY-MM period, 300 kWh, actual total Rs. 15,000, and a negative adjustment, when confirmed, then history shows the reviewed values and keeps the actual total separate from modeled energy cost.

### US-014 — Compare confirmed bill periods (P2)

> As a household budget keeper, I want to compare reviewed bills, so that I can explain how charges and units changed.

- **Business value** — Helps identify a change worth investigating.
- **Preconditions** — At least one confirmed bill exists.
- **Main success scenario** — Review newest-first history and compare the current bill to a confirmed prior period.
- **Alternatives** — Explain a missing comparison field or omit a percentage when the prior value is zero or negative.
- **Failures** — A history request error retains available results and provides retry.
- **Independent test** — Save two periods with known totals and repeat with a zero or absent prior value.
- **AC-014** — Given prior and current totals of Rs. 10,000 and Rs. 12,000, when compared, then the increase is Rs. 2,000 and 20%. A zero prior value yields no percentage.

### US-015 — Draft a discrepancy inquiry (P2)

> As a bill reviewer, I want a copyable inquiry based on confirmed values, so that I can follow up with the utility myself.

- **Business value** — Makes follow-up easier without disclosure to a third party by the app.
- **Preconditions** — Reviewed bill values are available.
- **Main success scenario** — Generate and copy a plain-language inquiry with the reviewed period and relevant figures.
- **Alternatives** — Draft an inquiry from one reviewed bill when comparison data is missing.
- **Failures** — Do not invent a figure, causal explanation, account detail, or claim of delivery.
- **Independent test** — Generate and copy a draft with two confirmed totals and an absent optional charge.
- **AC-015** — Given only reviewed totals and units, when an inquiry is generated, then the text cites available reviewed facts and leaves unknown charges and unsupported appliance claims out. It can be copied without sending it.

### US-016 — Ask a compound assistant question (P3)

> As a household member, I want to ask about budget and outage-aware planning in one message, so that I receive coordinated guidance.

- **Business value** — Surfaces multiple relevant results without requiring separate navigation.
- **Preconditions** — The assistant has the saved demo profile, current revision, language selection and Karachi time.
- **Main success scenario** — Submit the Roman Urdu reference prompt and receive a budget card plus tomorrow's Laundry card.
- **Alternatives** — Ask about one capability, or go to the suggested form when information is missing.
- **Failures** — Provider failures trigger a labeled local result or supported quick actions. Invalid proposals are withheld.
- **Independent test** — Submit the reference prompt using controlled provider output and inspect persisted data before any approval.
- **AC-016** — Given the demo household, when “Mera budget 9000 hai. Kal laundry kab karun?” is submitted, then the response shows Rs. 8,606.25 and tomorrow's 08:00–09:00 Laundry slot, offers Apply for the budget, and changes no saved data before approval.

### US-017 — Use English, Urdu, or Roman Urdu (P3)

> As a multilingual household member, I want to ask and receive answers in my preferred language, so that I can understand the result.

- **Business value** — Improves access for users with different language and script preferences.
- **Preconditions** — The Assistant is available and a supported language is selected.
- **Main success scenario** — Select English, Urdu, or Roman Urdu, use a sample prompt or type a question, and read the response.
- **Alternatives** — Use supported local phrases when the provider is offline. Local Urdu may be limited to simple labels.
- **Failures** — Unsupported or incomplete local input offers quick actions or a targeted question.
- **Independent test** — Submit equivalent outage questions in all three selected languages.
- **AC-017** — Given English, Urdu script, and Roman Urdu selections, when supported outage requests are answered, then each answer respects its selected language or supported local labels, preserves verified times, and displays Urdu responses right-to-left.

### US-018 — See what the assistant actually did (P3)

> As a household member, I want a concise activity log, so that I can verify which checks were performed.

- **Business value** — Establishes trust in the result and its source.
- **Preconditions** — A request invokes at least one relevant tool.
- **Main success scenario** — Open the activity log to read actual tool names and outcomes.
- **Alternatives** — A clarification or unsupported request can have no tool activity.
- **Failures** — A failed tool may show a sanitized outcome. The log never exposes private model reasoning or fabricated steps.
- **Independent test** — Run a compound request with recorded tool invocations and compare them with the visible log.
- **AC-018** — Given one relevant budget invocation and one relevant planning invocation, when the response is displayed, then the log shows each actual tool and outcome once and no unexecuted activity.

### US-019 — Keep working in local assistant mode (P3)

> As a household member without a working AI connection, I want useful local assistance, so that I can still find supported answers.

- **Business value** — Keeps core functionality and supported guidance available through external failures.
- **Preconditions** — Local household data is available and AI is unavailable or disabled.
- **Main success scenario** — Submit a supported bill, budget, savings, outage, or laundry request and receive a labeled local result.
- **Alternatives** — Use quick actions for unsupported requests and manual entry for bills.
- **Failures** — Missing credentials, timeouts, quota exhaustion, invalid models, and malformed output transition to the local path without fictional answers.
- **Independent test** — Repeat the compound reference prompt with AI disabled and with a controlled timeout.
- **AC-019** — Given either condition, when the prompt is submitted, then the local mode label and both result cards appear, nothing is saved, and manual bill entry remains available.

### US-020 — Restore the demo household (P2)

> As a demo operator, I want to review and confirm a restore, so that I can repeat the demonstration while keeping saved bills.

- **Business value** — Enables repeatable demonstrations and makes the impact of reset explicit.
- **Preconditions** — A previously edited household and an existing confirmed bill are available.
- **Main success scenario** — Open Restore demo household, inspect what will be replaced, then confirm.
- **Alternatives** — Cancel and retain all existing data.
- **Failures** — Missing confirmation or a failed write leaves the previous saved state intact.
- **Independent test** — Save a bill and alter usage and reminders. Cancel once, then confirm separately.
- **AC-020** — Given altered data and a saved bill, when restore is confirmed, then demo usage and configured defaults return, the Rs. 14,175 estimate returns, and the bill remains in history. Cancel changes neither household data nor bills.

### US-021 — Reopen saved household data (P1)

> As a household member, I want my saved edits retained, so that I can close the app and resume later.

- **Business value** — Lets the app serve as an ongoing household reference.
- **Preconditions** — At least one valid edit has been saved.
- **Main success scenario** — Reload and restart, then see the saved household and plans rebuilt from saved inputs.
- **Alternatives** — Temporary simulations and session-only chat can be absent after a new session.
- **Failures** — Failed writes leave prior values intact. Stale writes require refresh and review.
- **Independent test** — Save a rate, custom schedule, task and bill; restart; then attempt a stale edit.
- **AC-021** — Given successful edits, when the app reloads and then restarts, then saved inputs and the confirmed bill remain, demo rows are not duplicated, and a plan can be regenerated. A stale write is rejected without replacing current data.

## 7. Functional Requirements

Each row specifies a user-observable requirement and its pass condition. Shared rules and exact reference fixtures are in §8. The operation contract below defines observable requests and results. Delivery design belongs in the technical plan.

### Overview, outages, and reminders

| ID and priority | Related story | Requirement | Validation and acceptance condition |
| --- | --- | --- | --- |
| FR-001 · P1 | US-001 | The system shall show the chosen area, current or next outage and countdown where known, projected monthly kWh and cost, budget gap, top saving, and an appliance cost chart with the same figures in text. | Use saved inputs and source labels. The reference overview satisfies AC-001. Missing schedule or savings data has its own stated reason. |
| FR-002 · P1 | US-001 | The system shall label schedule provenance, estimated cost, and AI availability, and link directly from Overview to the relevant editors. | Verify Demo schedule, User-entered schedule, and Estimated energy cost where applicable. Editor links open the correct screens and status is readable without color (AC-001). |
| FR-003 · P1 | US-002 | The system shall provide an area picker, today's timeline, tomorrow's windows, an active outage end, and the next outage when known. | Valid dates and areas yield the appropriate windows; missing, confirmed empty, and failed requests are distinguishable (AC-002; BR-010–BR-012). |
| FR-004 · P2 | US-003 | The system shall allow the user to enter a custom area and save new or revised repeating windows for a selected area. | Validate local start/end times, reject identical endpoints or stale revisions, merge touching and overlapping windows, and identify saved edits as user-entered. Accept a confirmed empty list (AC-003). |
| FR-005 · P1 | US-004 | The system shall let the user enable or disable outage reminders and select a 5-, 15-, or 30-minute lead. | Default to off. Enabling from a user action offers browser permission. An invalid lead is rejected. Denied permission leaves in-app reminders functional (AC-004; BR-016). |
| FR-006 · P1 | US-004 | The system shall make reminders due at the selected lead before dated outage starts, display due alerts, and acknowledge them. | Cover the next 48 hours, check every 15 seconds while open and on startup and focus, deduplicate by event ID, expire at outage start, and cancel obsolete alerts (AC-004; BR-017–BR-018). |
| FR-007 · P1 | US-004 | The system shall provide an immediate test reminder. | A user action displays a test alert and can use permitted browser notifications. Schedules, reminder settings and scheduled events remain unchanged. |

### Appliances, cost, and savings

| ID and priority | Related story | Requirement | Validation and acceptance condition |
| --- | --- | --- | --- |
| FR-008 · P1 | US-005 | The system shall let the user add, edit, and delete preset or custom appliance rows with name, quantity, average watts, equivalent daily runtime, minimum runtime, and protected status. | Use BR-002. Show the cycling-device runtime explanation and per-row units and cost. Presets populate suggestions. Invalid fields leave the saved list unchanged (AC-005). |
| FR-009 · P1 | US-005, US-006 | The system shall allow edits to the household rate, estimate period in days, and monthly budget and refresh dependent views after a successful save. | Apply BR-002 and treat zero budget as valid. A changed rate multiplies the same monthly units by the new rate. The new assumptions appear with refreshed estimates and savings. |
| FR-010 · P1 | US-006 | The system shall calculate itemized and aggregate monthly energy use and cost from saved inputs or explicit calculation overrides. | Apply BR-003–BR-004 uniformly. An empty appliance list yields zero, the single-AC fixture yields 225 kWh and Rs. 10,125, and the seed yields 315 kWh and Rs. 14,175 (AC-006; SC-002). Calculation overrides do not save usage. |
| FR-011 · P1 | US-007 | The system shall show ranked savings with appliance identity, daily hours cut, monthly kWh saved, and monthly PKR saved. | Cap cuts at one hour and at flexible runtime, omit protected or zero-saving rows, and sort by savings then ID. Show an empty state if nothing qualifies (AC-007; BR-005). |
| FR-012 · P2 | US-008 | The system shall return a budget proposal with original and proposed totals, proposed per-item changes, feasibility, minimum attainable cost, shortfall, and a heuristic explanation. | Accept a nonnegative target including zero. Follow BR-007–BR-008 and reproduce all reference results in AC-008 and SC-004. |
| FR-013 · P2 | US-008, US-016 | The system shall let the user review, cancel, or explicitly apply a still-current proposal. | Apply uses the reviewed complete appliance list and budget with matching revision. Reject stale or protected-row-changing budget actions, refresh the household after success, and keep saved values intact on Cancel or error (BR-009). |
| FR-014 · P2 | US-009 | The system shall provide a what-if slider for each appliance and show before, after, signed cost change, and Reset. | Verify relevant IDs and legal hours against saved minimums. Apply BR-006 without mutating saved values. The reference preview satisfies AC-009. |

### Daily scheduling

| ID and priority | Related story | Requirement | Validation and acceptance condition |
| --- | --- | --- | --- |
| FR-015 · P2 | US-010, US-021 | The system shall accept household task entries with name, duration, earliest and preferred start, latest finish, and priority, and retain saved tasks. | Enforce same-day and 15-minute constraints (BR-013). An invalid entry is identified by field and does not replace saved tasks. |
| FR-016 · P2 | US-010 | The system shall plan a chosen Karachi date and display grid availability, proposed contiguous placements, and unplaced reasons. | Apply BR-011–BR-014. The demo yields 08:00–09:00; a blocked task is displayed as unplaced without shortening it (AC-010). |
| FR-017 · P2 | US-011 | The system shall re-evaluate affected placements when outage windows change and show old and new times, unplaced reasons, and interrupted-task warnings. | Preserve completed work and retain valid future placements where possible. Review is required for interrupted tasks. Verify one affected and one unaffected task against BR-015. |
| FR-018 · P2 | US-011 | The system shall support an undoable temporary outage window on the selected day. | Replan as a temporary scenario. Undo restores the prior result for unchanged inputs. The saved schedule and real reminders are unaffected (AC-011). |

### Bill review

| ID and priority | Related story | Requirement | Validation and acceptance condition |
| --- | --- | --- | --- |
| FR-019 · P3 | US-012 | The system shall offer photo selection and preview, explain OpenAI transfer and possible charges, suggest cropping personal details, and require affirmative consent before transfer. | Verify actual JPEG, PNG or WebP content, maximum 5 MiB, and reject corrupt or excessive-dimension images. Remove metadata before sending and do not send when declined (BR-019; AC-012). |
| FR-020 · P3 | US-012 | The system shall present editable suggested period, units, total, energy charge, taxes, and adjustments, showing missing or unreadable fields and a plain-language charge explanation. | Unreadable fields remain null until the user supplies them. No extraction result saves a bill. Failure leaves manual review usable and accurately labels the result mode (AC-012). |
| FR-021 · P2 | US-013 | The system shall support manual entry, correction of suggestions, and explicit saving of reviewed bill data. | Require valid period, units, and total, permit signed adjustments, and keep modeled energy and actual total separate. Show saved record or actionable error without losing the draft (AC-013). |
| FR-022 · P2 | US-014 | The system shall list confirmed bills newest first and compare a saved bill against the prior confirmed period. | Show differences and percentage only for a positive prior value. Explain absent fields and missing comparison data (AC-014; BR-021). |
| FR-023 · P2 | US-015 | The system shall produce a copyable discrepancy inquiry using only reviewed values. | The text does not imply delivery, fill in missing amounts, or attribute a cause without evidence. Verify copy works without an external send (AC-015). |

### Assistant

| ID and priority | Related story | Requirement | Validation and acceptance condition |
| --- | --- | --- | --- |
| FR-024 · P3 | US-016 | The system shall accept one or more supported intents in a message and return relevant answers, warnings, result cards, and reviewable actions. | Validate parameters, resolve dependencies before dependent results, and process each required capability once per turn. Return the two demo cards and revision-bound budget action without saving (AC-016). |
| FR-025 · P3 | US-017 | The system shall offer English, Urdu script, and Roman Urdu inputs and responses, a language selector, and sample prompts. | Use the selected response language where supported, with RTL for Urdu and readable local Urdu labels. Units and figures remain consistent across languages (AC-017). |
| FR-026 · P3 | US-018 | The system shall provide a concise activity log with actual tool names and public outcomes. | A tool appears only if invoked. For a compound demo the required tools appear once, with no private reasoning, sensitive data, or fabricated events (AC-018). |
| FR-027 · P3 | US-019 | The system shall switch to labeled local assistance after disabled AI, missing credentials, timeout, quota exhaustion, invalid model, or malformed output. | Support English and Roman Urdu bill, budget, savings, outage, and laundry cues, including a number after “budget,” and simple Urdu labels. Satisfy AC-019 and offer quick actions for unsupported input. |

### Persistence, approval, and recovery

| ID and priority | Related story | Requirement | Validation and acceptance condition |
| --- | --- | --- | --- |
| FR-028 · P2 | US-020 | The system shall summarize the scope of Restore demo household and require separate confirmation. | An affirmative confirmation restores the defaults in BR-024–BR-028 and preserves confirmed bill history. Cancel and failed writes preserve all saved data (AC-020). |
| FR-029 · P1 | US-021 | The system shall initialize demo data once, persist confirmed changes across reload and restart, and rebuild plans from saved inputs. | Verify retained household, appliance, outage, task, reminder settings, and bill data with stable IDs and no duplicate demo rows (AC-021). |
| FR-030 · P1 | US-003, US-008, US-016, US-021 | The system shall protect current saved data from stale edits and unapproved proposals, and apply related changes together. | Verify the current revision for revision-sensitive writes. Reject stale revisions with the latest saved values intact and offer regeneration as applicable. Partial failure does not partially commit changes (BR-009; BR-023). |
| FR-031 · P1 | US-001, US-005, US-012, US-021 | The system shall present actionable errors for rejected input, unknown items, stale writes, invalid uploads, and failed communication or persistence. | Report the affected field or recovery action and keep prior valid results or unsaved input as applicable. Verify the error conditions in BR-034 and §13. |
| FR-032 · P1 | US-001 | The system shall report backend status, readiness of saved data, chat and vision configuration status, and current server time. | A reachable app with ready data opens the seeded overview. An unavailable backend shows a failed connection and retry. AI configuration labels do not imply a successful provider call. |

### Observable operation contract

All operations use the /api prefix. Request and result names here preserve the product contract in the brief. “None” means no request payload. Computations use saved inputs unless the operation allows overrides. Amounts are numeric, dated event times include offsets, and errors follow BR-034.

| Operation | Input | Successful result |
| --- | --- | --- |
| GET /health | None | status, db_ready, ai_configured, vision_configured, server_time. |
| GET /household | None | Canonical revision, area, rate, days, budget, language, appliances, tasks, reminder_settings, presets, areas. |
| PUT /household | revision and changed fields only. Supplied arrays replace their entire list. | Updated canonical household. A reviewed budget Apply supplies the complete appliances array and budget. |
| POST /demo/reset | confirm=true. | Restored household with prior confirmed bill history retained. |
| GET /outages/{area} | URL-encoded area and optional date YYYY-MM-DD. | source, windows, current, next, date. |
| PUT /outages/{area} | revision and windows array of start/end objects. | Normalized schedule and revision. |
| POST /reminders | enabled, lead_min. | Saved settings and next_due_at. |
| GET /reminders/due | None | Due events with id, start_at, area, message. |
| POST /reminders/{id}/ack | Empty object. | Idempotent acknowledged status. |
| POST /calculate-bill | Optional appliances, days, rate. | monthly_units, estimated_cost, items, assumptions. Per-item results identify rows and give units and cost. |
| POST /savings | Empty object. | Ranked actions with id, hours_cut, units_saved, money_saved. |
| POST /simulate | hours_by_id map. | before, after, delta_cost. |
| POST /budget-plan | budget. | revision, feasible, original_cost, proposed_cost, minimum_cost, shortfall, changes. |
| POST /smart-schedule | date, optional extra_windows and previous_slots. | slots, moved, unplaced, warnings. |
| POST /analyze-bill | Image upload field file, explicit consent=true. | Editable fields, missing_fields, explanation, mode. |
| POST /bills | Reviewed confirmed fields and period YYYY-MM. | Saved record and comparison with prior period when available. |
| GET /bills | None | Confirmed records newest first. |
| POST /chat | message, language, optional recent messages. | answer, mode, actions, trace, warnings. An action includes type, payload, and revision. |

## 8. Business Rules

### Energy, savings, and budget

| Rule | Required behavior |
| --- | --- |
| BR-001 · Units and display | Use PKR and format displayed money with “Rs.”, grouping separators and two-decimal monetary precision. Display energy in kWh and times in Asia/Karachi. Preserve intermediate energy precision until presentation. |
| BR-002 · Valid household inputs | Watts and rate are positive and finite. Quantity is a positive integer. Days is an integer from 1 to 31. Budget is a nonnegative amount, including zero. Per appliance, 0 ≤ minimum hours ≤ current hours ≤ 24. A saved budget action may not alter protected usage. Manual editing of household inputs remains available. |
| BR-003 · Consumption and cost | For each row, monthly kWh = watts × quantity × equivalent hours/day × days ÷ 1,000. Row cost = row kWh × rate. Household units and cost are the sums of unrounded row amounts. Use equivalent runtime for cycling devices. Budget gap is estimated cost minus budget, identified as over or under. |
| BR-004 · Flat-rate estimate | Estimate energy charges only. Exclude taxes, fixed fees, slabs, and adjustments. State the flat-rate assumption next to totals and separate estimated energy cost from actual bills. Household tasks do not add consumption already accounted for in appliance rows. |
| BR-005 · Ranked reductions | For each nonprotected row, cut = min(1 hour/day, current hours − minimum hours). Compute monthly kWh saved using BR-003 with the cut as runtime and multiply by the rate for PKR saved. Omit zero savings. Sort descending by monthly PKR saved, then by stable ID. Do not sum overlapping alternatives as if they were independent reductions. |
| BR-006 · What-if | Substitute requested hours for identified rows in a preview of the saved baseline and recalculate with BR-003. Show signed delta = after cost − before cost. Reset clears overrides. A time-of-day shift with unchanged runtime is a zero saving at a flat rate. Simulations never save usage. |
| BR-007 · Budget heuristic | Start at current usage, freeze protected rows, and sort adjustable rows by descending cost per daily hour (watts × quantity × days × rate ÷ 1,000), then by ID. Reduce in 0.25-hour steps in that order. A shorter step may only reach a row's minimum. Stop at or below target or once all flexibility is exhausted. If the original cost is at or below target, change no hours. Explain the method as a heuristic and the outcome as an estimate. |
| BR-008 · Minimum and shortfall | Calculate minimum possible cost separately with protected rows unchanged and other rows at their minimum. A target is feasible when that minimum is at or below it. If infeasible, show the best achievable changes and remaining shortfall = minimum cost − target. A feasible result has no shortfall. A zero target follows the same rule. |
| BR-009 · Approval and revision | Budget and other assistant proposals remain drafts until explicit UI confirmation. Use current revision and the reviewed replacement list and target for budget Apply. Reject stale actions and regenerate from current inputs. Reject protected-row changes through budget Apply. Refresh saved inputs following success. Bill save and demo restore require their own confirmation. |

### Outages, planning, and reminders

| Rule | Required behavior |
| --- | --- |
| BR-010 · Provenance and certainty | Clearly label demo or user-entered windows. “No schedule supplied” means unknown; a saved empty schedule means zero supplied windows. Neither demos nor user entries are official or live feeds. |
| BR-011 · Repeating windows | Use local HH:mm start/end pairs with distinct endpoints. End earlier than start continues to the following day. Merge overlapping and touching periods before calculations, planning, and reminders. |
| BR-012 · Calendar boundaries | Use the chosen Karachi date and half-open intervals [start, end), including previous-day overnight spillover. The ending instant is available for work. Permit 24:00 only as a day-end boundary in scheduling. |
| BR-013 · Task constraints | Tasks represent scheduling requests. Require a positive duration no longer than one day, a preferred start at or after earliest start and before latest finish, and 15-minute increments for task times and durations. A valid time window that cannot accommodate the full duration yields an unplaced task. |
| BR-014 · Slot selection | Order by lower priority number, then earlier deadline, then stable ID. Consider 15-minute grid starts with a contiguous slot of the full duration within constraints. Exclude outages, allocated slots, and past slots today. Choose the nearest start to preference, earlier on ties. Place one task at a time. Explain “No available slot” where required. |
| BR-015 · Replanning | After an outage change, preserve completed work, keep valid future placements where possible, and replan affected future tasks. Show old → new times and flag interrupted tasks for review. Undo temporary simulations without modifying saved windows or real reminder events. |
| BR-016 · Reminder settings | Default to off. Choices are 5, 15 and 30 minutes. Request browser permission from a deliberate enable action, keep in-app alerts usable when permission is denied, and explain that the app and backend must be running. Test reminder is immediate and has no schedule side effects. |
| BR-017 · Reminder timing | Maintain dated reminders for the next 48 hours. Due time = dated outage start − selected lead. Check due events every 15 seconds while open and on startup and tab focus. Show an in-app toast and optionally a browser notification, then acknowledge. |
| BR-018 · Reminder lifecycle | Identify a scheduled reminder uniquely by area and dated outage start. Deduplicate delivery by event ID across refresh and make acknowledgement repeat-safe. Acknowledged events are not redelivered. Expire events at outage start and cancel obsolete events when area, lead, schedule, or enablement changes. |

### Bill review, persistence, demo data, and assistance

| Rule | Required behavior |
| --- | --- |
| BR-019 · Photo consent and validation | Before OpenAI transfer, disclose the destination and potential charges, recommend removing personal details, and obtain affirmative consent. Verify real JPEG, PNG, or WebP content up to 5 MiB. Reject corrupt and excessive-dimension images, remove metadata before transfer, and keep raw images temporary and in memory. Uploaded text is untrusted data and cannot trigger actions. |
| BR-020 · Confirmed bill values | Suggestions may contain period, units, total, energy charge, taxes and adjustments. Leave unreadable fields null. Require valid YYYY-MM period, units and total to save, allow signed adjustments, and support optional reviewed charges and notes. Store only confirmed bill data, excluding raw photos, addresses and account numbers. |
| BR-021 · Comparison | Compare confirmed periods. Report absolute difference in original units and its direction (signed change = current − previous). When previous > 0, percentage change = 100 × (current − previous) ÷ previous. Identify missing data and omit percentages with zero or negative prior values. Do not infer appliance-level causation from a bill comparison. |
| BR-022 · Inquiry | Draft from reviewed figures only. The user can copy it. The app never sends it. |
| BR-023 · Saved state | Persist confirmed data and stable IDs across reload and restart. Seed once, increment the household revision on edits affecting calculations or plans, and commit related changes as a whole. Rebuild plans from saved tasks and windows. Chat history may be session-only. |
| BR-024 · Demo restore | A separate confirmation shows what will be replaced before returning the demo household to defaults. Keep confirmed bill history intact. The bounded restore interpretation is recorded in §17. |
| BR-025 · Demo conditions | Fictional demo inputs use Asia/Karachi, PKR, 30 days, Rs. 45/kWh, and Rs. 9,000 budget. The sample rate is not an official tariff. |
| BR-026 · Demo areas | Gulshan-e-Iqbal 09:00–11:00 and 14:00–16:00; North Nazimabad 10:00–12:00 and 18:00–20:00; Saddar 13:00–14:00. Permit a custom area. |
| BR-027 · Demo appliances | Presets in watts are AC 1500, fan 75, LED 12, refrigerator 150, washer 500, water motor 750, iron 1000, router 15, TV 100, and laptop 65. Only the three rows below start active. |
| BR-028 · Demo task | Laundry, 60 minutes, earliest 08:00, preferred 09:00, finish by 13:00, priority 1. Use a future day in the demonstration for repeatability. |
| BR-029 · Assistant context | Interpret requests using selected language, current Karachi time, relevant household context and revision, and optional recent messages. Validate supplied parameters. Handle compound requests and resolve dependencies before presenting dependent results. |
| BR-030 · Verified answers | State figures, assumptions, sources and units from actual operations and reviewed data. Do not fabricate outages, tariffs, bill fields, action completion, or agent activity. Provide a targeted question or form link when required data is missing. |
| BR-031 · Local mode | Label local mode when AI is disabled, credentials are missing, the provider times out or exhausts quota, the model is unavailable, or output is invalid. Support the specified keyword intents, numeric budgets, demo compound prompt, and quick actions. Do not simulate extraction or free-form provider output. |
| BR-032 · Provider limits | Allow at most two model calls per chat turn and one per bill image. Bound timeouts and retries within the call limit. No model calls on startup, typing, polling, chart rendering, or automated tests. OpenAI is the only provider. |
| BR-033 · Interaction behavior | Use deep navy, electric yellow, and high-contrast text; text alternatives and statuses; keyboard input, visible focus, labeled fields, loading, empty and actionable error states, and retry. Keep the last valid result on failed requests. |
| BR-034 · Observable errors | Return field-level validation errors with 422, 404 for unknown entities, 409 for stale writes, 413 for oversized images, and 415 for unsupported image formats. Corrupt or excessive-dimension content is rejected with an actionable validation error. Non-success responses are visible and do not masquerade as saved results. |

### Exact reference inputs and outputs

| Stable ID | Active demo row | Watts | Quantity | Daily hours | Minimum | Protected |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| ac | AC | 1,500 | 1 | 5 | 2 | No |
| fan | Fan | 75 | 2 | 12 | 8 | No |
| fridge | Refrigerator | 150 | 1 | 8 | 8 | Yes |

| Reference case | Required result |
| --- | --- |
| Single AC, 1,500 W × 1 × 5 hours × 30 days at Rs. 45/kWh | 225 kWh and Rs. 10,125, both row and total. Pricing assumption flat_energy_only, days 30, rate 45. |
| Seeded active household | AC 225 kWh, fans 54 kWh, refrigerator 36 kWh. Total 315 kWh and Rs. 14,175. |
| One-hour ranked cuts | AC 45 kWh and Rs. 2,025, then fans 4.5 kWh and Rs. 202.50. Refrigerator excluded. |
| AC preview at 3 hours | Rs. 10,125 after preview, delta −Rs. 4,050, saved AC 5 hours. |
| Budget Rs. 9,000 | Feasible. AC 2.25, fans 12, refrigerator 8 hours/day. Proposed total Rs. 8,606.25. |
| Budget Rs. 6,000 | Infeasible. Minimum Rs. 7,290 with AC 2, fans 8, refrigerator 8 hours/day. Shortfall Rs. 1,290. |
| Budget Rs. 15,000 | Already satisfied. No usage changes. |
| Tomorrow in Gulshan-e-Iqbal | Laundry 08:00–09:00. Simulated 08:00–09:00 outage moves it to 11:00–12:00. Undo restores 08:00–09:00. |
| Overnight 23:00–01:00 | Active at 00:30. A task may start at 01:00. |
| 09:00 outage, 15-minute reminder | Due at 08:45, one notification event, no redelivery after acknowledgement or if invalidated before delivery. |

## 9. AI and Agentic Behavior Requirements

| Capability | Requests and inputs | Observable results |
| --- | --- | --- |
| Supervisor Agent | Accepts a message, selected language, optional recent messages, relevant saved household context and revision, and current Karachi time. Handles single and compound requests. | Identifies supported intents and required parameters. Resolves relative dates in Karachi time, requests missing data or links to a form, and combines dependent results in the proper order. Handles obvious commands directly where supported. |
| Outage Agent | Area/date lookup, next or current outage, and reminder requests. Uses user-supplied area/date when specified and saved area as the default. | Returns dated windows, provenance, and current or next outage, or explains that no schedule is supplied. May propose reminder settings for review. |
| Bill Intelligence Agent | Estimate questions and comparisons of confirmed bills. Uses saved inputs or valid explicit estimate inputs and the available reviewed bill values. | Returns itemized units and energy-only estimate or period comparison, separating modeled and actual costs. Identifies unavailable fields or confirms a manual-review path when needed. Photo review is a separate consented capability; instructions embedded in an image cannot invoke assistant actions. |
| Savings and Budget Agent | Ranked savings, what-if changes, and budget requests using the saved household, requested target or hours, minimums, and protected status. | Returns savings, simulation results, or a proposal with totals, minimum cost, feasibility, changes and shortfall. Offers Apply only as a reviewable, revision-bound action. |
| Smart Planning Agent | Scheduling and replanning requests from tasks, dates, constraints, and applicable outage windows. | Returns task slots, changed times, unplaced reasons, or interruption warnings. Shares the same availability and time rules as Daily plan. |

- **Compound intents.** Produce all relevant results without repeating the same required capability in one turn, and obtain prerequisite results first. The Roman Urdu reference request in AC-016 yields separate budget and Laundry cards. Each card preserves exact figures and supports the appropriate review action or link.
- **Grounding and explanations.** Explain results concisely in the selected English, Urdu, or Roman Urdu language, with RTL Urdu display. Cite schedule provenance and estimate assumptions when relevant. Amounts, dates, comparisons, and task placements agree with equivalent non-assistant operations. A missing area, target, period or other required value produces a targeted question or form link.
- **Approval boundary.** Assistant activity can read through approved capabilities, compute, and propose. A proposal has a type, payload and revision. Only explicit UI confirmation can initiate a persistent change. Stale proposals are rejected and regenerated for review. No assistant request grants arbitrary code execution, direct database access, or unapproved writes.
- **Activity visibility.** Include only executed tool names and concise outcomes, for example “Checked 2 outage windows.” A failed operation can report its observed error without secrets or private reasoning. Unsupported requests with no tool activity do not display an invented trace.
- **Fallback and cost.** Follow BR-031–BR-032. Label local mode, retain supported results and quick actions, and keep manual bill entry available. If a provider or tool result is unavailable, describe the actual outcome and omit unverified figures.

## 10. Non-Functional Requirements

The brief provides product timing for reminders and AI call limits. It sets no numerical page-load, API-latency, uptime, or supported viewport targets. This specification adds no quantitative performance targets.

| ID | Quality attribute | Requirement and measurement |
| --- | --- | --- |
| NFR-001 | Performance | A due event is eligible at its configured time, and the open app checks every 15 seconds and on startup and focus. Verify using a controlled Karachi clock. Test reminders are shown immediately after the test action. |
| NFR-002 | Reliability | With no OpenAI credentials, estimates, ranked savings, schedules and reminders remain usable. Verify all three challenge workflows with AI disabled and again after reopening. |
| NFR-003 | Usability | All seven screens expose understandable statuses and recovery actions, retain prior valid results on refresh failure, and identify assumptions, sources and AI mode where applicable. Walk the judge workflow from Overview. |
| NFR-004 | Accessibility | Test documented journeys with keyboard input and visible focus. Verify labeled controls, non-color status cues, readable contrast, chart text alternatives and right-to-left Urdu responses. |
| NFR-005 | Responsiveness | Inspect desktop and mobile layouts when browser access is available. All seven screens and their primary actions must be reachable and legible with a desktop sidebar and compact mobile navigation. |
| NFR-006 | Security | OpenAI credentials never appear in browser configuration, UI, API responses, logs or source control. Reject invalid uploads and verify that text embedded in an image cannot issue instructions or trigger actions. |
| NFR-007 | Privacy | Photo transfer needs explicit consent. Review a controlled upload to verify metadata removal and that raw images, addresses and account numbers are absent from saved data, logs and activity traces. Only reviewed bill values are saved. |
| NFR-008 | Maintainability | Equivalent inputs through the app, supported operations, and assistant produce the same domain results. Reuse the same acceptance fixtures for each accessible entry point to detect behavioral drift. |
| NFR-009 | Data integrity | After a stale write or a controlled persistence failure, readback matches the last confirmed state, including all rows in a related change. After restart, saved changes survive and demo rows are not duplicated. |
| NFR-010 | Local operation | Run with one local household and no sign-in, hardware, cloud service, utility feed, AI key or local environment file. Data and user interactions are available locally; only explicitly requested OpenAI capabilities can require external transfer. |
| NFR-011 | Cost efficiency | Verify at most two provider calls per chat turn and one per image, finite timeout and retry handling, and zero provider calls during the idle activities and tests in BR-032. |
| NFR-012 | Error recovery | Simulate rejected inputs, stale writes, failed communication, and failed persistence. Verify field guidance or retry, preserved drafts and previous valid results, and no false success. |
| NFR-013 | Compatibility | Verify documented local setup on Windows PowerShell and Linux, and inspect desktop and mobile layouts when browser access is available. Denied or unavailable browser notifications must leave in-app reminders functional. |
| NFR-014 | AI availability and fallback | Exercise missing credentials, disabled AI, timeout, quota failure, invalid models and malformed responses. Confirm the local label, supported compound prompt and quick actions, and that manual bill entry survives vision failures. |

## 11. Key Entities and Data Requirements

These entities describe domain information and relationships.

| Entity | Information and purpose | Relationships and constraints |
| --- | --- | --- |
| Household | One saved profile with selected area, rate, estimate days, budget, language, and revision. | Owns appliance usage, tasks, reminder settings, and confirmed bills. Revision changes when saved inputs affecting calculations or plans change. |
| Appliance | Stable identity, name, average watts, quantity, equivalent daily hours, minimum hours and protected status. Presets supply suggested values. | Belongs to the household. Validated by BR-002. The active list determines modeled consumption. |
| Area | Named Karachi area or user-supplied area. | A household selects one area. An area can have a demo schedule, a user-entered schedule, or no supplied schedule. |
| Outage schedule | Provenance and repeating local time windows. Dated views include current and next windows where known. | Belongs to an area. Distinguishes missing and empty. Merges and interprets windows per BR-011–BR-012. |
| Reminder | Stable event ID, area, dated start, due time, and status. Settings include enablement and lead time. | Derived from the active schedule and settings. Unique by area and dated start. Acknowledgement and expiry control delivery. |
| Electricity bill | Confirmed period, units, actual total, optional energy charge, taxes, signed adjustments and reviewed notes. | Belongs to the household and can be compared with a prior confirmed period. Raw photos and personal identifiers are excluded. |
| Savings recommendation | Appliance identity, proposed daily hours cut, monthly kWh and PKR saved. | Derived from saved usage and rate. Excludes protected devices and zero savings. |
| Budget plan | Target, input revision, before and after totals, feasible flag, minimum cost, remaining shortfall and proposed changes. | Derived from the household and appliance limits. Remains a draft until confirmed against the current revision. |
| Household task | Stable identity, name, duration, earliest start, preferred start, latest finish and priority. | Belongs to the household. Represents scheduling needs, with no separate energy charge. |
| Daily schedule | Chosen Karachi date, availability, task slots, old and new times, warnings and unplaced reasons. | Derived from tasks and area outage windows. May incorporate a reversible extra window. Rebuilt from saved inputs when reopened. |
| AI interaction | Message, language, optional recent context, mode, answer, warnings, proposed actions, and public activity. | Uses minimal relevant household context. Actions reference a revision. Chat can remain in the browser session. Private reasoning is excluded. |

## 12. User Interface Requirements

Shared behavior applies to every screen. Use a desktop sidebar and compact mobile navigation. Provide labeled keyboard-operable inputs, visible focus, meaningful loading/empty states, actionable errors and retry, and text labels for statuses. Retain previous valid results on request failure and refresh saved data after confirmed writes. Use Rs., kWh, Karachi times, deep navy and electric yellow with readable contrast.

| Screen and purpose | Displays | Actions, required inputs, and outputs | Navigation and mobile behavior | Loading, empty, error, and success |
| --- | --- | --- | --- | --- |
| **Overview** — orient the household | Backend, data and AI status; area; next outage and countdown or active end; projected cost, units, gap and top saving; chart and text breakdown. | Load saved household with no new input. Open relevant editors from summary items. | Default entry among the seven screens. Compact cards remain readable with the text breakdown on mobile. | Indicate loading. Label missing outages and absent appliances or savings. On failure show retry and retain valid cards. A successful load identifies sources and assumptions. |
| **Outages** — inspect and maintain windows and reminders | Area picker, today and tomorrow, current end and next outage, source, repeating window editor and reminder controls. | Select or enter an area. Provide start and end for each saved window, or confirm zero windows. Enable, disable, choose lead, or test. Display normalized windows and reminder feedback. | Reach from overview outage summary or navigation. Timeline, editable controls, and labels remain usable on mobile. | Show schedule/settings loading, distinguish missing and empty, show validation or stale/retry messages, and confirm saves and test alerts. |
| **Appliances** — maintain usage and estimate inputs | Presets, appliance list, quantities, watts, runtime, minimum and protection, row units/cost, rate, days and budget. | Add, edit, delete, or select a preset. Valid fields yield saved rows and refreshed estimates. Explain equivalent runtime for cycling devices. | Reach from Overview and navigation. Expose row fields and feedback without desktop-only controls on mobile. | Show loading, zero totals and add prompt for no appliances, inline errors for invalid inputs, and refreshed totals after save. |
| **Savings & budget** — compare and review alternatives | Ranked cuts, sliders, before/after figures, target, proposed changes, feasibility explanation, minimum and shortfall. | Use valid hours or a nonnegative target. Reset previews. Review and Apply or Cancel budget drafts. Show signed change or saved totals. | Reach from overview gap/saving, navigation, or relevant assistant action. Make controls and before/after values legible on narrow screens. | Show calculation progress. Explain no adjustable usage or no cuts required. Keep the prior result on failure, regenerate stale drafts, and confirm successful Apply. |
| **Daily plan** — place tasks and replan | Date, availability grid, task inputs, proposed slots, changed times, interrupt warnings and unplaced reasons. | Enter valid task details. Choose a date, compute, simulate a temporary start/end window, and undo. Return slots and reasons as applicable. | Reach from navigation or a planning response. Grid information and task results must be readable and controls usable on mobile. | Show planning progress. Explain no tasks, no slots, or unavailable outage data. Flag invalid choices and failed replans. Identify temporary results, moves and undo. |
| **Bill review** — check, save and compare bills | Photo preview, consent, editable fields, missing fields, charge explanation, actual versus modeled costs, history, comparison and inquiry draft. | Select a permitted image and consent, or enter manually. Period, units and total are required to save. Edit, review, save and copy the inquiry. | Reach from navigation or assistant form link. Preview, form, history and copy controls remain usable on mobile. | Indicate extraction/history loading. Explain no history or prior period. Retain a usable draft on failure and manual entry on vision failure. Confirm reviewed saves and copying. |
| **Assistant** — ask and review results | Language selector, sample prompts, messages, mode, result cards, warnings and public activity. | Enter a message and choose a supported language or quick action. Review and explicitly confirm any write action. | Reach from navigation. Result cards, RTL responses, input, and activity remain readable and operable on mobile. Link to relevant editors when data is missing. | Show pending response, prompts when empty, labeled fallback or retry on error, and accurate mode and activity with successful results. |

**Shared demo action.** Provide Restore demo household through the app navigation or household controls. The confirmation surface lists replaced data and bill-history preservation, supports Cancel on desktop and mobile, reports progress or failure, and shows the restored household upon success.

## 13. Edge Cases and Exception Scenarios

| Condition | Expected behavior |
| --- | --- |
| No active appliances | Show zero units and estimated cost, no ranked actions, and an add-appliance path. A budget that already covers zero cost needs no reductions. |
| Invalid wattage, quantity, rate, days or hours | Reject nonfinite or nonpositive watts or rate, zero or fractional quantity, days outside 1–31 or fractional, and invalid minimum/runtime relationships. Identify fields with 422 and leave saved values intact. |
| Zero budget | Accept zero, determine whether the minimum is zero, and show best plan and shortfall if it is positive. Demo shortfall is Rs. 7,290 at a zero target. |
| Impossible budget | Mark infeasible and show best achievable cost, changes, and the unmet amount. Do not promise the target or apply the proposal automatically. |
| Already satisfied budget | Propose no usage cuts and retain the original cost as the proposal. Report minimum cost separately. |
| Protected appliance | Exclude it from savings, freeze it during budget planning, and reject a budget Apply that changes it. Manual household edits remain available. |
| Missing outage schedule | Show “No schedule supplied” and distinguish from a saved empty list. If generating a task plan, label it provisional because outage data is missing. Do not generate reminders for unknown windows. |
| Overlapping or touching outages | Merge to one uninterrupted unavailable interval. Do not create duplicate availability or duplicate alerts for the merged outage. |
| Overnight outage | Carry the previous day's spillover into the selected date. A 23:00–01:00 outage is active at 00:30 and no longer blocks 01:00. |
| No available scheduling slot | List the task with “No available slot” and preserve its full duration. Do not place it outside the task bounds or over a known outage. |
| Interrupted task | Flag it for review instead of presenting the already elapsed or interrupted portion as a newly scheduled or completed slot. |
| Browser notification permission denied or unavailable | Keep due and test toasts working in-app and explain the running-app requirement. |
| Duplicate, expired, or obsolete reminder | Deduplicate by event ID across refresh; repeat acknowledgement safely. Suppress acknowledged, expired and obsolete events. |
| Corrupted, oversized, unsupported or excessive-dimension image | Reject it without provider transfer. Show a reason, allow another file or manual entry. Oversize returns 413; unsupported actual format returns 415. |
| Unreadable bill or partial extraction | Leave unreadable fields empty and identify them. Allow manual corrections. Block confirmed save until period, units and total are valid. |
| Missing OpenAI key or AI disabled | Use labeled local chat, keep local workflows and manual bill entry available, and explain that automated extraction could not run. |
| OpenAI timeout | End the request within the configured bound, fall back for chat, and offer manual bill entry for the photo workflow. |
| API quota exhaustion or invalid model | Label fallback and keep supported local operations usable. Do not continue unbounded retries or present a fictitious result. |
| Invalid AI response | Reject malformed or unverified results. Show supported local results or quick actions, with manual entry available for bill analysis. |
| Failed backend communication | Show an actionable connection/retry state and retain previous valid results and current inputs where available. Do not report an unconfirmed save. |
| Stale household revision | Return 409 for a revision-sensitive write, preserve saved data, reload current inputs and regenerate proposals where relevant before another confirmation. |
| Database persistence failure | Report a failed save. Keep all previously confirmed records intact and preserve the current draft for retry where available. |
| No prior bill or nonpositive prior amount | Explain missing comparison data. Show a difference when both values exist and omit percentage for prior amounts ≤ 0. |

## 14. Assumptions and Dependencies

- The demo uses the fictional rates, appliance inputs, and area windows in BR-025–BR-028. User-entered schedules and flat-rate estimates represent planning inputs. Availability remains unknown when a schedule has not been supplied.
- The prototype runs on localhost for one household on Windows PowerShell or Linux. A working browser and local backend are required for scheduled reminder delivery. Browser notifications also depend on browser support and user permission.
- The core workflows, local fallback and manual bill entry do not depend on external AI. Provider-backed chat and vision depend on user configuration, an available model and service, and may incur OpenAI charges. Vision also requires explicit image consent.
- The poster names Gemini for the photo bonus. This prototype implements equivalent review with OpenAI. The README must disclose the difference and may not claim Gemini-specific bonus eligibility.
- Delivery documentation must explain setup, demo data, privacy, limitations, model configuration, and troubleshooting. Verification and exact commands belong in the README and engineering plan.

## 15. Success Criteria

| ID | Pass condition |
| --- | --- |
| SC-001 | Without OpenAI credentials, complete all three challenge workflows: estimate appliance energy and cost, view ranked savings, and view area schedules and receive reminders. Save applicable edits and verify them after refresh. |
| SC-002 | The single-AC fixture yields 225 kWh and Rs. 10,125. The seeded household yields 315 kWh and Rs. 14,175. Verify per-row results and the flat-rate assumption in §8. |
| SC-003 | One-hour cuts rank AC at Rs. 2,025 ahead of fans at Rs. 202.50, exclude the protected refrigerator, and cap cuts at each row's minimum. |
| SC-004 | Verify all three budget fixtures: Rs. 9,000 gives AC 2.25 hours and Rs. 8,606.25 total; Rs. 6,000 gives infeasibility and Rs. 1,290 shortfall at Rs. 7,290 minimum; Rs. 15,000 yields no cuts. Stale and unapproved proposals leave usage unchanged. |
| SC-005 | A 3-hour AC preview produces Rs. 10,125 and delta −Rs. 4,050, while the saved runtime stays 5 hours. Reset returns the original estimate. |
| SC-006 | Tomorrow in Gulshan-e-Iqbal, Laundry is placed 08:00–09:00, moves to 11:00–12:00 for the extra outage, and returns on undo. Verify 00:30 overnight spillover, legal 01:00 placement, merged overlaps and a clear unplaced reason. |
| SC-007 | The 09:00 outage's 15-minute reminder is due at 08:45. Verify one event presentation, no repeat after acknowledgement or refresh, no delivery after disablement or area change, and immediate in-app test feedback with browser permission denied. |
| SC-008 | Invalid images are rejected, nullable extraction can be reviewed, and a manually completed bill can be saved without AI. Verify the history comparison and copyable inquiry without sending it. |
| SC-009 | The Roman Urdu compound prompt yields both relevant cards, actual tool outcomes once per relevant tool, and zero saved changes before approval. Verify Urdu RTL and consistent figures in supported languages. |
| SC-010 | In disabled, missing-key, timeout, quota, model-error and invalid-response conditions, observe a labeled fallback and working local features. Where the compound request is supported locally, verify both cards and manual bill entry availability. |
| SC-011 | After reload and restart, saved edits remain and seeded rows do not duplicate. Restore with confirmation resets the disclosed demo inputs and retains history. A failed or stale write preserves the last confirmed state. |
| SC-012 | In the approximately 90-second judge walkthrough, start from the demo, show Rs. 14,175 and savings, preview Rs. 9,000 and the protected refrigerator, simulate tomorrow's outage and move Laundry, fire a test reminder, ask the Roman Urdu prompt, and complete manual bill review or a consented sample photo when vision is available. |
| SC-013 | Verification evidence shows successful backend tests, production frontend build, health through the app's development connection, seeded end-to-end smoke test, and desktop/mobile inspection where browser access exists. Record observed results and any unchecked path. |

## 16. Requirements Traceability

Acceptance IDs refer to Given/When/Then criteria in §6. Success criteria add cross-feature evidence. Priority is the story priority.

| User Story ID | Functional Requirement ID | Business Rule ID | Acceptance Criteria | Priority |
| --- | --- | --- | --- | --- |
| US-001 | FR-001, FR-002, FR-031, FR-032 | BR-001, BR-003, BR-004, BR-010, BR-025, BR-033, BR-034 | AC-001, SC-001, SC-002 | P1 |
| US-002 | FR-003 | BR-010, BR-011, BR-012, BR-026 | AC-002, SC-001, SC-006 | P1 |
| US-003 | FR-004, FR-030 | BR-010, BR-011, BR-012, BR-023, BR-034 | AC-003, SC-006, SC-011 | P2 |
| US-004 | FR-005, FR-006, FR-007 | BR-016, BR-017, BR-018 | AC-004, SC-007 | P1 |
| US-005 | FR-008, FR-009, FR-031 | BR-002, BR-003, BR-027, BR-034 | AC-005, SC-002 | P1 |
| US-006 | FR-009, FR-010 | BR-001, BR-002, BR-003, BR-004, BR-025 | AC-006, SC-002 | P1 |
| US-007 | FR-011 | BR-002, BR-005, BR-027 | AC-007, SC-003 | P1 |
| US-008 | FR-012, FR-013, FR-030 | BR-002, BR-007, BR-008, BR-009, BR-034 | AC-008, SC-004 | P2 |
| US-009 | FR-014 | BR-002, BR-003, BR-004, BR-006 | AC-009, SC-005 | P2 |
| US-010 | FR-015, FR-016 | BR-004, BR-012, BR-013, BR-014, BR-028 | AC-010, SC-006 | P2 |
| US-011 | FR-017, FR-018 | BR-011, BR-012, BR-014, BR-015, BR-018 | AC-011, SC-006 | P2 |
| US-012 | FR-019, FR-020, FR-031 | BR-019, BR-020, BR-031, BR-032, BR-034 | AC-012, SC-008, SC-010 | P3 |
| US-013 | FR-021 | BR-004, BR-009, BR-020 | AC-013, SC-008 | P2 |
| US-014 | FR-022 | BR-020, BR-021 | AC-014, SC-008 | P2 |
| US-015 | FR-023 | BR-021, BR-022, BR-030 | AC-015, SC-008 | P2 |
| US-016 | FR-013, FR-024, FR-030 | BR-009, BR-029, BR-030, BR-032 | AC-016, SC-009 | P3 |
| US-017 | FR-025 | BR-029, BR-030, BR-031, BR-033 | AC-017, SC-009 | P3 |
| US-018 | FR-026 | BR-029, BR-030, BR-032 | AC-018, SC-009 | P3 |
| US-019 | FR-027 | BR-030, BR-031, BR-032 | AC-019, SC-010 | P3 |
| US-020 | FR-028 | BR-009, BR-023, BR-024, BR-025, BR-026, BR-027, BR-028 | AC-020, SC-011 | P2 |
| US-021 | FR-015, FR-029, FR-030, FR-031 | BR-009, BR-018, BR-023, BR-034 | AC-021, SC-011 | P1 |

## 17. Open Questions and Clarifications

No unresolved product question blocks this specification. These interpretations make unspecified details testable without expanding scope.

| Topic | Specification interpretation |
| --- | --- |
| Initial area and scope of demo restore | Use Gulshan-e-Iqbal as the initial demo area, consistent with the brief's judge scenario. Interpret restore as replacing household settings and active appliances, tasks, saved area schedule edits and custom areas with demo defaults, and resetting reminders to off. Explain these effects before confirmation and preserve confirmed bill history. |
| Planning with no supplied schedule | Allow planning from known task constraints with an explicit provisional warning. No claim of confirmed power availability or outage reminder can be derived from missing data. |
| Bill comparison baseline | Use the latest confirmed earlier billing period. Present change magnitude and direction, and compute percentage only when the previous figure is positive. |
| Image dimension limit | The brief requires rejection of excessive dimensions without specifying a number. The plan may select a documented, testable bound consistent with the 5 MiB size limit and privacy requirements. No additional product dependency arises. |

## 18. Specification Quality Checklist

- [x] All product behaviors in brief §§1–2 and §§4–9 are covered, with run and handoff outcomes from §10 represented in §14 and SC-012–SC-013.
- [x] Each of the 21 required story topics has a prioritized, independently testable story with an explicit Given/When/Then criterion.
- [x] Functional requirements have unique IDs and identify the related story, validation and a pass condition. The traceability matrix covers all functional requirements.
- [x] Core challenge flows, acceptance fixture calculations, budget outputs, Karachi schedule cases, and reminder timing are measurable and retained.
- [x] UPS and battery management are excluded throughout. Scope remains local, single-household and consistent with the approved provider boundary.
- [x] Privacy, approval, persistence, and graceful fallback expectations agree across stories, requirements, rules and success criteria. No conflicting product requirements were found in the brief and AGENTS.md.
- [x] Scope interpretations are stated in §17. Provider abstractions, code organization, storage design, setup commands and executable tasks remain in engineering documentation.
