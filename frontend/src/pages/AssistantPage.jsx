import { MessageCircle, Send } from 'lucide-react';
import { useState } from 'react';
import { api } from '../api.js';
import AgentActivity from '../components/AgentActivity.jsx';
import { Feedback, PageHeading } from '../components/AsyncState.jsx';
import BudgetPlanner from '../components/BudgetPlanner.jsx';
import ConfirmDialog from '../components/ConfirmDialog.jsx';
import { energy, money, sourceLabel, time } from '../formatters.js';
import { requestNotificationPermission } from '../hooks/useReminders.js';

const prompts = {
  en: ['What is my estimated bill?', 'When is the next outage?', 'Budget 9000. Schedule laundry tomorrow.'],
  ur: ['میرے بل کا تخمینہ کیا ہے؟', 'اگلی بندش کب ہے؟', 'بجٹ 9000'],
  roman_ur: ['Mera budget 9000 hai. Kal laundry kab karun?', 'Bijli kab band hogi?', 'Bachat kaise karun?'],
};

function AssistantCard({ card, household }) {
  const data = card.data;
  const names = new Map(household.appliances.map((row) => [row.id, row.name]));
  switch (card.type) {
    case 'estimate':
      return <p>{money(data.estimated_cost)} · {energy(data.monthly_units)} · Flat energy-only estimate</p>;
    case 'savings':
      return <ul className="plain-list">{data.map((row) => <li key={row.id}>
        {names.get(row.id)} · {money(row.money_saved)} · {energy(row.units_saved)}</li>)}</ul>;
    case 'schedule':
      return <div><ul className="plain-list">{data.slots.map((slot) => <li key={slot.task_id}>
        {household.tasks.find((row) => row.id === slot.task_id)?.name} · <bdi dir="ltr">{time(slot.start_at)}–{time(slot.end_at)}</bdi>
      </li>)}{data.unplaced.map((row) => <li key={row.task_id}>{row.reason}</li>)}</ul><a href="#daily-plan">Open daily plan</a></div>;
    case 'outage':
      return <p>{sourceLabel(data.source)}{data.next && <> · Next outage <bdi dir="ltr">{time(data.next.start_at)}</bdi></>} · <a href="#outages">Open outages</a></p>;
    case 'simulation':
      return <p>{money(data.before.estimated_cost)} → {money(data.after.estimated_cost)}</p>;
    case 'bill_comparison': {
      const total = data.metrics.find((metric) => metric.field === 'total');
      return <p>Previous period {data.previous_period} · {total?.difference == null ? 'No total comparison'
        : `Change ${money(total.difference)}`} · <a href="#bill-review">Review bills</a></p>;
    }
    case 'quick_action':
      return <a className="button secondary" href={data.target}>{data.label}</a>;
    default:
      return null;
  }
}

