import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../api.js';
import { karachiDate } from '../formatters.js';

export default function useDailyPlan(household, active) {
  const [date, setDate] = useState(karachiDate);
  const [result, setResult] = useState(null);
  const [schedule, setSchedule] = useState(null);
  const [temporary, setTemporary] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const baseline = useRef(null);
  const operation = useRef();
  const { area, revision } = household ?? {};

  const run = useCallback(async (extra = null) => {
    if (!area || !date) return;
    operation.current?.abort();
    const controller = new AbortController();
    operation.current = controller;
    const signal = controller.signal;
    const prior = baseline.current?.date === date ? baseline.current.result.slots : [];
    setError(null);
    setBusy(true);
    try {
      const [planned, windows] = await Promise.all([
        api.schedule({ date, previous_slots: prior, extra_windows: extra ? [extra] : [] }, signal),
        api.outages(area, date, signal),
      ]);
      if (signal.aborted) return;
      if (!extra) baseline.current = { date, result: planned, revision, area };
      setSchedule(windows);
      setResult(planned);
      setTemporary(extra);
    } catch (failure) {
      if (!signal.aborted) setError(failure);
    } finally {
      if (!signal.aborted) setBusy(false);
    }
  }, [date, area, revision]);

  useEffect(() => {
    if (active) run();
    return () => operation.current?.abort();
  }, [active, run]);
  const undo = () => {
    const saved = baseline.current;
    if (saved?.date === date && saved.area === area && saved.revision === revision) {
      setResult(saved.result);
      setTemporary(null);
    } else {
      run();
    }
  };
  return { date, setDate, result, schedule, temporary, error, busy, run, undo };
}
