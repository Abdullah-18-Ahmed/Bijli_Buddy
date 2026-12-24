import { CalendarDays, ChartNoAxesCombined, House, MessageSquare, Plug, ReceiptText, Waves, Zap } from 'lucide-react';

export const pages = [
  { key: 'overview', label: 'Overview', Icon: House },
  { key: 'outages', label: 'Outages', Icon: Waves },
  { key: 'appliances', label: 'Appliances', Icon: Plug },
  { key: 'savings', label: 'Savings & budget', Icon: ChartNoAxesCombined },
  { key: 'daily-plan', label: 'Daily plan', Icon: CalendarDays },
  { key: 'bill-review', label: 'Bill review', Icon: ReceiptText },
  { key: 'assistant', label: 'Assistant', Icon: MessageSquare },
];

export default function AppShell({ page, online, onRestore, children }) {
  return <div className="app-shell">
    <a className="skip-link" href="#main-content" onClick={(event) => {
      event.preventDefault();
      document.getElementById('main-content').focus();
    }}>Skip to content</a>
    <aside className="sidebar">
      <a href="#overview" className="brand">
        <span className="brand-icon"><Zap size={24} fill="currentColor" aria-hidden="true" /></span>
        <span>Bijli Buddy <small>AI</small></span>
      </a>
      <nav aria-label="Dashboard">
        {pages.map(({ key, label, Icon }) => <a key={key} href={`#${key}`}
          aria-current={page === key ? 'page' : undefined}><Icon size={19} aria-hidden="true" />{label}</a>)}
      </nav>
      <div className="sidebar-footer">
        <span className={online ? 'status-dot connected' : 'status-dot'} />
        {online ? 'Local backend connected' : 'Waiting for local backend'}
      </div>
    </aside>
    <main id="main-content" className="main-content" tabIndex={-1}>
      <div className="topbar">
        <span>Household dashboard</span>
        <button type="button" className="button secondary" onClick={onRestore} disabled={!online}>Restore demo</button>
      </div>
      {children}
    </main>
  </div>;
}
