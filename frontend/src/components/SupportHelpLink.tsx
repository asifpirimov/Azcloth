import { supportEmailLink, whatsappLink } from '../config/site';

interface SupportHelpLinkProps {
  /** Prefilled message (WhatsApp text, or email subject when falling back to email). */
  message: string;
  /** Sentence lead-in, e.g. "Kod gəlmirsə". */
  lead: string;
  className?: string;
}

/**
 * Small "need help?" link to AzCloth support. Uses the support WhatsApp only when
 * an official number is configured; otherwise falls back to the support email.
 * Renders nothing if neither channel is configured.
 */
export const SupportHelpLink = ({ message, lead, className }: SupportHelpLinkProps) => {
  const waHref = whatsappLink(message);
  if (waHref) {
    return (
      <a href={waHref} target="_blank" rel="noopener noreferrer" className={className}>
        {lead}, bizə WhatsApp-da yazın.
      </a>
    );
  }

  const mailHref = supportEmailLink(message);
  if (!mailHref) return null;

  return (
    <a href={mailHref} className={className}>
      {lead}, bizə e-poçtla yazın.
    </a>
  );
};
