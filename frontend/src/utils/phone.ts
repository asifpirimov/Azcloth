/** "994501234567" -> "+994 50 123 45 67". Anything else is returned unchanged. */
export const formatAzPhone = (value?: string | null): string => {
  const digits = (value || '').replace(/\D/g, '');
  const m = /^994(\d{2})(\d{3})(\d{2})(\d{2})$/.exec(digits);
  return m ? `+994 ${m[1]} ${m[2]} ${m[3]} ${m[4]}` : value || '';
};

/** "994501234567" -> "+994501234567" for tel: links; '' when there are no digits. */
export const telHref = (value?: string | null): string => {
  const digits = (value || '').replace(/\D/g, '');
  return digits ? `tel:+${digits}` : '';
};
