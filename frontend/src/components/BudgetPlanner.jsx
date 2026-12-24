import { useState } from 'react';
import ConfirmDialog from './ConfirmDialog.jsx';
import { Feedback } from './AsyncState.jsx';
import { money } from '../formatters.js';

export default function BudgetPlanner({ household, proposal, target, action, save, onCancel, onApplied, regenerate }) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const stale = household.revision !== proposal.revision;
  const names = new Map(household.appliances.map((row) => [row.id, row.name]));

  async function apply() {
    const changes = new Map(proposal.changes.map((row) => [row.id, row.proposed_hours]));
    const payload = action?.payload ?? { budget: target, appliances: household.appliances.map((row) =>
      changes.has(row.id) ? { ...row, hours: changes.get(row.id) } : row) };
    setBusy(true);
    setError(null);
    try {
      await save({ ...payload, revision: proposal.revision }, 'budget-apply');
      setConfirming(false);
      onApplied();
    } catch (failure) {
      setConfirming(false);
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return <div className="proposal">
    <Feedback error={error} />
    <span className="tag">{proposal.feasible ? 'Feasible estimate' : 'Target not achievable with current limits'}</span>
    <dl className="list-rows">
      <div><dt>Current estimate</dt><dd>{money(proposal.original_cost)}</dd></div>
      <div><dt>Proposed estimate</dt><dd>{money(proposal.proposed_cost)}</dd></div>
      <div><dt>Minimum attainable</dt><dd>{money(proposal.minimum_cost)}</dd></div>
      {!proposal.feasible && <div><dt>Remaining shortfall</dt><dd>{money(proposal.shortfall)}</dd></div>}
    </dl>
    {proposal.changes.length ? <ul className="plain-list">{proposal.changes.map((row) => <li key={row.id}>
      {names.get(row.id) ?? row.id} · {row.original_hours} → {row.proposed_hours} h/day</li>)}</ul>
      : <p>No usage changes are proposed.</p>}
    <p className="muted">This estimate reduces the highest-cost adjustable usage first and keeps protected appliances fixed.</p>
    {stale && <p role="status">Saved settings changed. Generate a fresh proposal before applying.</p>}
    <div className="actions">
      <button className="button primary" disabled={stale || busy} onClick={() => setConfirming(true)}>Apply</button>
      <button className="button secondary" onClick={onCancel}>Cancel</button>
      {stale && regenerate && <button className="button secondary" onClick={regenerate}>Regenerate</button>}
    </div>
    <ConfirmDialog open={confirming} title="Apply budget proposal?" onCancel={() => setConfirming(false)}
      onConfirm={apply} busy={busy} confirmLabel="Apply proposal">
      <p>Save the reviewed daily hours and the target budget of {money(action?.payload.budget ?? target)}.</p>
    </ConfirmDialog>
  </div>;
}
