import type { SyntheticEvent } from 'react';

export const isSafeHttpUrl = (url?: string | null): string | null => {
  if (!url) return null;
  const trimmed = url.trim();
  if (!trimmed) return null;
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
      return parsed.toString();
    }
    return null;
  } catch {
    return null;
  }
};

/** Neutral AzCloth placeholder used whenever a product/store image is missing or fails to load. */
export const PLACEHOLDER_IMAGE = '/placeholder-product.svg';

/**
 * `onError` handler for <img>: swaps in the AzCloth placeholder once.
 * The dataset flag prevents a loop if the placeholder itself fails.
 */
export const fallbackToPlaceholder = (e: SyntheticEvent<HTMLImageElement>): void => {
  const img = e.currentTarget;
  if (img.dataset.fallback === '1') return;
  img.dataset.fallback = '1';
  img.src = PLACEHOLDER_IMAGE;
};

export const getImageUrl = (
  path: string | null | undefined,
  fallback: string = PLACEHOLDER_IMAGE
): string => {
  if (!path) return fallback;
  if (path.startsWith('http://') || path.startsWith('https://') || path.startsWith('blob:') || path.startsWith('data:')) {
    return path;
  }
  const base = import.meta.env.VITE_API_URL || '';
  return `${base}${path.startsWith('/') ? '' : '/'}${path}`;
};

export const cleanWhatsAppPhone = (phone?: string | null): string => {
  if (!phone) return '';
  return phone.replace(/\D/g, '');
};

export const truncateMeta = (text: string, maxLen = 158): string => {
  const cleaned = text.replace(/\s+/g, ' ').trim();
  if (cleaned.length <= maxLen) return cleaned;
  const sliced = cleaned.slice(0, maxLen - 1);
  const lastSpace = sliced.lastIndexOf(' ');
  return (lastSpace > 80 ? sliced.slice(0, lastSpace) : sliced).trimEnd() + '…';
};
