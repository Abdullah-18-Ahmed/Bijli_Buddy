import { useState } from 'react';
import { Feedback, PageHeading } from '../components/AsyncState.jsx';
import { karachiDate, sourceLabel, time } from '../formatters.js';

const newTask = () => ({ id: crypto.randomUUID(), name: '', duration_min: 60,
  earliest: '08:00', preferred: '09:00', latest_finish: '13:00', priority: 1 });

function Availability({ date, schedule, temporary }) {
  if (!schedule) return null;
  const ranges = schedule.windows.flatMap((row) => row.segments.map(({ start_at, end_at }) => [
    Date.parse(start_at), Date.parse(end_at),
  ]));
  const dayStart = Date.parse(`${date}T00:00:00+05:00`);
  if (temporary) {
    const start = Date.parse(`${date}T${temporary.start}:00+05:00`);
    const end = Date.parse(`${date}T${temporary.end}:00+05:00`);
    ranges.push([start, end < start ? end + 86_400_000 : end]);
  }
  return <div>
    <p>{sourceLabel(schedule.source)}{temporary && ' · Temporary outage applied'}</p>
    <div className="availability" role="img" aria-label="15-minute availability grid, midnight to midnight">
      {Array.from({ length: 96 }, (_, index) => {
        const start = dayStart + index * 900_000;
        const blocked = ranges.some(([a, b]) => start < b && start + 900_000 > a);
        const state = blocked ? 'Outage' : schedule.source === 'missing' ? 'Unknown' : 'Available';
        return <span className={blocked ? 'blocked' : state === 'Unknown' ? 'unknown' : ''}
          key={index} title={`${time(start)} · ${state}`} />;
      })}
    </div>
    <div className="grid-labels"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div>
    <p className="muted">Outage windows · {ranges.length ? ranges.map(([a, b]) => `${time(a)}–${time(b)}`).join(', ') : 'None supplied'}</p>
  </div>;
}

export default function DailyPlanPage({ data, plan, toast }) {
  const { household } = data;
  const [taskDraft, setTaskDraft] = useState(null);
  const [window, setWindow] = useState({ start: '08:00', end: '09:00' });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const tasks = taskDraft?.rows ?? household.tasks;
  const names = new Map(household.tasks.map((row) => [row.id, row.name]));
  const edit = (rows) => setTaskDraft({ rows, revision: taskDraft?.revision ?? household.revision });

  async function save(event) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await data.save({ revision: taskDraft.revision, tasks: tasks.map((row) => ({
        ...row, duration_min: Number(row.duration_min), priority: Number(row.priority),
      })) });
      setTaskDraft(null);
      toast('Household tasks saved.');
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return <>
    <PageHeading title="Daily plan" subtitle="Find uninterrupted time for household tasks." />
    <Feedback error={error ?? plan.error} />
    <section className="panel">
      <h2>Power availability</h2>
      <div className="edit-row"><label>Plan date<input type="date" value={plan.date}
        onChange={(event) => { if (event.target.value) plan.setDate(event.target.value); }} /></label>
        <button className="button secondary" onClick={() => plan.setDate(karachiDate(1))}>Tomorrow</button>
        <button className="button secondary" onClick={() => plan.run()} disabled={plan.busy}>Recalculate</button></div>
      <Availability date={plan.date} schedule={plan.schedule} temporary={plan.temporary} />
      <form className="edit-row" onSubmit={(event) => { event.preventDefault(); plan.run(window); }}>
        <label>Simulated start<input required type="time" value={window.start}
          onChange={(event) => setWindow({ ...window, start: event.target.value })} /></label>
        <label>Simulated end<input required type="time" value={window.end}
          onChange={(event) => setWindow({ ...window, end: event.target.value })} /></label>
        <button className="button primary" disabled={plan.busy}>Simulate outage</button>
        {plan.temporary && <button type="button" className="button secondary" onClick={plan.undo}>Undo simulation</button>}
      </form>
      {plan.busy && <p role="status">Checking available slots…</p>}
      {plan.result && <ul className="plain-list">
        {plan.result.slots.map((slot) => <li key={slot.task_id}>
          {names.get(slot.task_id)} · {time(slot.start_at)}–{time(slot.end_at)}</li>)}
        {plan.result.moved.map((move) => <li key={`move-${move.task_id}`}>
          {names.get(move.task_id)} moved from {time(move.from.start_at)}–{time(move.from.end_at)}
          {move.to ? ` to ${time(move.to.start_at)}–${time(move.to.end_at)}` : ' to unplaced'}</li>)}
        {plan.result.unplaced.map((item) => <li key={item.task_id}>{names.get(item.task_id)} · {item.reason}</li>)}
        {plan.result.warnings.map((warning) => <li key={warning}>{warning}</li>)}
        {!household.tasks.length && <li>Add a household task to generate a schedule.</li>}
      </ul>}
    </section>
    <section className="panel">
      <h2>Household tasks</h2>
      <form onSubmit={save}>
        {tasks.map((row) => <fieldset className="row-card" key={row.id}>
          <legend>{row.name || 'New task'}</legend>
          <div className="form-grid">
            {[
              ['name', 'Task name', 'text'], ['duration_min', 'Duration (min)', 'number'],
              ['earliest', 'Earliest start', 'time'], ['preferred', 'Preferred start', 'time'],
              ['latest_finish', 'Latest finish (HH:mm)', 'text'], ['priority', 'Priority', 'number'],
            ].map(([key, label, type]) => <label key={key}>{label}<input required type={type}
              min={key === 'duration_min' ? 15 : undefined} step={type === 'time' ? 900 : key === 'duration_min' ? 15 : undefined}
              value={row[key]} onChange={(event) => edit(tasks.map((item) =>
                item.id === row.id ? { ...item, [key]: event.target.value } : item))} /></label>)}
          </div>
          <button type="button" className="button secondary"
            onClick={() => edit(tasks.filter((item) => item.id !== row.id))}>Remove task</button>
        </fieldset>)}
        <div className="actions">
          <button type="button" className="button secondary" onClick={() => edit([...tasks, newTask()])}>Add task</button>
          <button className="button primary" disabled={!taskDraft || busy}>Save tasks</button>
          {taskDraft && <button type="button" className="button secondary" onClick={() => setTaskDraft(null)}>Discard draft</button>}
        </div>
      </form>
    </section>
  </>;
}
