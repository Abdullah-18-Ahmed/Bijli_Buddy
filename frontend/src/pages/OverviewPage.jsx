import { ArrowRight, CalendarClock, CircleDollarSign, Coins, Zap } from 'lucide-react';
import { lazy, Suspense, useEffect, useState } from 'react';
import { Loading, PageHeading } from '../components/AsyncState.jsx';
import { energy, money, sourceLabel, time } from '../formatters.js';

const CostBreakdown = lazy(() => import('../components/CostBreakdown.jsx'));

export default function OverviewPage({ data }) {
  const { household, health, estimate, savings, outage, clockSample } = data;
  const [tick, setTick] = useState(Date.now);
  const [elapsedOutage, setElapsedOutage] = useState(null);
  const next = outage?.next?.start_at;
  const boundary = outage?.current?.end_at ?? next;
  useEffect(() => {
    const timer = setInterval(() => setTick(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const clock = health ? Date.parse(health.server_time) + Math.max(0, tick - clockSample) : tick;
  const countdown = next ? Math.max(0, Math.ceil((Date.parse(next) - clock) / 60_000)) : null;
  useEffect(() => {
    if (boundary && clock >= Date.parse(boundary) && elapsedOutage !== boundary) {
      setElapsedOutage(boundary);
      data.refresh();
    }
  }, [boundary, clock, elapsedOutage, data]);
  if (!household || !estimate) return <PageHeading title="Overview" subtitle="Your household energy and outage summary." />;
  const gap = estimate.estimated_cost - household.budget;
  const saving = savings?.[0];
  const topName = household.appliances.find((row) => row.id === saving?.id)?.name;
  return <>
    <PageHeading title="Overview" subtitle={`${household.area} · Karachi local time`} />
    {data.resultRevision !== household.revision && <p className="assumption" role="status">
      Schedule and estimate cards show the last verified results while the saved changes are refreshed.
    </p>}
    <section className="outage-banner">
      <div className="outage-symbol"><CalendarClock size={27} aria-hidden="true" /></div>
      <div><p className="outage-caption">{sourceLabel(outage?.source)}</p><h2>
        {outage?.current ? outage.current.end_at ? `Outage in progress until ${time(outage.current.end_at)}`
          : 'Continuous outage in the supplied schedule' : next ? `Next outage at ${time(next)}`
          : outage?.source === 'missing' ? 'Outage times unknown' : 'No upcoming outage'}
      </h2>{countdown !== null && !outage?.current && <p>{Math.floor(countdown / 60)}h {countdown % 60}m until start</p>}</div>
      <a href="#outages" className="button primary">View schedule <ArrowRight size={17} /></a>
    </section>
    <div className="metric-grid">
      <article className="panel metric"><Zap /><p>Estimated energy cost</p><strong>{money(estimate.estimated_cost)}</strong>
        <span>{energy(estimate.monthly_units)} · {household.days} days</span><a href="#appliances">Edit appliances</a></article>
      <article className="panel metric"><CircleDollarSign /><p>Monthly budget</p><strong>{money(household.budget)}</strong>
        <span>{gap === 0 ? 'On budget' : `${money(Math.abs(gap))} ${gap > 0 ? 'over' : 'under'} budget`}</span><a href="#savings">Review budget</a></article>
      <article className="panel metric"><Coins /><p>Top potential saving</p><strong>{saving ? money(saving.money_saved) : '—'}</strong>
        <span>{saving ? `${topName} · reduce by ${saving.hours_cut} h/day` : 'No adjustable usage found'}</span><a href="#savings">Review savings</a></article>
    </div>
    <p className="assumption">Flat-rate energy estimate at {money(household.rate)}/kWh. Taxes, fixed fees, slabs and adjustments are excluded.</p>
    <div className="dashboard-columns">
      <Suspense fallback={<Loading label="Loading cost breakdown…" />}>
        <CostBreakdown estimate={estimate} appliances={household.appliances} />
      </Suspense>
      <section className="panel">
        <h2>Household services</h2>
        <dl className="list-rows">
          <div><dt>AI assistant</dt><dd>{health?.ai_configured ? 'Configured' : 'Local mode'}</dd></div>
          <div><dt>Bill photo analysis</dt><dd>{health?.vision_configured ? 'Configured' : 'Manual entry available'}</dd></div>
          <div><dt>Outage reminders</dt><dd>{household.reminder_settings.enabled ? 'Enabled' : 'Off'}</dd></div>
        </dl>
        <div className="shortcut-list"><a href="#daily-plan">Open daily plan <ArrowRight size={16} /></a>
          <a href="#bill-review">Review a bill <ArrowRight size={16} /></a>
          <a href="#assistant">Ask Bijli Buddy <ArrowRight size={16} /></a></div>
      </section>
    </div>
  </>;
}