export default function AssistantPage({ data, log, setLog, toast }) {
  const [text, setText] = useState('');
  const [language, setLanguage] = useState(data.household.language);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [approval, setApproval] = useState(null);
  const [applying, setApplying] = useState(false);
  const [dismissed, setDismissed] = useState(new Set());

  async function send(message = text) {
    if (busy || !message.trim()) return;
    const id = crypto.randomUUID();
    const recent = log.flatMap(({ question, response }) => [
      { role: 'user', content: question.slice(0, 2000) },
      ...(response ? [{ role: 'assistant', content: response.answer.slice(0, 2000) }] : []),
    ]).slice(-6);
    setBusy(true);
    setError(null);
    setText('');
    setLog((previous) => [...previous, { id, question: message, language }]);
    try {
      const response = await api.chat({ message, language, recent_messages: recent });
      setLog((previous) => previous.map((item) => item.id === id ? { ...item, response } : item));
    } catch (failure) {
      setError(failure);
      setText(message);
    } finally {
      setBusy(false);
    }
  }

  async function applyReminder() {
    const { action, key } = approval;
    if (action.payload.enabled) requestNotificationPermission();
    setApplying(true);
    setError(null);
    try {
      await api.reminders(action.payload, action.revision);
      setDismissed((old) => new Set(old).add(key));
      await data.refresh();
      toast('Reminder proposal applied.');
    } catch (failure) {
      setError(failure);
      if (failure.status === 409) await data.refresh();
    } finally {
      setApplying(false);
      setApproval(null);
    }
  }

  return <>
    <PageHeading title="Assistant" subtitle="Ask about your household’s outages, energy use, savings or plans." />
    <Feedback error={error} />
    <section className="panel assistant-panel">
      <div className="panel-header"><h2><MessageCircle size={20} /> Conversation</h2>
        <label>Response language<select value={language} onChange={async (event) => {
          const next = event.target.value;
          setLanguage(next);
          try { await data.save({ language: next }); } catch (failure) { setError(failure); }
        }}><option value="en">English</option><option value="ur">Urdu</option><option value="roman_ur">Roman Urdu</option></select></label>
      </div>
      <div className="prompt-list" dir={language === 'ur' ? 'rtl' : 'ltr'}>
        {prompts[language].map((prompt) => <button className="button secondary" key={prompt} disabled={busy}
          onClick={() => send(prompt)}>{prompt}</button>)}
      </div>
      <div role="log" aria-live="polite">
        {log.map(({ id, question, response, language: script }) => {
          const direction = script === 'ur' ? 'rtl' : 'ltr';
          const budgetAction = response?.actions.find((row) => row.type === 'apply_budget');
          const budgetCard = response?.cards.find((row) => row.type === 'budget');
          const reminderAction = response?.actions.find((row) => row.type === 'set_reminders');
          return <article className="message" key={id} dir={direction} lang={script === 'ur' ? 'ur' : 'en'}>
            <p className="question">{question}</p>
            {response && <>
              <span className="tag">{response.mode === 'local' ? 'Local mode' : 'AI assisted'}</span>
              <p>{response.answer}</p>
              {response.warnings.map((warning, index) => <p className="muted" key={index}>{warning}</p>)}
              <div className="card-results">{response.cards.filter((row) => row.type !== 'budget')
                .map((card, index) => <AssistantCard key={index} card={card} household={data.household} />)}</div>
              {budgetCard && budgetAction && !dismissed.has(`${id}-budget`) && <BudgetPlanner
                household={data.household} proposal={budgetCard.data} action={budgetAction} save={data.save}
                onCancel={() => setDismissed((old) => new Set(old).add(`${id}-budget`))}
                onApplied={() => { setDismissed((old) => new Set(old).add(`${id}-budget`)); toast('Budget proposal applied.'); }} />}
              {reminderAction && !dismissed.has(`${id}-reminder`) && <button className="button secondary"
                disabled={reminderAction.revision !== data.household.revision}
                onClick={() => setApproval({ action: reminderAction, key: `${id}-reminder` })}>Review reminder proposal</button>}
              <AgentActivity trace={response.trace} />
            </>}
          </article>;
        })}
      </div>
      <form className="edit-row" onSubmit={(event) => { event.preventDefault(); send(); }}>
        <label className="grow">Your question<input required maxLength={2000} dir="auto" value={text}
          onChange={(event) => setText(event.target.value)} /></label>
        <button className="button primary" disabled={busy || !text.trim()}><Send size={17} />
          {busy ? 'Checking…' : 'Send'}</button>
      </form>
    </section>
    <ConfirmDialog open={approval !== null} title="Apply reminder settings?"
      onCancel={() => setApproval(null)} onConfirm={applyReminder} confirmLabel="Apply settings" busy={applying}>
      <p>{approval?.action.payload.enabled
        ? `Enable reminders ${approval.action.payload.lead_min} minutes before an outage.`
        : 'Turn off outage reminders.'}</p>
    </ConfirmDialog>
  </>;
}
