import { useCallback, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle, Clock, XCircle } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { SEO } from '../../components/SEO';
import { errorMessage, parseApiError } from '../../utils/apiErrors';
import {
  STATUS_BADGE_CLASSES,
  STATUS_LABELS,
  STORE_TYPE_LABELS,
  digitsOnly,
  formatDateTime,
  safeHttpUrl,
} from '../../utils/applicationDisplay';
import { formatAzPhone, telHref } from '../../utils/phone';

type AppData = Record<string, string | null | undefined>;

interface StoreData extends AppData {
  status: string;
  slug: string;
  admin_note: string;
}

interface HistoryEntry {
  id: number;
  submitted_at: string | null;
  data: AppData;
  decision: string;
  decided_by: string | null;
  decided_at: string | null;
  rejection_reason: string;
}

interface Detail {
  store: StoreData;
  history: HistoryEntry[];
}

const NOTE_MAX = 2000;
const LINK_CLASS = 'text-orange-600 font-bold underline break-all';

const ExternalLink = ({ value }: { value?: string | null }) => {
  const href = safeHttpUrl(value);
  if (!value) return <span className="text-gray-400">—</span>;
  if (!href) return <span className="break-all">{value}</span>;
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className={LINK_CLASS}>
      {value}
    </a>
  );
};

const Field = ({ label, children }: { label: string; children: ReactNode }) => (
  <div className="py-3 border-b border-gray-100 last:border-0">
    <dt className="text-xs font-bold uppercase tracking-wider text-gray-500 mb-1">{label}</dt>
    <dd className="text-gray-900 break-words whitespace-pre-line">{children}</dd>
  </div>
);

const Phone = ({ value, whatsapp }: { value?: string | null; whatsapp?: boolean }) => {
  const digits = digitsOnly(value);
  if (!value || !digits) return <span className="text-gray-400">—</span>;
  return (
    <span className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <a href={`tel:+${digits}`} className={LINK_CLASS}>
        {value}
      </a>
      {whatsapp && (
        <a href={`https://wa.me/${digits}`} target="_blank" rel="noopener noreferrer" className={LINK_CLASS}>
          WhatsApp-da aç
        </a>
      )}
    </span>
  );
};

const Fields = ({ data }: { data: AppData }) => {
  const ownerName = `${data.owner_first_name || ''} ${data.owner_last_name || ''}`.trim();
  const type = data.store_type || '';
  return (
    <dl>
      <Field label="Mağaza adı">{data.name || '—'}</Field>
      <Field label="Mağaza növü">{STORE_TYPE_LABELS[type] || type || '—'}</Field>
      <Field label="Sahib">{ownerName || '—'}</Field>
      <Field label="Hesab">
        {data.owner_username || '—'}
        {data.owner_email ? (
          <>
            {' · '}
            <a href={`mailto:${data.owner_email}`} className={LINK_CLASS}>
              {data.owner_email}
            </a>
          </>
        ) : null}
      </Field>
      {data.owner_support_phone && telHref(data.owner_support_phone) ? (
        <Field label="Şəxsi əlaqə nömrəsi">
          <a href={telHref(data.owner_support_phone)} className={LINK_CLASS}>
            {formatAzPhone(data.owner_support_phone)}
          </a>
        </Field>
      ) : null}
      <Field label="WhatsApp nömrəsi">
        <Phone value={data.whatsapp_number} whatsapp />
      </Field>
      <Field label="Telefon">
        <Phone value={data.phone} />
      </Field>
      <Field label="Şəhər">{data.city || '—'}</Field>
      <Field label="Rayon">{data.district || '—'}</Field>
      <Field label="Ünvan">{data.address || '—'}</Field>
      <Field label="Instagram">
        <ExternalLink value={data.instagram_url} />
      </Field>
      <Field label="TikTok">
        <ExternalLink value={data.tiktok_url} />
      </Field>
      <Field label="Digər link">
        <ExternalLink value={data.other_url} />
      </Field>
      <Field label="Təsvir">{data.description || '—'}</Field>
    </dl>
  );
};

type Panel = null | 'reject' | 'note';

