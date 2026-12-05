import type { ReactNode } from 'react';
import { Clock, XCircle } from 'lucide-react';

export interface StoreApplicationEntry {
  submitted_at: string;
  decision: 'PENDING' | 'APPROVED' | 'REJECTED' | string;
  decided_at: string | null;
  rejection_reason: string;
}

const APPLICATION_STATUSES = ['PENDING_EMAIL', 'PENDING', 'REJECTED'] as const;

const isApplicationStatus = (status: string): boolean =>
  (APPLICATION_STATUSES as readonly string[]).includes(status);

const STATUS_LABELS: Record<string, string> = {
  PENDING_EMAIL: 'Email təsdiqi gözlənilir',
  PENDING: 'Yoxlamada',
  REJECTED: 'Rədd edilib',
};

const formatDate = (value: string | null | undefined): string => {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleDateString('az-AZ', { day: 'numeric', month: 'long', year: 'numeric' });
};

interface ApplicationStatusCardProps {
  status: string;
  application: StoreApplicationEntry[];
  /** Optional actions rendered under the message (e.g. a link to the settings page). */
  children?: ReactNode;
}

/** Shows where a store application stands; renders nothing for statuses outside the review flow. */
export const ApplicationStatusCard = ({ status, application, children }: ApplicationStatusCardProps) => {
  if (!isApplicationStatus(status)) return null;

  const history = Array.isArray(application) ? application : [];
  const rejected = history.filter((a) => a.decision === 'REJECTED');
  const latestRejected = rejected[rejected.length - 1];
  const earlierRejected = rejected.slice(0, -1).reverse();
  const latestSubmission = history[history.length - 1];

  if (status === 'REJECTED') {
    return (
      <section
        aria-label="Müraciət statusu"
        className="mb-6 p-5 sm:p-6 rounded-3xl bg-red-50 border border-red-200 min-w-0"
      >
        <div className="flex items-start gap-3">
          <div className="w-10 h-10 bg-red-100 text-red-600 rounded-full flex items-center justify-center shrink-0">
            <XCircle size={20} />
          </div>
          <div className="min-w-0 flex-1">
            <span className="inline-block px-3 py-1 rounded-full bg-red-100 text-red-700 text-xs font-bold mb-2">
              {STATUS_LABELS.REJECTED}
            </span>
            <h2 className="font-bold text-red-900 text-lg mb-1">Müraciətiniz rədd edildi</h2>
            {latestRejected?.decided_at && (
              <p className="text-xs text-red-700/80 mb-2">{formatDate(latestRejected.decided_at)}</p>
            )}
          </div>
        </div>

        <div className="mt-3 p-4 bg-white rounded-2xl border border-red-100">
          <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">Səbəb</p>
          <p className="text-gray-900 text-sm leading-relaxed whitespace-pre-line break-words">
            {latestRejected?.rejection_reason || 'Səbəb göstərilməyib.'}
          </p>
        </div>

        <p className="text-red-800 text-sm mt-3 leading-relaxed">
          Məlumatları düzəldib müraciəti yenidən göndərə bilərsiniz.
        </p>

        {earlierRejected.length > 0 && (
          <div className="mt-4">
            <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-2">Əvvəlki müraciətlər</p>
            <ul className="space-y-2">
              {earlierRejected.map((entry, index) => (
                <li
                  key={`${entry.submitted_at}-${index}`}
                  className="text-sm text-gray-700 bg-white/70 rounded-xl border border-red-100 p-3 min-w-0"
                >
                  <span className="block text-xs text-gray-500 mb-0.5">
                    {formatDate(entry.submitted_at)} — {STATUS_LABELS.REJECTED}
                  </span>
                  <span className="block whitespace-pre-line break-words">{entry.rejection_reason}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {children && <div className="mt-4">{children}</div>}
      </section>
    );
  }

  const submittedOn = formatDate(latestSubmission?.submitted_at);

  return (
    <section
      aria-label="Müraciət statusu"
      className="mb-6 p-5 sm:p-6 rounded-3xl bg-amber-50 border border-amber-200 flex items-start gap-3 min-w-0"
    >
      <div className="w-10 h-10 bg-amber-100 text-amber-600 rounded-full flex items-center justify-center shrink-0">
        <Clock size={20} />
      </div>
      <div className="min-w-0 flex-1">
        <span className="inline-block px-3 py-1 rounded-full bg-amber-100 text-amber-800 text-xs font-bold mb-2">
          {STATUS_LABELS[status]}
        </span>
        <h2 className="font-bold text-amber-900 text-lg mb-1">Müraciətiniz yoxlanılır</h2>
        {submittedOn && <p className="text-xs text-amber-800/80 mb-2">Göndərilmə tarixi: {submittedOn}</p>}
        <p className="text-amber-900/80 text-sm leading-relaxed">
          {status === 'PENDING_EMAIL'
            ? 'Email ünvanınıza göndərilən kodu təsdiqləyin. Təsdiqdən sonra müraciətiniz yoxlanılacaq.'
            : 'Müraciətiniz yoxlanılana qədər məhsul əlavə etmək və mağaza məlumatlarını dəyişmək mümkün deyil. Qərar burada göstəriləcək.'}
        </p>
        {children && <div className="mt-4">{children}</div>}
      </div>
    </section>
  );
};
