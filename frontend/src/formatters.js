const amount = new Intl.NumberFormat('en-PK', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const units = new Intl.NumberFormat('en-PK', { maximumFractionDigits: 2 });
const localClock = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Karachi', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
});
const dateParts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Karachi',
  year: 'numeric', month: '2-digit', day: '2-digit' });

export const money = (value) => `Rs. ${amount.format(value)}`;
export const energy = (value) => `${units.format(value)} kWh`;
export const time = (value) => value ? localClock.format(new Date(value)) : '—';
export const number = (value) => units.format(value);
export const sourceLabel = (source) => ({ demo: 'Demo schedule', user_entered: 'User-entered schedule',
  missing: 'No schedule supplied' })[source] ?? 'Schedule unavailable';

export function karachiDate(offset = 0, instant = Date.now()) {
  const parts = Object.fromEntries(dateParts.formatToParts(new Date(instant)).map(({ type, value }) => [type, value]));
  return new Date(Date.UTC(+parts.year, +parts.month - 1, +parts.day + offset)).toISOString().slice(0, 10);
}