export const AdminApplicationDetail = () => {
  const { storeId } = useParams();
  const { user, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const isAdmin = isAuthenticated && user?.role === 'ADMIN';

  const [detail, setDetail] = useState<Detail | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [panel, setPanel] = useState<Panel>(null);
  const [reason, setReason] = useState('');
  const [note, setNote] = useState('');
  const [reasonError, setReasonError] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    if (!isAdmin) navigate('/');
  }, [isAdmin, navigate]);

  const load = useCallback(async () => {
    const token = localStorage.getItem('azcloth_token');
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/applications/${storeId}/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const body = await res.json().catch(() => null);
      if (!res.ok) throw new Error(parseApiError(body, 'Müraciəti yükləmək alınmadı.').message);
      setDetail(body as Detail);
      setNote((body as Detail).store.admin_note || '');
      setLoadError('');
    } catch (err) {
      setLoadError(errorMessage(err, 'Müraciəti yükləmək alınmadı.'));
    } finally {
      setLoading(false);
    }
  }, [storeId]);

  useEffect(() => {
    if (!isAdmin) return;
    let active = true;
    void Promise.resolve().then(() => {
      if (active) load();
    });
    return () => {
      active = false;
    };
  }, [isAdmin, load]);

  const submitDecision = async (payload: Record<string, string>, successText: string) => {
    if (busy) return;
    setBusy(true);
    setMessage(null);
    const token = localStorage.getItem('azcloth_token');
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/applications/${storeId}/decision/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify(payload),
      });
      if (res.ok) {
        setMessage({ type: 'success', text: successText });
        setPanel(null);
        setReason('');
      } else {
        const body = await res.json().catch(() => null);
        setMessage({ type: 'error', text: parseApiError(body, 'Əməliyyat alınmadı.').message });
      }
      // Always reload so the page reflects the real state (also after a 409).
      await load();
    } catch (err) {
      setMessage({ type: 'error', text: errorMessage(err, 'Əməliyyat alınmadı.') });
    } finally {
      setBusy(false);
    }
  };

  const handleApprove = () => {
    if (!detail) return;
    const ok = window.confirm(
      `"${detail.store.name}" təsdiqlənsin və aktivləşdirilsin? Mağaza dərhal alıcılara görünəcək.`
    );
    if (!ok) return;
    void submitDecision({ action: 'approve' }, 'Mağaza təsdiqləndi və aktivləşdirildi.');
  };

  const handleReject = () => {
    if (!reason.trim()) {
      setReasonError('Rədd etmək üçün səbəb qeyd edilməlidir.');
      return;
    }
    setReasonError('');
    void submitDecision({ action: 'reject', reason: reason.trim() }, 'Müraciət rədd edildi.');
  };

  const handleNote = () => {
    void submitDecision({ action: 'note', note }, 'Qeyd saxlanıldı. Müraciət yoxlamada qalır.');
  };

  const backLink = (
    <Link
      to="/admin/applications"
      className="inline-flex items-center gap-2 min-h-[44px] bg-white border border-gray-200 text-gray-700 font-bold px-4 rounded-xl hover:bg-gray-50 transition text-sm"
    >
      <ArrowLeft size={16} /> Müraciətlər
    </Link>
  );

  if (loading) return <div className="p-20 text-center text-gray-500">Yüklənir...</div>;

  if (!detail) {
    return (
      <div className="w-full max-w-3xl mx-auto px-4 py-8">
        <SEO title="Müraciət" noindex={true} />
        {backLink}
        <div role="alert" className="mt-6 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium border border-red-100">
          {loadError || 'Müraciət tapılmadı.'}
        </div>
      </div>
    );
  }

  const { store, history } = detail;
  const isPending = store.status === 'PENDING';
  const badge = STATUS_BADGE_CLASSES[store.status] || 'bg-gray-100 text-gray-700';

  return (
    <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 py-6 sm:py-12">
      <SEO title={`Müraciət: ${store.name}`} noindex={true} />

      <div className="mb-6">{backLink}</div>

      <div className="flex flex-wrap items-center gap-3 mb-6">
        <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900 break-words min-w-0">{store.name}</h1>
        <span className={`px-3 py-1 rounded-full text-xs font-bold ${badge}`}>
          {STATUS_LABELS[store.status] || store.status}
        </span>
      </div>

      {loadError && (
        <div role="alert" className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium border border-red-100">
          {loadError}
        </div>
      )}
      {message && (
        <div
          role={message.type === 'error' ? 'alert' : 'status'}
          className={`mb-6 px-4 py-3 rounded-xl text-sm font-medium ${
            message.type === 'error' ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-700'
          }`}
        >
          {message.text}
        </div>
      )}

      <section className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4 sm:p-6 mb-6">
        <h2 className="font-bold text-gray-900 mb-2">Göndərilən məlumatlar</h2>
        <Fields data={store} />
        {store.admin_note && (
          <div className="mt-4 p-3 rounded-xl bg-yellow-50 border border-yellow-100 text-sm text-yellow-900">
            <p className="font-bold mb-1">Daxili qeyd (yalnız adminlər görür)</p>
            <p className="whitespace-pre-line break-words">{store.admin_note}</p>
          </div>
        )}
      </section>

      {isPending ? (
        <section className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4 sm:p-6 mb-6">
          <h2 className="font-bold text-gray-900 mb-4">Qərar</h2>
          <div className="flex flex-col gap-3">
            <button
              type="button"
              onClick={handleApprove}
              disabled={busy}
              className="flex items-center justify-center gap-2 w-full min-h-[52px] rounded-xl bg-green-600 text-white font-bold hover:bg-green-700 transition disabled:opacity-50"
            >
              <CheckCircle size={20} /> Təsdiqlə və aktivləşdir
            </button>
            <button
              type="button"
              onClick={() => setPanel(panel === 'reject' ? null : 'reject')}
              disabled={busy}
              aria-expanded={panel === 'reject'}
              className="flex items-center justify-center gap-2 w-full min-h-[52px] rounded-xl bg-red-50 text-red-700 font-bold hover:bg-red-100 transition disabled:opacity-50"
            >
              <XCircle size={20} /> Rədd et
            </button>
            {panel === 'reject' && (
              <div className="p-3 rounded-xl bg-red-50/50 border border-red-100">
                <label htmlFor="reject-reason" className="block text-sm font-bold text-gray-700 mb-2">
                  Rədd səbəbi (məcburidir)
                </label>
                <textarea
                  id="reject-reason"
                  value={reason}
                  onChange={(e) => {
                    setReason(e.target.value);
                    if (e.target.value.trim()) setReasonError('');
                  }}
                  rows={4}
                  className="w-full bg-white border border-gray-200 rounded-xl px-3 py-3 outline-none focus:border-red-400"
                  placeholder="Müraciətçiyə göstəriləcək səbəb"
                />
                {reasonError && (
                  <p role="alert" className="mt-2 text-sm text-red-600 font-medium">
                    {reasonError}
                  </p>
                )}
                <button
                  type="button"
                  onClick={handleReject}
                  disabled={busy}
                  className="mt-3 w-full min-h-[48px] rounded-xl bg-red-600 text-white font-bold hover:bg-red-700 transition disabled:opacity-50"
                >
                  {busy ? 'Göndərilir...' : 'Rədd etməyi təsdiqlə'}
                </button>
              </div>
            )}
            <button
              type="button"
              onClick={() => setPanel(panel === 'note' ? null : 'note')}
              disabled={busy}
              aria-expanded={panel === 'note'}
              className="flex items-center justify-center gap-2 w-full min-h-[52px] rounded-xl bg-gray-100 text-gray-800 font-bold hover:bg-gray-200 transition disabled:opacity-50"
            >
              <Clock size={20} /> Gözlətməyə saxla
            </button>
            {panel === 'note' && (
              <div className="p-3 rounded-xl bg-gray-50 border border-gray-200">
                <label htmlFor="admin-note" className="block text-sm font-bold text-gray-700 mb-2">
                  Daxili qeyd (müraciətçi görmür)
                </label>
                <textarea
                  id="admin-note"
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  maxLength={NOTE_MAX}
                  rows={4}
                  className="w-full bg-white border border-gray-200 rounded-xl px-3 py-3 outline-none focus:border-orange-500"
                  placeholder="Əlavə yoxlama üçün qeyd"
                />
                <p className="mt-1 text-xs text-gray-500 text-right">
                  {note.length}/{NOTE_MAX}
                </p>
                <button
                  type="button"
                  onClick={handleNote}
                  disabled={busy}
                  className="mt-2 w-full min-h-[48px] rounded-xl bg-gray-900 text-white font-bold hover:bg-gray-800 transition disabled:opacity-50"
                >
                  {busy ? 'Saxlanılır...' : 'Qeydi saxla'}
                </button>
              </div>
            )}
          </div>
        </section>
      ) : (
        <p className="mb-6 text-sm text-gray-500">
          Bu müraciət artıq yoxlamada deyil, qərar vermək mümkün deyil.
          {store.status === 'ACTIVE' && store.slug && (
            <>
              {' '}
              <Link to={`/store/${store.slug}`} className={LINK_CLASS}>
                Mağaza səhifəsinə bax
              </Link>
            </>
          )}
        </p>
      )}

      <section className="bg-white rounded-2xl border border-gray-100 shadow-sm p-4 sm:p-6">
        <h2 className="font-bold text-gray-900 mb-4">Müraciət tarixçəsi</h2>
        <ol className="flex flex-col gap-4">
          {[...history].reverse().map((entry, idx) => (
            <li key={entry.id} className="border-l-2 border-gray-200 pl-4">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                    STATUS_BADGE_CLASSES[entry.decision] || 'bg-gray-100 text-gray-700'
                  }`}
                >
                  {STATUS_LABELS[entry.decision] || entry.decision}
                </span>
                {idx === 0 && <span className="text-xs text-gray-500">Ən son</span>}
              </div>
              <p className="text-sm text-gray-600 mt-1">Göndərilib: {formatDateTime(entry.submitted_at)}</p>
              {entry.decided_at && (
                <p className="text-sm text-gray-600">
                  Qərar: {formatDateTime(entry.decided_at)}
                  {entry.decided_by ? ` (${entry.decided_by})` : ''}
                </p>
              )}
              {entry.rejection_reason && (
                <p className="mt-2 p-3 rounded-xl bg-red-50 text-sm text-red-800 break-words whitespace-pre-line">
                  <span className="font-bold">Rədd səbəbi: </span>
                  {entry.rejection_reason}
                </p>
              )}
              <details className="mt-2">
                <summary className="min-h-[44px] flex items-center cursor-pointer text-sm font-bold text-orange-600">
                  O vaxt göndərilən məlumatlar
                </summary>
                <Fields data={entry.data || {}} />
              </details>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
};
