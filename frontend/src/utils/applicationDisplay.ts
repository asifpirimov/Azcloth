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

export const formatDateTime = (value?: string | null): string => {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString('az-AZ', { dateStyle: 'medium', timeStyle: 'short' });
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
