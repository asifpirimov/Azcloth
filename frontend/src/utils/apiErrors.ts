export interface ParsedApiError {
  /** Message for the form-level status (non-field errors, or a hint to check the fields). */
  message: string;
  /** Errors for fields the form shows inline, keyed by API field name. */
  fields: Record<string, string>;
}

export const NETWORK_ERROR_MESSAGE =
  'Serverlə əlaqə yaradıla bilmədi. İnternet bağlantınızı yoxlayıb yenidən cəhd edin.';

/**
 * Message for a caught error: fetch() network failures (TypeError, e.g. "Failed to fetch")
 * become a localised message; our own thrown Errors keep their (already localised) text.
 */
export const errorMessage = (err: unknown, fallback: string): string => {
  if (err instanceof TypeError) return NETWORK_ERROR_MESSAGE;
  if (err instanceof Error && err.message) return err.message;
  return fallback;
};

/** Flattens strings, arrays and nested objects (e.g. {variants: [{price: ["..."]}]}) into text. */
const toText = (value: unknown): string => {
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  if (Array.isArray(value)) return value.map(toText).filter(Boolean).join(' ');
  if (value && typeof value === 'object') return Object.values(value as Record<string, unknown>).map(toText).filter(Boolean).join(' ');
  return '';
};

/**
 * Splits a DRF-style error body ({field: [msg]}, {error}, {detail}, {non_field_errors}, [msg])
 * into inline field errors (for `inlineFields`) and one form-level message.
 */
export const parseApiError = (
  data: unknown,
  fallback: string,
  inlineFields: readonly string[] = []
): ParsedApiError => {
  const fields: Record<string, string> = {};
  const general: string[] = [];

  if (Array.isArray(data)) {
    const text = toText(data);
    if (text) general.push(text);
  } else if (typeof data === 'string') {
    if (data) general.push(data);
  } else if (data && typeof data === 'object') {
    for (const [key, value] of Object.entries(data as Record<string, unknown>)) {
      const text = toText(value);
      if (!text) continue;
      if (inlineFields.includes(key)) fields[key] = text;
      else if (key === 'error' || key === 'detail' || key === 'non_field_errors') general.push(text);
      else general.push(`${key}: ${text}`);
    }
  }

  const message =
    general.join(' ') || (Object.keys(fields).length > 0 ? 'Zəhmət olmasa qeyd olunan sahələri düzəldin.' : fallback);
  return { message, fields };
};
