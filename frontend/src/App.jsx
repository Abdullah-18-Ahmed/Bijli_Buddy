import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from './api.js';
import AppShell, { pages } from './components/AppShell.jsx';
import { Feedback, Loading, PageHeading } from './components/AsyncState.jsx';
import ConfirmDialog from './components/ConfirmDialog.jsx';
import ToastRegion from './components/ToastRegion.jsx';
import useDailyPlan from './hooks/useDailyPlan.js';
import useHousehold from './hooks/useHousehold.js';
import useReminders from './hooks/useReminders.js';
import AppliancesPage from './pages/AppliancesPage.jsx';
import AssistantPage from './pages/AssistantPage.jsx';
import BillReviewPage from './pages/BillReviewPage.jsx';
import DailyPlanPage from './pages/DailyPlanPage.jsx';
import OutagesPage from './pages/OutagesPage.jsx';
import OverviewPage from './pages/OverviewPage.jsx';
import SavingsPage from './pages/SavingsPage.jsx';

const views = {
  overview: OverviewPage,
  outages: OutagesPage,
  appliances: AppliancesPage,
  savings: SavingsPage,
  'daily-plan': DailyPlanPage,
  'bill-review': BillReviewPage,
  assistant: AssistantPage,
};

function currentPage() {
  const page = window.location.hash.slice(1);
  return Object.hasOwn(views, page) ? page : 'overview';
}

export default function App() {
  const [page, setPage] = useState(currentPage);
  const [toastMessage, setToast] = useState('');
  const [log, setLog] = useState([]);
  const [restoreOpen, setRestoreOpen] = useState(false);
  const [restoreBusy, setRestoreBusy] = useState(false);
  const [restoreError, setRestoreError] = useState(null);
  const toastTimer = useRef();
  const data = useHousehold();
  const plan = useDailyPlan(data.household, page === 'daily-plan');

  const toast = useCallback((message) => {
    clearTimeout(toastTimer.current);
    setToast(message);
    toastTimer.current = setTimeout(() => setToast(''), 6500);
  }, []);

  useReminders(data.household, toast);
  useEffect(() => {
    const change = () => {
      setPage(currentPage());
      requestAnimationFrame(() => {
        document.querySelector('main h1')?.focus({ preventScroll: true });
        window.scrollTo(0, 0);
      });
    };
    window.addEventListener('hashchange', change);
    return () => window.removeEventListener('hashchange', change);
  }, []);
  useEffect(() => () => clearTimeout(toastTimer.current), []);

  async function restore() {
    setRestoreBusy(true);
    setRestoreError(null);
    try {
      await api.reset();
      setRestoreOpen(false);
      await data.refresh();
      toast('Demo household restored. Confirmed bills were kept.');
    } catch (error) {
      setRestoreError(error);
    } finally {
      setRestoreBusy(false);
    }
  }

  const View = views[page];
  return <AppShell page={page} online={Boolean(data.health?.db_ready) && !data.error}
    onRestore={() => { setRestoreOpen(true); setRestoreError(null); }}>
    <Feedback error={data.error} retry={data.refresh} />
    {data.household ? <View data={data} toast={toast} plan={plan} log={log} setLog={setLog} /> : <>
      <PageHeading title={pages.find((item) => item.key === page).label}
        subtitle="Connect to the local backend to load this household." />
      {data.loading && <Loading />}
    </>}
    <ToastRegion toast={toastMessage} dismiss={() => setToast('')} />
    <ConfirmDialog open={restoreOpen} title="Restore demo household?"
      onCancel={() => setRestoreOpen(false)} onConfirm={restore} confirmLabel="Restore household" busy={restoreBusy}>
      <p>This replaces appliance usage, estimate settings, areas, outage windows and tasks with the demo defaults.
        Reminders will be turned off. Confirmed bills stay in history.</p>
      <Feedback error={restoreError} />
    </ConfirmDialog>
  </AppShell>;
}
