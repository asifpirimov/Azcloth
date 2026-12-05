export const STATUS_LABELS: Record<string, string> = {
  PENDING: 'Yoxlamada',
  REJECTED: 'Rədd edilib',
  APPROVED: 'Təsdiqlənib',
  ACTIVE: 'Təsdiqlənib',
};

export const STORE_TYPE_LABELS: Record<string, string> = {
  ONLINE: 'Onlayn',
  PHYSICAL: 'Fiziki mağaza',
};

export const STATUS_BADGE_CLASSES: Record<string, string> = {
  PENDING: 'bg-yellow-100 text-yellow-700',
  REJECTED: 'bg-red-100 text-red-700',
  APPROVED: 'bg-green-100 text-green-700',
  ACTIVE: 'bg-green-100 text-green-700',
};

// Explicit Azerbaijani month names: browsers without az-AZ locale data render
// toLocale*String('az-AZ') as "2026 M12 5".
const AZ_MONTHS = [
  'yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun',
  'iyul', 'avqust', 'sentyabr', 'oktyabr', 'noyabr', 'dekabr',
];

const parseDate = (value?: string | null): Date | null => {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? null : date;
};

const azDay = (date: Date): string =>
  `${date.getDate()} ${AZ_MONTHS[date.getMonth()]} ${date.getFullYear()}`;

/** "5 dekabr 2026" in local time; `fallback` for empty or invalid input. */
export const formatDate = (value?: string | null, fallback = '—'): string => {
  const date = parseDate(value);
  return date ? azDay(date) : fallback;
};

/** "5 dekabr 2026, 16:44" in local time; `fallback` for empty or invalid input. */
export const formatDateTime = (value?: string | null, fallback = '—'): string => {
  const date = parseDate(value);
  if (!date) return fallback;
  const hh = String(date.getHours()).padStart(2, '0');
  const mm = String(date.getMinutes()).padStart(2, '0');
  return `${azDay(date)}, ${hh}:${mm}`;
};

/** Returns the URL only when it is a valid http(s) URL; anything else (javascript:, data:, garbage) is null. */
export const safeHttpUrl = (value?: string | null): string | null => {
  if (!value) return null;
  try {
    const url = new URL(value.trim());
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : null;
  } catch {
    return null;
  }
};

export const digitsOnly = (value?: string | null): string => (value || '').replace(/\D/g, '');
