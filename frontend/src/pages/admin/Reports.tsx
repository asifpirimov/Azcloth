import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ShieldAlert, CheckCircle, Ban, ArrowLeft, Store } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { getImageUrl } from '../../utils/url';

const REASON_LABELS: Record<string, string> = {
  fake_store: 'Saxta mağaza',
  fake_product: 'Saxta / Replik məhsul',
  wrong_price: 'Yanlış qiymət',
  wrong_stock: 'Yanlış stok məlumatı',
  spam: 'Spam',
  scam: 'Dələduzluq',
  inappropriate: 'Uyğunsuz məzmun',
  other: 'Digər',
};

const formatReason = (reason: string) => REASON_LABELS[reason] || reason;

const renderStatusBadge = (status: string) => {
  if (status === 'UNDER_REVIEW') {
    return <span className="px-2 py-1 bg-yellow-100 text-yellow-700 text-xs font-bold rounded-lg">Baxışda</span>;
  }
  if (status === 'RESOLVED') {
    return <span className="px-2 py-1 bg-green-100 text-green-700 text-xs font-bold rounded-lg">Həll edilib</span>;
  }
  return <span className="px-2 py-1 bg-red-100 text-red-700 text-xs font-bold rounded-lg">Açıq</span>;
};

export const AdminReports = () => {
  const navigate = useNavigate();
  const { isAuthenticated, user } = useAuth();
  const [reports, setReports] = useState<any[]>([]);
  const [productReports, setProductReports] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState('');
  const [activeTab, setActiveTab] = useState<'STORE' | 'PRODUCT'>('STORE');
  const [suspendModal, setSuspendModal] = useState<{ open: boolean; storeId: number | null }>({
    open: false,
    storeId: null,
  });
  const [suspendReason, setSuspendReason] = useState('');

  const fetchReports = useCallback(async () => {
    setFetchError('');
    const token = localStorage.getItem('azcloth_token');
    try {
      const [storeRes, prodRes] = await Promise.all([
        fetch(`${import.meta.env.VITE_API_URL}/api/admin/reports/`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`${import.meta.env.VITE_API_URL}/api/admin/product-reports/`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);
      if (!storeRes.ok || !prodRes.ok) {
        throw new Error('Şikayətlər yüklənərkən xəta baş verdi.');
      }
      const [storeData, productData] = await Promise.all([storeRes.json(), prodRes.json()]);
      setReports(Array.isArray(storeData) ? storeData : []);
      setProductReports(Array.isArray(productData) ? productData : []);
    } catch (err: any) {
      console.error(err);
      setFetchError(err?.message || 'Şikayətlər yüklənərkən xəta baş verdi.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated || user?.role !== 'ADMIN') {
      navigate('/');
      return;
    }
    let active = true;
    void Promise.resolve().then(() => {
      if (active) fetchReports();
    });
    return () => {
      active = false;
    };
  }, [isAuthenticated, user, navigate, fetchReports]);

  const handleStatusToggle = async (storeId: number, action: 'suspend' | 'activate') => {
    if (action === 'suspend' && !suspendReason) return;

    try {
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/stores/${storeId}/status/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ action, reason: action === 'suspend' ? suspendReason : '' }),
      });

      if (res.ok) {
        setSuspendModal({ open: false, storeId: null });
        setSuspendReason('');
        fetchReports();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleReportAction = async (
    kind: 'store' | 'product',
    reportId: number,
    action: 'review' | 'resolve'
  ) => {
    const url =
      kind === 'store'
        ? `${import.meta.env.VITE_API_URL}/api/admin/reports/${reportId}/action/`
        : `${import.meta.env.VITE_API_URL}/api/admin/product-reports/${reportId}/action/`;
    try {
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ action }),
      });

      if (res.ok) {
        fetchReports();
      }
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) return <div className="p-20 text-center">Yüklənir...</div>;

  return (
    <div className="max-w-7xl mx-auto p-4 sm:p-8">
      <SEO title="Şikayətlər" noindex={true} />
      <div className="flex flex-wrap items-center gap-3 mb-8">
        <div className="w-12 h-12 bg-red-100 text-red-500 rounded-2xl flex items-center justify-center flex-shrink-0">
          <ShieldAlert size={24} />
        </div>
        <div>
          <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900">Şikayətlər</h1>
          <p className="text-gray-500 text-sm">Platforma daxili mağaza və məhsul şikayətləri.</p>
        </div>
        <div className="sm:ml-auto flex flex-wrap gap-3">
          <Link
            to="/admin"
            className="inline-flex items-center gap-2 bg-white border border-gray-200 text-gray-700 font-bold px-4 py-2.5 rounded-xl hover:bg-gray-50 transition text-sm"
          >
            <ArrowLeft size={16} /> Admin Paneli
          </Link>
          <Link
            to="/admin/applications"
            className="inline-flex items-center gap-2 bg-orange-50 text-orange-600 font-bold px-4 py-2.5 rounded-xl hover:bg-orange-100 transition text-sm"
          >
            <Store size={16} /> Müraciətlər
          </Link>
        </div>
      </div>

      {fetchError && (
        <div className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium border border-red-100">
          {fetchError}
        </div>
      )}

      <div className="flex flex-wrap gap-3 mb-6">
        <button
          onClick={() => setActiveTab('STORE')}
          className={`px-6 py-2 rounded-full font-bold text-sm transition ${
            activeTab === 'STORE' ? 'bg-gray-900 text-white' : 'bg-white text-gray-500 hover:bg-gray-100'
          }`}
        >
          Mağaza Şikayətləri ({reports.length})
        </button>
        <button
          onClick={() => setActiveTab('PRODUCT')}
          className={`px-6 py-2 rounded-full font-bold text-sm transition ${
            activeTab === 'PRODUCT' ? 'bg-gray-900 text-white' : 'bg-white text-gray-500 hover:bg-gray-100'
          }`}
        >
          Məhsul Şikayətləri ({productReports.length})
        </button>
      </div>

      <div className="bg-white rounded-3xl shadow-sm border border-gray-100 overflow-hidden">
        {activeTab === 'STORE' ? (
          reports.length === 0 ? (
            <div className="p-12 text-center text-gray-500">Hələ heç bir mağaza şikayəti yoxdur.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left min-w-[820px]">
                <thead className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wider font-bold">
                  <tr>
                    <th className="px-6 py-4">Status</th>
                    <th className="px-6 py-4">Tarix</th>
                    <th className="px-6 py-4">Müştəri</th>
                    <th className="px-6 py-4">Mağaza</th>
                    <th className="px-6 py-4">Səbəb</th>
                    <th className="px-6 py-4">Açıqlama / Sübut</th>
                    <th className="px-6 py-4 text-right">Əməliyyat</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {reports.map((report) => (
                    <tr key={report.id} className="hover:bg-gray-50 transition">
                      <td className="px-6 py-4">{renderStatusBadge(report.status || 'OPEN')}</td>
                      <td className="px-6 py-4 text-sm text-gray-500">
                        {new Date(report.created_at).toLocaleString()}
                      </td>
                      <td className="px-6 py-4 font-medium">{report.user?.username}</td>
                      <td className="px-6 py-4">
                        <Link to={`/store/${report.store?.slug}`} className="font-bold hover:text-orange-500">
                          {report.store?.name}
                        </Link>
                        {report.store?.status === 'SUSPENDED' && (
                          <span className="ml-2 inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-red-100 text-red-800">
                            Dondurulub
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-4 text-sm">{formatReason(report.reason)}</td>
                      <td className="px-6 py-4 text-sm text-gray-600 max-w-xs">
                        <p className="truncate" title={report.description}>
                          {report.description}
                        </p>
                        {report.images && report.images.length > 0 && (
                          <div className="flex gap-1.5 mt-2">
                            {report.images.map((img: any) => (
                              <a
                                key={img.id}
                                href={getImageUrl(img.image)}
                                target="_blank"
                                rel="noopener noreferrer"
                              >
                                <img
                                  src={getImageUrl(img.image)}
                                  alt="Şikayət sübutu"
                                  className="w-10 h-10 object-cover rounded-lg border border-gray-200"
                                />
                              </a>
                            ))}
                          </div>
                        )}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <div className="flex flex-wrap gap-2 justify-end">
                          {report.status !== 'RESOLVED' && (
                            <>
                              {(report.status === 'OPEN' || !report.status) && (
                                <button
                                  onClick={() => handleReportAction('store', report.id, 'review')}
                                  className="text-yellow-600 font-bold text-xs bg-yellow-50 px-3 py-1.5 rounded-lg hover:bg-yellow-100 transition"
                                >
                                  Baxışa götür
                                </button>
                              )}
                              <button
                                onClick={() => handleReportAction('store', report.id, 'resolve')}
                                className="text-green-600 font-bold text-xs bg-green-50 px-3 py-1.5 rounded-lg hover:bg-green-100 transition inline-flex items-center gap-1"
                              >
                                <CheckCircle size={14} /> Həll et
                              </button>
                            </>
                          )}
                          {report.store?.status === 'SUSPENDED' ? (
                            <button
                              onClick={() => handleStatusToggle(report.store.id, 'activate')}
                              className="text-green-600 font-bold text-xs bg-green-50 px-3 py-1.5 rounded-lg hover:bg-green-100 transition inline-flex items-center gap-1"
                            >
                              <CheckCircle size={14} /> Aktivləşdir
                            </button>
                          ) : (
                            <button
                              onClick={() => setSuspendModal({ open: true, storeId: report.store.id })}
                              className="text-red-600 font-bold text-xs bg-red-50 px-3 py-1.5 rounded-lg hover:bg-red-100 transition inline-flex items-center gap-1"
                            >
                              <Ban size={14} /> Dondur
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        ) : productReports.length === 0 ? (
          <div className="p-12 text-center text-gray-500">Hələ heç bir məhsul şikayəti yoxdur.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left min-w-[820px]">
              <thead className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wider font-bold">
                <tr>
                  <th className="px-6 py-4">Status</th>
                  <th className="px-6 py-4">Tarix</th>
                  <th className="px-6 py-4">Müştəri</th>
                  <th className="px-6 py-4">Məhsul</th>
                  <th className="px-6 py-4">Səbəb</th>
                  <th className="px-6 py-4">Açıqlama / Sübut</th>
                  <th className="px-6 py-4 text-right">Əməliyyat</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {productReports.map((report) => (
                  <tr key={report.id} className="hover:bg-gray-50 transition">
                    <td className="px-6 py-4">{renderStatusBadge(report.status)}</td>
                    <td className="px-6 py-4 text-sm text-gray-500">
                      {new Date(report.created_at).toLocaleString()}
                    </td>
                    <td className="px-6 py-4 font-medium">{report.reporter?.username}</td>
                    <td className="px-6 py-4">
                      {report.product_slug ? (
                        <Link
                          to={`/product/${report.product_slug}`}
                          className="font-bold text-gray-900 hover:text-orange-500 transition block"
                        >
                          {report.product_name || report.product_slug}
                        </Link>
                      ) : (
                        <span className="font-bold text-gray-900">{report.product_name || '-'}</span>
                      )}
                      {report.store_name && <span className="text-xs text-gray-400">{report.store_name}</span>}
                    </td>
                    <td className="px-6 py-4 text-sm">{formatReason(report.reason)}</td>
                    <td className="px-6 py-4 text-sm text-gray-600 max-w-xs">
                      <p className="truncate" title={report.description}>
                        {report.description}
                      </p>
                      {report.images && report.images.length > 0 && (
                        <div className="flex gap-1.5 mt-2">
                          {report.images.map((img: any) => (
                            <a
                              key={img.id}
                              href={getImageUrl(img.image)}
                              target="_blank"
                              rel="noopener noreferrer"
                            >
                              <img
                                src={getImageUrl(img.image)}
                                alt="Məhsul şikayəti sübutu"
                                className="w-10 h-10 object-cover rounded-lg border border-gray-200"
                              />
                            </a>
                          ))}
                        </div>
                      )}
                    </td>
                    <td className="px-6 py-4 text-right">
                      {report.status !== 'RESOLVED' && (
                        <div className="flex gap-2 justify-end">
                          {report.status === 'OPEN' && (
                            <button
                              onClick={() => handleReportAction('product', report.id, 'review')}
                              className="text-yellow-600 font-bold text-sm bg-yellow-50 px-3 py-1.5 rounded-lg hover:bg-yellow-100 transition"
                            >
                              Baxışa götür
                            </button>
                          )}
                          <button
                            onClick={() => handleReportAction('product', report.id, 'resolve')}
                            className="text-green-600 font-bold text-sm bg-green-50 px-3 py-1.5 rounded-lg hover:bg-green-100 transition inline-flex items-center gap-1"
                          >
                            <CheckCircle size={16} /> Həll et
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {suspendModal.open && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-3xl p-8 max-w-md w-full shadow-2xl">
            <h2 className="font-serif text-2xl font-bold mb-2 text-center text-red-600">Mağazanı Dondur</h2>
            <p className="text-gray-500 text-sm mb-6 text-center">
              Mağazanı dondurmaq onun bütün məhsullarını sistemdən gizlədəcək. Zəhmət olmasa səbəb qeyd edin.
            </p>
            <textarea
              value={suspendReason}
              onChange={(e) => setSuspendReason(e.target.value)}
              className="w-full bg-gray-50 border border-gray-200 rounded-xl p-4 outline-none focus:border-red-500 mb-6 h-32 resize-none"
              placeholder="Dondurulma səbəbini (qayda pozuntusunu) buraya yazın..."
              required
            ></textarea>
            <div className="flex gap-3">
              <button
                onClick={() => setSuspendModal({ open: false, storeId: null })}
                className="flex-1 bg-gray-100 text-gray-700 font-bold py-3 rounded-xl hover:bg-gray-200 transition"
              >
                Ləğv et
              </button>
              <button
                onClick={() => suspendModal.storeId && handleStatusToggle(suspendModal.storeId, 'suspend')}
                disabled={!suspendReason.trim()}
                className="flex-1 bg-red-600 text-white font-bold py-3 rounded-xl hover:bg-red-700 transition disabled:opacity-50"
              >
                Təsdiqlə
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
