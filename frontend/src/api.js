export class ApiError extends Error {
  constructor(message, status, code, fields = []) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.fields = fields;
  }
}

async function request(path, { method = 'GET', body, signal, headers } = {}) {
  const isUpload = body instanceof FormData;
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method, signal,
      headers: { ...(body !== undefined && !isUpload ? { 'Content-Type': 'application/json' } : {}), ...headers },
      body: body === undefined || isUpload ? body : JSON.stringify(body),
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new ApiError('Cannot reach the backend. Check the connection and retry.', 0, 'network_error');
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    const details = data?.error;
    const fallback = isUpload && response.status === 413
      ? 'This deployment rejected the photo size. Choose a photo under 4 MB or enter the bill manually.'
      : 'The backend did not return a usable response. Retry shortly.';
    throw new ApiError(details?.message ?? fallback,
      response.status, details?.code, details?.fields);
  }
  return data;
}

const get = (path, signal) => request(path, { signal });
const post = (path, body = {}, options = {}) => request(path, { method: 'POST', body, ...options });
const put = (path, body, options = {}) => request(path, { method: 'PUT', body, ...options });
const areaPath = (area) => `/outages/${encodeURIComponent(area)}`;

export const api = {
  health: (signal) => get('/health', signal),
  household: (signal) => get('/household', signal),
  saveHousehold: (body, action) => put('/household', body, {
    headers: action ? { 'X-Bijli-Action': action } : undefined,
  }),
  reset: () => post('/demo/reset', { confirm: true }),
  outages: (area, date, signal) => get(`${areaPath(area)}${date ? `?date=${encodeURIComponent(date)}` : ''}`, signal),
  saveOutages: (area, body) => put(areaPath(area), body),
  reminders: (body, revision) => post('/reminders', body, {
    headers: revision === undefined ? undefined : { 'X-Bijli-Action': 'reminder-apply', 'If-Match': `"${revision}"` },
  }),
  due: (signal) => get('/reminders/due', signal),
  acknowledge: (id) => post(`/reminders/${encodeURIComponent(id)}/ack`),
  estimate: (signal) => post('/calculate-bill', {}, { signal }),
  savings: (signal) => post('/savings', {}, { signal }),
  simulate: (hours, signal) => post('/simulate', { hours_by_id: hours }, { signal }),
  budget: (budget) => post('/budget-plan', { budget }),
  schedule: (body, signal) => post('/smart-schedule', body, { signal }),
  bills: (signal) => get('/bills', signal),
  saveBill: (body, key) => post('/bills', body, { headers: { 'Idempotency-Key': key } }),
  analyzeBill: (body, signal) => post('/analyze-bill', body, { signal }),
  chat: (body) => post('/chat', body),
};
