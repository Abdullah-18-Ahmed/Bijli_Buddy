import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '../api.js';

export default function useHousehold() {
  const [data, setData] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const operation = useRef();

  const refresh = useCallback(async () => {
    operation.current?.abort();
    const controller = new AbortController();
    operation.current = controller;
    const signal = controller.signal;
    setLoading(true);
    setError(null);
    try {
      const [health, household] = await Promise.all([api.health(signal), api.household(signal)]);
      if (signal.aborted) return;
      const clockSample = Date.now();
      const [estimate, savings, outage] = await Promise.all([
        api.estimate(signal), api.savings(signal), api.outages(household.area, undefined, signal),
      ]);
      const confirmation = await api.household(signal);
      if (signal.aborted) return;
      if (confirmation.revision !== household.revision) {
        setError(new Error('Household settings changed during refresh. Retry to load the latest results.'));
        return;
      }
      setData({ health, household, estimate, savings, outage, clockSample, resultRevision: household.revision });
    } catch (failure) {
      if (!signal.aborted) setError(failure);
    } finally {
      if (!signal.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    return () => operation.current?.abort();
  }, [refresh]);

  const save = async (patch, action) => {
    try {
      const household = await api.saveHousehold({ revision: data.household.revision, ...patch }, action);
      setData((previous) => ({ ...previous, household }));
      await refresh();
      return household;
    } catch (failure) {
      if (failure.status === 409) await refresh();
      throw failure;
    }
  };
  return { ...data, error, loading, refresh, save };
}
