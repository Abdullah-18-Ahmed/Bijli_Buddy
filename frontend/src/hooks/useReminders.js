import { useEffect } from 'react';
import { api } from '../api.js';

const ledgerKey = 'bijli-buddy.reminder-events';
const memory = new Map();

function markSeen(id, expiration) {
  const now = Date.now();
  for (const [key, expires] of memory) if (expires <= now) memory.delete(key);
  if (memory.has(id)) return false;
  try {
    const ledger = JSON.parse(localStorage.getItem(ledgerKey) || '{}');
    for (const key of Object.keys(ledger)) if (ledger[key] <= now) delete ledger[key];
    if (Object.hasOwn(ledger, id)) return false;
    ledger[id] = expiration;
    localStorage.setItem(ledgerKey, JSON.stringify(ledger));
  } catch {
    // Some browsers restrict local storage. Keep deduplication in the active tab.
  }
  memory.set(id, expiration);
  return true;
}

export function requestNotificationPermission() {
  if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission().catch(() => {});
  }
}

export function presentReminder(message, toast, tag) {
  toast(message);
  if ('Notification' in window && Notification.permission === 'granted') {
    try {
      new Notification('Bijli Buddy', { body: message, tag });
    } catch {
      // The in-app toast remains available on browsers without this constructor.
    }
  }
}

export default function useReminders(household, toast) {
  const enabled = household?.reminder_settings.enabled;
  const area = household?.area;
  const revision = household?.revision;

  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    let pending = false;
    const poll = async () => {
      if (pending) return;
      pending = true;
      try {
        const events = await api.due(controller.signal);
        for (const event of events) {
          const expiry = Date.parse(event.start_at);
          const process = async () => {
            if (controller.signal.aborted || event.area !== area || expiry <= Date.now()) return;
            if (markSeen(event.id, expiry)) presentReminder(event.message, toast, event.id);
            await api.acknowledge(event.id);
          };
          if (navigator.locks) await navigator.locks.request(`bijli-reminder-${event.id}`, process);
          else await process();
        }
      } catch {
        // A still-due event or failed acknowledgement will be retried on the next check.
      } finally {
        pending = false;
      }
    };
    poll();
    const timer = setInterval(poll, 15_000);
    const checkVisible = () => { if (!document.hidden) poll(); };
    window.addEventListener('focus', poll);
    document.addEventListener('visibilitychange', checkVisible);
    return () => {
      controller.abort();
      clearInterval(timer);
      window.removeEventListener('focus', poll);
      document.removeEventListener('visibilitychange', checkVisible);
    };
  }, [area, enabled, revision, toast]);
}
