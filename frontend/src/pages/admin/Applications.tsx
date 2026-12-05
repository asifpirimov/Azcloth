import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, ChevronRight, MapPin, RefreshCw } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { SEO } from '../../components/SEO';
import { errorMessage, parseApiError } from '../../utils/apiErrors';
import { STORE_TYPE_LABELS, formatDateTime } from '../../utils/applicationDisplay';

type QueueStatus = 'PENDING' | 'REJECTED' | 'APPROVED';

interface ApplicationItem {
  store_id: number;
  name: string;
  store_type: string;
  city: string;
  owner_name: string;
  submitted_at: string | null;
  resubmission_count: number;
}

interface ApplicationPage {
  count: number;
  next: string | null;
  previous: string | null;
  results: ApplicationItem[];
}

const TABS: { key: QueueStatus; label: string }[] = [
  { key: 'PENDING', label: 'Gözləyən' },
  { key: 'REJECTED', label: 'Rədd edilmiş' },
  { key: 'APPROVED', label: 'Təsdiqlənmiş' },
];

export const AdminApplications = () => {
  const { user, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [tab, setTab] = useState<QueueStatus>('PENDING');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<ApplicationPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const isAdmin = isAuthenticated && user?.role === 'ADMIN';

  useEffect(() => {
    if (!isAdmin) navigate('/');
  }, [isAdmin, navigate]);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    const token = localStorage.getItem('azcloth_token');
    try {
      const res = await fetch(
        `${import.meta.env.VITE_API_URL}/api/admin/applications/?status=${tab}&page=${page}`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      const body = await res.json().catch(() => null);
      if (!res.ok) throw new Error(parseApiError(body, 'Müraciətləri yükləmək alınmadı.').message);
      setData(body as ApplicationPage);
    } catch (err) {
      setData(null);
      setError(errorMessage(err, 'Müraciətləri yükləmək alınmadı.'));
    } finally {
      setLoading(false);
    }
  }, [tab, page]);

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

  const switchTab = (next: QueueStatus) => {
    if (next === tab) return;
    setTab(next);
    setPage(1);
  };

  return (
    <div className="w-full max-w-3xl mx-auto px-4 sm:px-6 py-6 sm:py-12">
      <SEO title="Mağaza müraciətləri" noindex={true} />

      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900">Mağaza müraciətləri</h1>
        <Link
          to="/admin"
          className="inline-flex items-center gap-2 min-h-[44px] bg-white border border-gray-200 text-gray-700 font-bold px-4 rounded-xl hover:bg-gray-50 transition text-sm"
        >
          <ArrowLeft size={16} /> Admin Paneli
        </Link>
      </div>

      <div role="tablist" className="grid grid-cols-3 gap-1 bg-gray-100 p-1 rounded-2xl mb-6">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={tab === t.key}
            onClick={() => switchTab(t.key)}
            className={`min-h-[48px] px-1 rounded-xl text-xs sm:text-sm font-bold transition ${
              tab === t.key ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && (
        <div role="alert" className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium border border-red-100">
          <p>{error}</p>
          <button
            type="button"
            onClick={() => load()}
            className="mt-3 inline-flex items-center gap-2 min-h-[44px] px-4 rounded-lg bg-white border border-red-200 font-bold"
          >
            <RefreshCw size={16} /> Yenidən yoxla
          </button>
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center text-gray-500">Yüklənir...</div>
      ) : data && data.results.length === 0 ? (
        <div className="p-12 text-center text-gray-500 bg-white rounded-3xl border border-gray-100">
          Bu bölmədə müraciət yoxdur.
        </div>
      ) : (
        <ul className="flex flex-col gap-3">
          {data?.results.map((item) => (
            <li key={item.store_id}>
              <Link
                to={`/admin/applications/${item.store_id}`}
                className="flex items-center gap-3 w-full bg-white rounded-2xl border border-gray-100 shadow-sm p-4 hover:border-orange-200 transition"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-bold text-gray-900 break-words">{item.name}</h2>
                    {item.resubmission_count > 0 && (
                      <span className="px-2 py-0.5 rounded-full text-xs font-bold bg-blue-100 text-blue-700">
                        Yenidən göndərilib ({item.resubmission_count})
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-gray-600 mt-1 break-words">
                    {item.owner_name || '—'} · {STORE_TYPE_LABELS[item.store_type] || item.store_type}
                  </p>
                  <p className="text-xs text-gray-500 mt-1 flex items-center gap-1 break-words">
                    <MapPin size={12} className="flex-shrink-0" /> {item.city || '—'} · {formatDateTime(item.submitted_at)}
                  </p>
                </div>
                <ChevronRight size={20} className="text-gray-400 flex-shrink-0" />
              </Link>
            </li>
          ))}
        </ul>
      )}

      {data && (data.previous || data.next) && (
        <div className="flex items-center justify-between gap-3 mt-6">
          <button
            type="button"
            disabled={!data.previous || loading}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="min-h-[48px] px-5 rounded-xl bg-white border border-gray-200 font-bold text-sm disabled:opacity-40"
          >
            Əvvəlki
          </button>
          <span className="text-sm text-gray-500">Səhifə {page}</span>
          <button
            type="button"
            disabled={!data.next || loading}
            onClick={() => setPage((p) => p + 1)}
            className="min-h-[48px] px-5 rounded-xl bg-white border border-gray-200 font-bold text-sm disabled:opacity-40"
          >
            Növbəti
          </button>
        </div>
      )}
    </div>
  );
};
