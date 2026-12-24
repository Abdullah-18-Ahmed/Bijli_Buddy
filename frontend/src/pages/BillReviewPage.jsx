import { Camera, Clipboard, Upload } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { api } from '../api.js';
import { Feedback, Loading, PageHeading } from '../components/AsyncState.jsx';
import { energy, money, number } from '../formatters.js';

const fields = { period: 'Billing period', units: 'Units (kWh)', total: 'Actual bill total (Rs.)',
  energy_charge: 'Energy charge (Rs.)', taxes: 'Taxes (Rs.)', adjustments: 'Adjustments (Rs.)' };
const notes = ['Energy charge unreadable', 'Taxes unreadable', 'Adjustment reviewed'];
const billAmount = (field, value) => value === null ? 'Not recorded' : field === 'units' ? energy(value) : money(value);

export default function BillReviewPage({ data, toast }) {
  const [history, setHistory] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [draft, setDraft] = useState({});
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [consent, setConsent] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [inquiry, setInquiry] = useState('');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState('');
  const saveKey = useRef(null);
  const [refresh, setRefresh] = useState(0);
  const photoOperation = useRef();

  useEffect(() => {
    const controller = new AbortController();
    api.bills(controller.signal).then(setHistory).catch((failure) => {
      if (failure.name !== 'AbortError') setError(failure);
    });
    return () => controller.abort();
  }, [refresh]);
  useEffect(() => {
    if (!file) { setPreview(null); return; }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  useEffect(() => () => photoOperation.current?.abort(), []);

  const selected = history?.find((row) => row.id === selectedId) ?? history?.[0];

  function change(name, value) {
    saveKey.current = null;
    setDraft((previous) => ({ ...previous, [name]: value }));
  }

  async function analyze() {
    if (!file || !consent) return;
    const controller = new AbortController();
    photoOperation.current?.abort();
    photoOperation.current = controller;
    const body = new FormData();
    body.append('file', file);
    body.append('consent', 'true');
    setBusy('analyze');
    setError(null);
    try {
      const result = await api.analyzeBill(body, controller.signal);
      if (controller.signal.aborted) return;
      setAnalysis(result);
      if (result.mode === 'vision') {
        setDraft((previous) => ({ ...previous,
          ...Object.fromEntries(Object.entries(result.fields).map(([key, value]) => [key, value ?? ''])) }));
        saveKey.current = null;
      }
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure);
    } finally {
      if (!controller.signal.aborted) setBusy('');
    }
  }

  async function save(event) {
    event.preventDefault();
    setBusy('save');
    setError(null);
    const body = { period: draft.period, units: Number(draft.units), total: Number(draft.total) };
    for (const key of ['energy_charge', 'taxes', 'adjustments']) {
      if (draft[key] !== '' && draft[key] != null) body[key] = Number(draft[key]);
    }
    if (draft.notes) body.notes = draft.notes;
    saveKey.current ??= crypto.randomUUID();
    try {
      const result = await api.saveBill(body, saveKey.current);
      const row = { ...result.bill, comparison: result.comparison };
      setHistory((old) => [row, ...(old ?? []).filter((item) => item.id !== row.id)]
        .sort((a, b) => b.period.localeCompare(a.period)));
      setSelectedId(row.id);
      setDraft({});
      setAnalysis(null);
      setFile(null);
      setConsent(false);
      setInquiry('');
      saveKey.current = null;
      toast('Reviewed bill saved.');
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy('');
    }
  }

  function prepareInquiry() {
    const lines = [`Please review my electricity bill for ${selected.period}.`,
      `The confirmed bill lists ${energy(selected.units)} and a total of ${money(selected.total)}.`];
    if (selected.energy_charge !== null) lines.push(`The energy charge is ${money(selected.energy_charge)}.`);
    if (selected.taxes !== null) lines.push(`Taxes recorded on the bill are ${money(selected.taxes)}.`);
    if (selected.adjustments !== null) lines.push(`The confirmed adjustment is ${money(selected.adjustments)}.`);
    lines.push('Could you clarify the breakdown and confirm whether these charges are correct?');
    setInquiry(lines.join('\n'));
  }

  return <>
    <PageHeading title="Bill review" subtitle="Review a bill photo or enter the amounts manually, then compare confirmed periods." />
    <Feedback error={error} retry={history === null ? () => setRefresh((value) => value + 1) : undefined} />
    <div className="two-columns">
      <section className="panel">
        <h2><Camera size={19} /> Bill photo</h2>
        <p>JPEG, PNG, or WebP up to 5 MiB. Crop addresses and account numbers before selecting an image.</p>
        <label>Choose bill photo<input aria-label="Choose bill photo" type="file" accept="image/jpeg,image/png,image/webp" disabled={!!busy}
          onChange={(event) => { setFile(event.target.files[0] ?? null); setConsent(false); setAnalysis(null); }} /></label>
        {preview && <img className="bill-preview" src={preview} alt="Selected electricity bill preview" />}
        <label className="check-label"><input type="checkbox" checked={consent} disabled={!file || !!busy}
          onChange={(event) => setConsent(event.target.checked)} /> I agree to send this photo to OpenAI. Usage may incur charges.</label>
        <button className="button secondary" disabled={!file || !consent || !!busy} onClick={analyze}>
          <Upload size={17} /> {busy === 'analyze' ? 'Reading photo…' : 'Analyze photo'}</button>
        {analysis && <p role="status">{analysis.explanation}
          {analysis.mode === 'vision' && analysis.missing_fields.length > 0 &&
            ` Missing fields: ${analysis.missing_fields.map((key) => fields[key]).join(', ')}.`}</p>}
      </section>
      <section className="panel">
        <h2>Reviewed bill values</h2>
        {data.estimate && <p>Modeled energy estimate · {money(data.estimate.estimated_cost)}</p>}
        <form onSubmit={save}>
          <div className="form-grid">
            {Object.entries(fields).map(([key, label]) => <label key={key}>{label}
              <input type={key === 'period' ? 'month' : 'number'} step={key === 'period' ? undefined : 'any'}
                min={key === 'units' ? 0 : undefined} required={['period', 'units', 'total'].includes(key)}
                value={draft[key] ?? ''} onChange={(event) => change(key, event.target.value)} /></label>)}
            <label>Reviewed note<select value={draft.notes ?? ''} onChange={(event) => change('notes', event.target.value)}>
              <option value="">No note</option>{notes.map((note) => <option key={note}>{note}</option>)}
            </select></label>
          </div>
          <button className="button primary" disabled={!!busy}>{busy === 'save' ? 'Saving…' : 'Save reviewed bill'}</button>
        </form>
      </section>
    </div>
    <section className="panel">
      <h2>Confirmed bill history</h2>
      {history === null && !error && <Loading label="Loading confirmed bills…" />}
      {history?.length === 0 && <p>Confirmed bills will appear here after you save them.</p>}
      {selected && <>
        <label>Billing period<select value={selected.id} onChange={(event) => {
          setSelectedId(event.target.value); setInquiry('');
        }}>{history.map((row) => <option key={row.id} value={row.id}>{row.period} · {money(row.total)}</option>)}</select></label>
        <dl className="list-rows">
          {Object.keys(fields).filter((name) => name !== 'period').map((name) =>
            <div key={name}><dt>{fields[name]}</dt><dd>{billAmount(name, selected[name])}</dd></div>)}
        </dl>
        {selected.comparison ? <><h3>Compared with {selected.comparison.previous_period}</h3>
          <dl className="list-rows">{selected.comparison.metrics.map((metric) => <div key={metric.field}>
            <dt>{fields[metric.field]}</dt><dd>{metric.difference === null ? 'No comparable value'
              : `${billAmount(metric.field, metric.difference)}${metric.percent_change === null ? '' : ` (${number(metric.percent_change)}%)`}`}</dd>
          </div>)}</dl></> : <p>No earlier confirmed period to compare.</p>}
        <button className="button secondary" onClick={prepareInquiry}>Draft a discrepancy inquiry</button>
        {inquiry && <div className="inquiry"><label>Copyable inquiry<textarea readOnly rows={5} value={inquiry} /></label>
          <button className="button secondary" onClick={async () => {
            try { await navigator.clipboard.writeText(inquiry); toast('Inquiry copied.'); }
            catch { toast('Select and copy the inquiry text manually.'); }
          }}><Clipboard size={16} /> Copy inquiry</button></div>}
      </>}
    </section>
  </>;
}
