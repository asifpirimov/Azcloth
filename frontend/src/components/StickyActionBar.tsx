import type { FC, ReactNode } from 'react';
import { AlertTriangle, CheckCircle, X } from 'lucide-react';

export interface ActionStatus {
  type: 'success' | 'error';
  text: string;
}

interface StickyActionBarProps {
  /** Result of the last save; shown directly above the buttons so it is always on screen. */
  status: ActionStatus | null;
  onDismiss?: () => void;
  children: ReactNode;
  className?: string;
}

const StatusLine: FC<{ status: ActionStatus; onDismiss?: () => void }> = ({ status, onDismiss }) => (
  <div
    className={`flex items-start gap-2 px-4 pt-3 text-sm font-medium ${
      status.type === 'success' ? 'text-green-700' : 'text-red-600'
    }`}
  >
    {status.type === 'success' ? (
      <CheckCircle size={18} className="shrink-0 mt-0.5" aria-hidden="true" />
    ) : (
      <AlertTriangle size={18} className="shrink-0 mt-0.5" aria-hidden="true" />
    )}
    <span className="flex-1 min-w-0 break-words">{status.text}</span>
    {onDismiss && (
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Bildirişi bağla"
        className="-mt-2 -mr-2 w-10 h-10 flex items-center justify-center text-gray-400 hover:text-gray-700 shrink-0"
      >
        <X size={16} />
      </button>
    )}
  </div>
);

/**
 * Bottom action bar for seller forms (M2). Place it as the LAST child of the <form>:
 * it sticks to the bottom of the viewport while the form is on screen, so the Save button and
 * the save result stay within thumb reach at 375px. Safe-area aware for iPhone home indicators.
 */
export const StickyActionBar: FC<StickyActionBarProps> = ({ status, onDismiss, children, className = '' }) => (
  <div
    className={`sticky bottom-0 z-20 bg-white/95 backdrop-blur border-t border-gray-200 shadow-[0_-4px_16px_rgba(0,0,0,0.06)] pb-[env(safe-area-inset-bottom)] ${className}`}
  >
    {/* Two persistent live regions (polite for success, assertive for errors). The nodes never
        change role; only their text changes, so screen readers announce reliably. */}
    <div role="status" aria-live="polite" aria-atomic="true">
      {status?.type === 'success' && <StatusLine status={status} onDismiss={onDismiss} />}
    </div>
    <div role="alert" aria-live="assertive" aria-atomic="true">
      {status?.type === 'error' && <StatusLine status={status} onDismiss={onDismiss} />}
    </div>
    <div className="flex items-center justify-end gap-3 px-4 py-3">{children}</div>
  </div>
);
