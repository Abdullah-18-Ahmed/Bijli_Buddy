import { useEffect, useState } from 'react';
import { api } from '../api.js';
import { Feedback, PageHeading } from '../components/AsyncState.jsx';
import BudgetPlanner from '../components/BudgetPlanner.jsx';
import { energy, money } from '../formatters.js';

function WhatIf({ household }) {
  const [hours, setHours] = useState({});
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState(null);
  const hasOverrides = Object.keys(hours).length > 0;
  useEffect(() => {
    if (!hasOverrides) return;
    const controller = new AbortController();
    const timer = setTimeout(() => {
      api.simulate(hours, controller.signal)
        .then((value) => setPreview({ hours, value })).catch((failure) => { if (failure.name !== 'AbortError') setError(failure); });
    }, 250);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [hours, hasOverrides]);

  function adjust(row, value) {
    setError(null);
    setHours((current) => {
      const next = { ...current };
      if (value === row.hours) delete next[row.id];
      else next[row.id] = value;
      return next;
    });
  }

  return <section className="panel">
    <h2>What-if simulator</h2>
    <p>Preview runtime changes without saving them.</p>
    <Feedback error={error} />
    {household.appliances.map((row) => <label key={row.id} className="slider-row">
      <span>{row.name} · {hours[row.id] ?? row.hours} h/day</span>
      <input type="range" min={row.min_hours} max={24} step="any" value={hours[row.id] ?? row.hours}
        onChange={(event) => adjust(row, Math.max(row.min_hours, Math.round(Number(event.target.value) * 100) / 100))} />
    </label>)}
    {hasOverrides && preview?.hours === hours && <dl className="list-rows">
      <div><dt>Before</dt><dd>{money(preview.value.before.estimated_cost)}</dd></div>
      <div><dt>After</dt><dd>{money(preview.value.after.estimated_cost)}</dd></div>
      <div><dt>Change</dt><dd>{preview.value.delta_cost < 0 ? '−' : preview.value.delta_cost > 0 ? '+' : ''}{money(Math.abs(preview.value.delta_cost))}</dd></div>
    </dl>}
    {hasOverrides && preview?.hours !== hours && !error && <p role="status">Calculating preview…</p>}
    <button className="button secondary" disabled={!hasOverrides}
      onClick={() => { setHours({}); setPreview(null); setError(null); }}>Reset preview</button>
  </section>;
}

export default function SavingsPage({ data, toast }) {
  const { household, savings } = data;
  const [target, setTarget] = useState(String(household.budget));
  const [proposal, setProposal] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const names = new Map(household.appliances.map((row) => [row.id, row.name]));

  async function propose(event) {
    event?.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const amount = Number(target);
      const result = await api.budget(amount);
      setProposal({ amount, result });
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }
  return <>
    <PageHeading title="Savings & budget" subtitle="Find practical runtime reductions and review their estimated impact." />
    <section className="panel">
      <h2>Ranked recommendations</h2>
      {!savings?.length && <p>No appliances have adjustable usage to reduce.</p>}
      <ol className="ranked-list">{(savings ?? []).map((row) => <li key={row.id}>
        <div><strong>{names.get(row.id) ?? row.id}</strong><p>Reduce by {row.hours_cut} h/day · {energy(row.units_saved)}</p></div>
        <strong>{money(row.money_saved)}</strong>
      </li>)}</ol>
    </section>
    <div className="two-columns">
      <section className="panel">
        <h2>Reverse budget planner</h2>
        <form className="edit-row" onSubmit={propose}>
          <label>Target budget (Rs.)<input required type="number" min="0" step="any" value={target}
            onChange={(event) => setTarget(event.target.value)} /></label>
          <button className="button primary" disabled={busy}>{busy ? 'Calculating…' : 'Preview changes'}</button>
        </form>
        <Feedback error={error} />
        {proposal && <BudgetPlanner key={`${proposal.amount}-${proposal.result.revision}`} household={household}
          target={proposal.amount} proposal={proposal.result} save={data.save} regenerate={propose}
          onCancel={() => setProposal(null)} onApplied={() => { setProposal(null); toast('Budget proposal applied.'); }} />}
      </section>
      <WhatIf key={household.revision} household={household} />
    </div>
  </>;
}
