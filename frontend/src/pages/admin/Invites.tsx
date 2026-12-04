import { useCallback, useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Copy, Plus, Store, ArrowLeft, ShieldAlert } from 'lucide-react';
import { SEO } from '../../components/SEO';

export const Invites = () => {
  const { user, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [invites, setInvites] = useState<any[]>([]);
  const [storeName, setStoreName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [copiedToken, setCopiedToken] = useState<string | null>(null);

  const fetchInvites = useCallback(async () => {
    const token = localStorage.getItem('azcloth_token');
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/invites/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (res.ok) {
        setInvites(data);
      }
    } catch (err) {
      console.error(err);
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated || user?.role !== 'ADMIN') {
      navigate('/');
      return;
    }

    let active = true;
    void Promise.resolve().then(() => {
      if (active) fetchInvites();
    });
    return () => {
      active = false;
    };
  }, [isAuthenticated, user, navigate, fetchInvites]);

  const handleCreateInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storeName.trim()) return;

    setLoading(true);
    setError('');
    const token = localStorage.getItem('azcloth_token');

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/invites/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ store_name: storeName }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || 'Dəvət yaradılarkən xəta baş verdi.');
      }

      setStoreName('');
      fetchInvites();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCopyLink = (token: string) => {
    const link = `${window.location.origin}/store-register?token=${token}`;
    navigator.clipboard.writeText(link);
    setCopiedToken(token);
    setTimeout(() => setCopiedToken(null), 2000);
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12 sm:py-16">
      <SEO title="Mağaza Dəvətləri" noindex={true} />
      <div className="flex flex-wrap items-center gap-3 mb-10">
        <Store size={32} className="text-orange-500" />
        <h1 className="font-serif text-3xl font-bold text-gray-900">Mağaza Dəvətləri</h1>
        <div className="sm:ml-auto flex flex-wrap gap-3">
          <Link
            to="/admin"
            className="inline-flex items-center gap-2 bg-white border border-gray-200 text-gray-700 font-bold px-4 py-2.5 rounded-xl hover:bg-gray-50 transition text-sm"
          >
            <ArrowLeft size={16} /> Admin Paneli
          </Link>
          <Link
            to="/admin/reports"
            className="inline-flex items-center gap-2 bg-red-50 text-red-600 font-bold px-4 py-2.5 rounded-xl hover:bg-red-100 transition text-sm"
          >
            <ShieldAlert size={16} /> Şikayətlər
          </Link>
        </div>
      </div>

      <div className="bg-white rounded-3xl border border-gray-100 p-6 sm:p-8 shadow-sm mb-10">
        <h2 className="font-bold text-gray-900 mb-6">Yeni Dəvət Yarat</h2>
        {error && (
          <div className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium border border-red-100">
            {error}
          </div>
        )}
        <form onSubmit={handleCreateInvite} className="flex flex-col sm:flex-row gap-4">
          <input
            type="text"
            value={storeName}
            onChange={(e) => setStoreName(e.target.value)}
            placeholder="Mağazanın adı (məs. ZARA Baku)"
            className="flex-1 bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
            required
          />
          <button
            type="submit"
            disabled={loading}
            className="flex items-center justify-center gap-2 bg-gray-900 text-white font-bold px-6 py-3 rounded-xl hover:bg-gray-800 transition disabled:opacity-70"
          >
            <Plus size={20} />
            {loading ? 'Yaradılır...' : 'Dəvət Yarat'}
          </button>
        </form>
      </div>

      <div className="bg-white rounded-3xl border border-gray-100 p-6 sm:p-8 shadow-sm">
        <h2 className="font-bold text-gray-900 mb-6">Aktiv Dəvətlər</h2>

        {invites.length === 0 ? (
          <p className="text-gray-500 text-center py-10">Hələ heç bir aktiv dəvət yoxdur.</p>
        ) : (
          <div className="flex flex-col gap-4">
            {invites.map((invite, idx) => (
              <div key={idx} className="flex flex-wrap items-center justify-between gap-3 p-4 bg-gray-50 rounded-xl border border-gray-100">
                <div>
                  <h3 className="font-bold text-gray-900">{invite.store_name}</h3>
                  <p className="text-xs text-gray-500 mt-1">
                    Yaradılıb: {new Date(invite.created_at).toLocaleString()}
                  </p>
                </div>
                <button
                  onClick={() => handleCopyLink(invite.token)}
                  className="flex items-center gap-2 text-sm font-bold text-orange-500 hover:text-orange-600 hover:bg-orange-50 px-4 py-2 rounded-lg transition"
                >
                  <Copy size={16} /> {copiedToken === invite.token ? 'Kopyalandı!' : 'Linki Kopyala'}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
