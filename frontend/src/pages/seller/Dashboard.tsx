import { useCallback, useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Eye, Shirt, X, FileSpreadsheet, Share2, CheckCircle, AlertTriangle } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { SellerLayout } from '../../components/SellerLayout';
import {
  ApplicationStatusCard,
  type StoreApplicationEntry,
} from '../../components/seller/ApplicationStatusCard';

const STATUS_LABELS: Record<string, string> = {
  PUBLISHED: 'Dərc edilib',
  DRAFT: 'Qaralama',
};

const StatusPill = ({ status }: { status: string }) => (
  <span
    className={`flex-shrink-0 whitespace-nowrap px-3 py-1 rounded-full text-xs font-bold ${
      status === 'PUBLISHED' ? 'bg-green-100 text-green-600' : 'bg-gray-100 text-gray-600'
    }`}
  >
    {STATUS_LABELS[status] ?? status}
  </span>
);

export const Dashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [products, setProducts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showExcelModal, setShowExcelModal] = useState(false);
  const [importing, setImporting] = useState(false);
  const [importError, setImportError] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [storeStatus, setStoreStatus] = useState('');
  const [application, setApplication] = useState<StoreApplicationEntry[]>([]);
  const [statusLoaded, setStatusLoaded] = useState(false);

  const fetchStoreStatus = useCallback(async () => {
    const token = localStorage.getItem('azcloth_token');
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/store/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        setStoreStatus(typeof data.status === 'string' ? data.status : '');
        setApplication(Array.isArray(data.application) ? data.application : []);
      }
    } catch (err) {
      console.error('API error:', err);
    } finally {
      setStatusLoaded(true);
    }
  }, []);

  const fetchProducts = useCallback(async () => {
    const token = localStorage.getItem('azcloth_token');
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/products/`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      const data = await res.json();
      if (Array.isArray(data)) {
        setProducts(data);
      } else if (data.results && Array.isArray(data.results)) {
        setProducts(data.results);
      } else {
        setProducts([]);
      }
    } catch (err) {
      console.error('API error:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!user || user.role !== 'SELLER') {
      navigate('/login');
      return;
    }
    let active = true;
    void Promise.resolve().then(() => {
      if (active) {
        fetchProducts();
        fetchStoreStatus();
      }
    });
    return () => {
      active = false;
    };
  }, [user, navigate, fetchProducts, fetchStoreStatus]);

  // Product actions stay hidden until the store is approved (the API rejects them anyway).
  const inReview = ['PENDING_EMAIL', 'PENDING', 'REJECTED'].includes(storeStatus);
  const showActions = statusLoaded && !inReview;

  return (
    <SellerLayout>
      <SEO title="Satıcı Paneli" noindex={true} />
      <div className="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-4 mb-8">
        <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900">Məhsullarım</h1>
        {showActions && (
        <div className="flex flex-wrap gap-3">
          {user?.store_slug && (
            <>
              <button
                type="button"
                onClick={async () => {
                  const storeUrl = `${window.location.origin}/store/${user.store_slug}`;
                  if (navigator.share) {
                    try {
                      await navigator.share({
                        title: 'Mənim Mağazam - AzCloth',
                        url: storeUrl,
                      });
                    } catch (err) {
                      console.error('Share error:', err);
                    }
                  } else {
                    try {
                      await navigator.clipboard.writeText(storeUrl);
                      setBanner({ type: 'success', text: 'Mağazanızın linki kopyalandı!' });
                    } catch (err) {
                      console.error(err);
                    }
                  }
                }}
                className="bg-white border border-gray-200 text-blue-600 font-bold px-4 py-2.5 rounded-xl hover:bg-blue-50 hover:border-blue-300 transition shadow-sm flex items-center gap-2 text-sm"
              >
                <Share2 size={16} /> Paylaş
              </button>
              <button
                type="button"
                onClick={() => window.open(`/store/${user.store_slug}`, '_blank')}
                className="bg-white border border-gray-200 text-gray-700 font-bold px-4 py-2.5 rounded-xl hover:bg-gray-50 hover:border-gray-300 transition shadow-sm flex items-center gap-2 text-sm"
              >
                <Eye size={16} /> Müştəri gözündən gör
              </button>
            </>
          )}

          <button
            type="button"
            onClick={() => {
              setImportError(null);
              setShowExcelModal(true);
            }}
            className="bg-green-500 text-white font-bold px-4 py-2.5 rounded-xl hover:bg-green-600 transition shadow-sm cursor-pointer flex items-center gap-2 text-sm"
          >
            <FileSpreadsheet size={16} /> Excel İlə Yüklə
          </button>

          <button
            type="button"
            onClick={() => navigate('/seller/products/new')}
            className="bg-orange-500 text-white font-bold px-5 py-2.5 rounded-xl hover:bg-orange-600 transition shadow-sm shadow-orange-200 text-sm"
          >
            + Yeni Məhsul
          </button>
        </div>
        )}
      </div>

      <ApplicationStatusCard status={storeStatus} application={application}>
        {storeStatus === 'REJECTED' && (
          <button
            type="button"
            onClick={() => navigate('/seller/settings')}
            className="w-full sm:w-auto min-h-12 bg-orange-500 text-white font-bold px-6 rounded-xl hover:bg-orange-600 transition shadow-sm shadow-orange-200"
          >
            Məlumatları düzəlt
          </button>
        )}
      </ApplicationStatusCard>

      {banner && (
        <div
          className={`mb-6 p-4 rounded-xl font-medium flex items-center justify-between gap-2 text-sm ${
            banner.type === 'success' ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-600'
          }`}
        >
          <span className="flex items-center gap-2">
            {banner.type === 'success' ? <CheckCircle size={18} /> : <AlertTriangle size={18} />}
            {banner.text}
          </span>
          <button type="button" onClick={() => setBanner(null)} className="text-current opacity-70 hover:opacity-100">
            <X size={16} />
          </button>
        </div>
      )}

      <div className="bg-white rounded-3xl border border-gray-100 p-4 sm:p-8 shadow-sm">
        {loading ? (
          <p className="text-gray-500 text-center py-10">Yüklənir...</p>
        ) : products.length === 0 ? (
          <div className="text-center py-20">
            <div className="text-gray-300 flex justify-center mb-4">
              <Shirt size={48} />
            </div>
            <p className="text-gray-500 font-medium">
              {inReview
                ? 'Mağazanız təsdiqləndikdən sonra məhsul əlavə edə bilərsiniz.'
                : 'Hələ heç bir məhsulunuz yoxdur.'}
            </p>
          </div>
        ) : (
          <>
          {/* Phones: one card per product so status and the edit button are always visible */}
          <ul className="md:hidden divide-y divide-gray-100">
            {products.map((p: any) => (
              <li key={p.id} className="py-4 first:pt-0 last:pb-0">
                <div className="flex items-start justify-between gap-3">
                  <p className="font-bold text-gray-900 break-words min-w-0">{p.name}</p>
                  <StatusPill status={p.status} />
                </div>
                <p className="mt-1 text-sm text-gray-500">
                  {p.category?.name && <>{p.category.name} · </>}
                  <span className="font-medium text-gray-900">{p.base_price} ₼</span>
                </p>
                <button
                  type="button"
                  onClick={() => navigate(`/seller/products/${p.id}/edit`)}
                  className="mt-3 w-full min-h-11 rounded-xl border border-orange-200 text-orange-500 font-bold hover:bg-orange-50 transition"
                >
                  Düzəliş Et
                </button>
              </li>
            ))}
          </ul>
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full text-left border-collapse min-w-[600px]">
              <thead>
                <tr className="border-b border-gray-100 text-sm text-gray-400">
                  <th className="pb-4 font-bold uppercase tracking-wider">Məhsul</th>
                  <th className="pb-4 font-bold uppercase tracking-wider">Kateqoriya</th>
                  <th className="pb-4 font-bold uppercase tracking-wider">Baza Qiyməti</th>
                  <th className="pb-4 font-bold uppercase tracking-wider">Status</th>
                  <th className="pb-4 font-bold uppercase tracking-wider text-right">Əməliyyat</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p: any) => (
                  <tr key={p.id} className="border-b border-gray-50 hover:bg-gray-50/50 transition">
                    <td className="py-4 font-bold text-gray-900">{p.name}</td>
                    <td className="py-4 text-gray-600">{p.category?.name || '-'}</td>
                    <td className="py-4 font-medium">{p.base_price} ₼</td>
                    <td className="py-4">
                      <StatusPill status={p.status} />
                    </td>
                    <td className="py-4 text-right">
                      <button
                        type="button"
                        onClick={() => navigate(`/seller/products/${p.id}/edit`)}
                        className="text-orange-500 font-bold hover:underline"
                      >
                        Düzəliş Et
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </>
        )}
      </div>

      {/* Excel Upload Modal */}
      {showExcelModal && showActions && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl p-6 sm:p-8 max-w-lg w-full shadow-2xl relative">
            <button
              type="button"
              onClick={() => setShowExcelModal(false)}
              className="absolute top-6 right-6 text-gray-400 hover:text-gray-900 transition"
            >
              <X size={24} />
            </button>

            <div className="flex items-center gap-4 mb-6">
              <div className="w-12 h-12 bg-green-100 rounded-2xl flex items-center justify-center text-green-600">
                <FileSpreadsheet size={24} />
              </div>
              <h2 className="font-serif text-2xl font-bold text-gray-900">Excel ilə Yükləmə</h2>
            </div>

            <div className="space-y-4 text-gray-600 mb-6">
              <p>Toplu məhsul əlavə etmək üçün Excel (.xlsx, max 5MB / 1000 sətir) faylından istifadə edin.</p>

              {importError && (
                <div className="p-4 bg-red-50 text-red-700 rounded-xl text-sm font-medium border border-red-200 flex items-start gap-2">
                  <AlertTriangle size={18} className="flex-shrink-0 mt-0.5" />
                  <span>{importError}</span>
                </div>
              )}

              <div className="bg-gray-50 p-5 rounded-2xl border border-gray-100">
                <h3 className="font-bold text-gray-900 mb-3">Sütun Qaydası:</h3>
                <ul className="list-disc pl-5 space-y-2 text-sm">
                  <li><span className="font-bold text-gray-900">Name</span> (Məcburi): Məhsulun adı</li>
                  <li><span className="font-bold text-gray-900">Category</span> (Məcburi): Kateqoriya (məs: Köynəklər)</li>
                  <li>
                    <span className="font-bold text-gray-900">Size</span> (Məcburi): Hərf ölçüləri (S, M, L, XL, Standart) və ya ayaqqabı/rəqəm ölçüləri (36–48)
                  </li>
                  <li><span className="font-bold text-gray-900">Stock</span> (Məcburi): Anbar sayı (&gt;= 0)</li>
                  <li><span className="font-bold text-gray-900">Price</span> (Məcburi): Qiymət AZN (&gt; 0, məs: 29.90)</li>
                  <li><span className="font-bold text-gray-900">Color, Description</span> (İstəyə bağlı)</li>
                </ul>
              </div>

              <div className="bg-orange-50 text-orange-800 p-4 rounded-xl text-sm border border-orange-100">
                <span className="font-bold">Qeyd:</span> Eyni adda olan sətirlər tək bir məhsulun variantları kimi qruplaşdırılacaq və ilkin olaraq <strong>DRAFT</strong> statusunda yaradılacaq.
              </div>
            </div>

            <label className="w-full bg-green-500 text-white font-bold py-4 rounded-xl hover:bg-green-600 transition shadow-sm cursor-pointer flex items-center justify-center gap-2">
              <FileSpreadsheet size={20} /> {importing ? 'Yüklənir...' : 'Faylı Seç və Davam Et'}
              <input
                type="file"
                accept=".xlsx"
                disabled={importing}
                className="hidden"
                onChange={async (e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;

                  setImporting(true);
                  setImportError(null);
                  const formData = new FormData();
                  formData.append('file', file);

                  try {
                    const token = localStorage.getItem('azcloth_token');
                    const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/products/bulk_import/`, {
                      method: 'POST',
                      headers: {
                        Authorization: `Bearer ${token}`,
                      },
                      body: formData,
                    });

                    const data = await res.json().catch(() => ({}));
                    if (res.ok) {
                      setBanner({ type: 'success', text: data.message || 'Məhsullar uğurla əlavə edildi.' });
                      setShowExcelModal(false);
                      await fetchProducts();
                    } else {
                      setImportError(data.error || data.detail || 'Fayl yüklənərkən xəta baş verdi.');
                    }
                  } catch (err) {
                    console.error(err);
                    setImportError('Fayl göndərilərkən şəbəkə xətası baş verdi.');
                  } finally {
                    setImporting(false);
                    e.target.value = '';
                  }
                }}
              />
            </label>
          </div>
        </div>
      )}
    </SellerLayout>
  );
};
