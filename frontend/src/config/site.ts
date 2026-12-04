export const siteConfig = {
  name: "AzCloth",
  description: "Yerli butiklər və hər zövqə uyğun geyimlər bir arada. AzCloth ilə yeni tərzini kəşf et.",
  url: "https://www.azcloth.store",
  ogImage: "/og-default.jpg",
  links: {
    instagram: "", // Needs to be provided by user
    facebook: "", // Needs to be provided by user
    whatsapp: "", // Needs to be provided by user
  },
  contact: {
    email: "info@azcloth.store",
    phone: "", // Needs to be provided by user
  },
  // AzCloth's own *support* WhatsApp. Intentionally empty: no official support
  // number is configured yet. Set a real AzCloth-owned number (digits only,
  // 994XXXXXXXXX) to re-enable support WhatsApp links. Store/seller WhatsApp
  // numbers are unrelated and come from the API.
  whatsapp: {
    number: "",
    display: ""
  }
};

const SUPPORT_WHATSAPP_PATTERN = /^994\d{9}$/;

/** True only when a valid Azerbaijani (994…) support WhatsApp number is configured. */
export const hasSupportWhatsApp = (): boolean =>
  SUPPORT_WHATSAPP_PATTERN.test(siteConfig.whatsapp.number.trim());

/**
 * wa.me link to AzCloth support, or null when no support number is configured.
 * Callers must render nothing (or a non-WhatsApp fallback) on null.
 */
export const whatsappLink = (message?: string): string | null => {
  if (!hasSupportWhatsApp()) return null;
  const baseUrl = `https://wa.me/${siteConfig.whatsapp.number.trim()}`;
  if (message) {
    return `${baseUrl}?text=${encodeURIComponent(message)}`;
  }
  return baseUrl;
};

/** mailto link to the configured support email, or null if none is configured. */
export const supportEmailLink = (subject?: string, body?: string): string | null => {
  const email = siteConfig.contact.email.trim();
  if (!email) return null;
  const params: string[] = [];
  if (subject) params.push(`subject=${encodeURIComponent(subject)}`);
  if (body) params.push(`body=${encodeURIComponent(body)}`);
  return `mailto:${email}${params.length ? `?${params.join('&')}` : ''}`;
};

export type SiteConfig = typeof siteConfig;
