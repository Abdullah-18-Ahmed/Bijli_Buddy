import { Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';
import { Feedback, PageHeading } from '../components/AsyncState.jsx';
import { energy, money } from '../formatters.js';

const newRow = (preset) => ({ id: crypto.randomUUID(), name: preset?.name ?? '', watts: preset?.watts ?? '',
  quantity: 1, hours: '', min_hours: 0, protected: false });

export default function AppliancesPage({ data, toast }) {
  const { household, estimate } = data;
  const [draft, setDraft] = useState(null);
  const [preset, setPreset] = useState('');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const values = draft ?? household;
  const results = new Map((estimate?.items ?? []).map((row) => [row.id, row]));
  const change = (patch) => setDraft((previous) => ({ ...(previous ?? household), ...patch }));
  const changeRow = (id, key, value) => change({
    appliances: values.appliances.map((row) => row.id === id ? { ...row, [key]: value } : row),
  });

  async function submit(event) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const appliances = values.appliances.map((row) => ({
        ...row, watts: Number(row.watts), quantity: Number(row.quantity),
        hours: Number(row.hours), min_hours: Number(row.min_hours),
      }));
      await data.save({ revision: values.revision, appliances, rate: Number(values.rate),
        days: Number(values.days), budget: Number(values.budget) });
      setDraft(null);
      toast('Appliances and estimate settings saved.');
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }
  return <>
    <PageHeading title="Appliances" subtitle="Maintain appliance usage and monthly estimate assumptions." />
    <Feedback error={error} />
    <form onSubmit={submit}>
      <section className="panel">
        <h2>Estimate settings</h2>
        <div className="form-grid">
          {[['rate', 'Rate (Rs./kWh)', 'any', '0'], ['days', 'Month length (days)', '1', '1'],
            ['budget', 'Budget (Rs.)', 'any', '0']].map(([key, title, step, min]) =>
            <label key={key}>{title}<input type="number" required step={step} min={min}
              max={key === 'days' ? 31 : undefined} value={values[key]}
              onChange={(event) => change({ [key]: event.target.value })} /></label>)}
        </div>
        {estimate && <p>Saved estimate · {energy(estimate.monthly_units)} · {money(estimate.estimated_cost)}</p>}
      </section>
      <section className="panel">
        <h2>Household appliances</h2>
        <p>Use equivalent daily running hours for cycling appliances such as refrigerators.</p>
        <div className="edit-row">
          <label>Appliance preset<select value={preset} onChange={(event) => setPreset(event.target.value)}>
            <option value="">Custom appliance</option>
            {household.presets.map((row) => <option key={row.id} value={row.id}>{row.name} · {row.watts} W</option>)}
          </select></label>
          <button type="button" className="button secondary" onClick={() => change({
            appliances: [...values.appliances, newRow(household.presets.find((row) => row.id === preset))],
          })}><Plus size={17} /> Add appliance</button>
        </div>
        {!values.appliances.length && <p>No appliances saved. Add a preset or a custom appliance.</p>}
        {values.appliances.map((row, index) => <fieldset className="row-card" key={row.id}>
          <legend>{row.name || `Appliance ${index + 1}`}</legend>
          <div className="form-grid">
            <label>Name<input required maxLength={100} value={row.name}
              onChange={(event) => changeRow(row.id, 'name', event.target.value)} /></label>
            {[['watts', 'Operating watts', 0, undefined, 'any'], ['quantity', 'Quantity', 1, undefined, 1],
              ['hours', 'Hours per day', 0, 24, 'any'], ['min_hours', 'Minimum hours', 0, 24, 'any']]
              .map(([key, label, min, max, step]) => <label key={key}>{label}
                <input type="number" required min={min} max={max} step={step} value={row[key]}
                  onChange={(event) => changeRow(row.id, key, event.target.value)} /></label>)}
          </div>
          <div className="actions">
            <label className="check-label"><input type="checkbox" checked={row.protected}
              onChange={(event) => changeRow(row.id, 'protected', event.target.checked)} /> Protect usage</label>
            {results.has(row.id) && <span className="muted">Saved · {energy(results.get(row.id).units)} · {money(results.get(row.id).cost)}</span>}
            <button type="button" className="button secondary" aria-label={`Remove ${row.name || 'appliance'}`}
              onClick={() => change({ appliances: values.appliances.filter((item) => item.id !== row.id) })}>
              <Trash2 size={16} /> Remove</button>
          </div>
        </fieldset>)}
      </section>
      <div className="actions"><button className="button primary" disabled={!draft || busy}>Save appliances</button>
        {draft && <button type="button" className="button secondary" onClick={() => setDraft(null)}>Discard draft</button>}</div>
    </form>
  </>;
}
