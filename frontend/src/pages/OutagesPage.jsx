import { useEffect, useState } from 'react';
import { api } from '../api.js';
import { Feedback, Loading, PageHeading } from '../components/AsyncState.jsx';
import { karachiDate, sourceLabel, time } from '../formatters.js';
import { presentReminder, requestNotificationPermission } from '../hooks/useReminders.js';

function Timeline({ label, schedule }) {
  if (!schedule) return <Loading label={`Loading schedule for ${label.toLowerCase()}…`} />;
  const segments = schedule.windows.flatMap((row) => row.segments);
  return <article className="panel"><div className="panel-header"><h2>{label}</h2>
    <span className="tag">{sourceLabel(schedule.source)}</span></div>
    {segments.length ? <ul className="timeline">{segments.map((segment) =>
      <li key={segment.start_at}><span />{time(segment.start_at)}–{time(segment.end_at)}</li>)}</ul>
      : <p>{schedule.source === 'missing' ? 'No schedule supplied for this area.' : 'No outages specified for this day.'}</p>}
    {schedule.current && <p>{schedule.current.end_at ? `Current outage ends at ${time(schedule.current.end_at)}.`
      : 'The supplied schedule indicates continuous outage.'}</p>}
  </article>;
}

export default function OutagesPage({ data, toast }) {
  const { household, health } = data;
  const [read, setRead] = useState(null);
  const [windows, setWindows] = useState(null);
  const [revision, setRevision] = useState(household.revision);
  const [custom, setCustom] = useState('');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const base = health?.server_time ? Date.parse(health.server_time) : Date.now();
  const [attempt, retry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([api.outages(household.area, karachiDate(0, base), controller.signal),
      api.outages(household.area, karachiDate(1, base), controller.signal)])
      .then(([today, tomorrow]) => setRead({ area: household.area, today, tomorrow }))
      .catch((failure) => { if (failure.name !== 'AbortError') setError(failure); });
    return () => controller.abort();
  }, [household.area, household.revision, base, attempt]);

  async function run(operation, success) {
    setBusy(true);
    setError(null);
    try {
      await operation();
      if (success) toast(success);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }
  const current = read?.area === household.area ? read : null;
  const savedWindows = current?.today.windows.map(({ start, end }) => ({ start, end })) ?? [];
  const rows = windows ?? savedWindows;
  function edit(next) {
    if (windows === null) setRevision(household.revision);
    setWindows(next);
  }
  const settings = household.reminder_settings;
  const saveReminders = (newSettings) => run(async () => {
    await api.reminders(newSettings);
    await data.refresh();
  }, 'Reminder settings saved.');

  return <>
    <PageHeading title="Outages" subtitle="Review the supplied schedule for your area and set reminders." />
    <Feedback error={error} retry={() => retry((value) => value + 1)} />
    <section className="panel">
      <div className="form-grid">
        <label>Selected area<select value={household.area} disabled={busy} onChange={(event) => {
          const area = event.target.value;
          run(async () => { await data.save({ area }); setWindows(null); }, 'Area updated.');
        }}>{household.areas.map((area) => <option key={area}>{area}</option>)}</select></label>
        <form className="inline-form" onSubmit={(event) => {
          event.preventDefault();
          run(async () => { await data.save({ area: custom }); setCustom(''); setWindows(null); }, 'Area added.');
        }}>
          <label>Custom area<input required maxLength={100} value={custom}
            onChange={(event) => setCustom(event.target.value)} /></label>
          <button className="button secondary" disabled={busy}>Add area</button>
        </form>
      </div>
    </section>
    <div className="two-columns"><Timeline label="Today" schedule={current?.today} />
      <Timeline label="Tomorrow" schedule={current?.tomorrow} /></div>
    <section className="panel">
      <h2>Repeating outage windows</h2>
      <form onSubmit={(event) => {
        event.preventDefault();
        run(async () => {
          await api.saveOutages(household.area, { revision: windows === null ? household.revision : revision, windows: rows });
          setWindows(null);
          await data.refresh();
        }, 'Outage schedule saved.');
      }}>
        {rows.length === 0 && <p>Saving an empty list confirms that no outages are specified.</p>}
        {rows.map((row, index) => <div className="edit-row" key={index}>
          <label>Start<input type="time" required value={row.start}
            onChange={(event) => edit(rows.map((item, at) => at === index ? { ...item, start: event.target.value } : item))} /></label>
          <label>End<input type="time" required value={row.end}
            onChange={(event) => edit(rows.map((item, at) => at === index ? { ...item, end: event.target.value } : item))} /></label>
          <button className="button secondary" type="button" onClick={() => edit(rows.filter((_, at) => at !== index))}>Remove</button>
        </div>)}
        <div className="actions">
          <button className="button secondary" type="button" disabled={!current || busy}
            onClick={() => edit([...rows, { start: '', end: '' }])}>Add window</button>
          <button className="button primary" disabled={!current || busy}>Save schedule</button>
          {windows !== null && <button type="button" className="button secondary" onClick={() => setWindows(null)}>Discard draft</button>}
        </div>
      </form>
    </section>
    <section className="panel">
      <h2>Outage reminders</h2>
      <p>Keep this app open and the local backend running to receive an alert. Browser permission is optional.</p>
      <div className="edit-row">
        <label className="check-label"><input type="checkbox" disabled={busy} checked={settings.enabled}
          onChange={(event) => {
            if (event.target.checked) requestNotificationPermission();
            saveReminders({ ...settings, enabled: event.target.checked });
          }} /> Enable reminders</label>
        <label>Lead time<select disabled={busy} value={settings.lead_min}
          onChange={(event) => saveReminders({ ...settings, lead_min: Number(event.target.value) })}>
          {[5, 15, 30].map((lead) => <option key={lead} value={lead}>{lead} minutes</option>)}</select></label>
        <button className="button secondary" onClick={() => presentReminder('Test reminder received.', toast, 'bijli-test')}>
          Test reminder</button>
      </div>
    </section>
  </>;
}
