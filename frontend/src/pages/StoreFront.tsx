import { useCallback, useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ProductCard } from '../components/ProductCard';
import { Link2, Phone, MapPin, Star, AlertTriangle, X, ChevronRight, RefreshCw } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { SEO } from '../components/SEO';
import { cleanWhatsAppPhone, fallbackToPlaceholder, getImageUrl, isSafeHttpUrl, PLACEHOLDER_IMAGE, truncateMeta } from '../utils/url';
import { formatAzPhone } from '../utils/phone';

const FALLBACK_COVER = PLACEHOLDER_IMAGE;

export const StoreFront = () => {
  const { slug } = useParams();
  const { user } = useAuth();
  const [store, setStore] = useState<any>(null);
  const [products, setProducts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [fetchError, setFetchError] = useState(false);

  // Report state
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [reportReason, setReportReason] = useState('');
  const [reportDesc, setReportDesc] = useState('');
  const [reportImages, setReportImages] = useState<File[]>([]);
  const [reportImagePreviews, setReportImagePreviews] = useState<string[]>([]);
  const [submittingReport, setSubmittingReport] = useState(false);
  const [reportSuccess, setReportSuccess] = useState(false);
  const [reportError, setReportError] = useState('');

  const loadStore = useCallback(async () => {
    if (!slug) return;
    setLoading(true);
    setNotFound(false);
    setFetchError(false);

    try {
      const storeRes = await fetch(`${import.meta.env.VITE_API_URL}/api/stores/${encodeURIComponent(slug)}/`);
      if (storeRes.status === 404) {
        setStore(null);
        setNotFound(true);
        return;
      }
      if (!storeRes.ok) {
        throw new Error(`HTTP ${storeRes.status}`);
      }

      const data = await storeRes.json();
      setStore(data);

      if (data && data.id) {
        const prodRes = await fetch(
          `${import.meta.env.VITE_API_URL}/api/products/?store=${encodeURIComponent(slug)}`
        );
        if (prodRes.ok) {
          const pData = await prodRes.json();
          const arr = pData.results || pData;
          setProducts(Array.isArray(arr) ? arr : []);
        } else {
          setProducts([]);
        }
      }
    } catch (err) {
      console.error('StoreFront load error:', err);
      setFetchError(true);
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    let active = true;
    void Promise.resolve().then(() => {
      if (active) loadStore();
    });
    return () => {
      active = false;
    };
  }, [loadStore]);

  if (loading) return <div className="p-20 text-center font-bold">Yüklənir...</div>;

  if (fetchError) {
    return (
      <div className="max-w-xl mx-auto my-20 p-10 bg-white rounded-3xl border border-gray-100 text-center shadow-sm">
        <SEO title="Yükləmə xətası" />
        <p className="text-gray-700 font-bold mb-4">Mağaza məlumatlarını yükləmək mümkün olmadı.</p>
        <button
          onClick={loadStore}
          className="inline-flex items-center gap-2 bg-gray-900 text-white font-bold px-6 py-3 rounded-xl hover:bg-gray-800 transition"
        >
          <RefreshCw size={16} /> Yenidən cəhd et
        </button>
      </div>
    );
  }

  if (notFound || !store || !store.id) {
    return (
      <div className="p-20 text-center font-bold text-red-500">
        <SEO title="Mağaza tapılmadı" noindex={true} />
        Mağaza tapılmadı və ya dayandırılıb.
      </div>
    );
  }

  const handleReportSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmittingReport(true);
    setReportError('');
    try {
      const token = localStorage.getItem('azcloth_token');
      const formData = new FormData();
      formData.append('reason', reportReason);
      formData.append('description', reportDesc);
      reportImages.forEach((img) => {
        formData.append('images', img);
      });

      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/stores/${store.id}/report/`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });
      if (res.ok) {
        setReportSuccess(true);
        setTimeout(() => setReportModalOpen(false), 2000);
      } else {
        const errData = await res.json().catch(() => ({}));
        setReportError(errData.error || 'Şikayət göndərilə bilmədi.');
      }
    } catch (err) {
      console.error(err);
      setReportError('Şəbəkə xətası baş verdi.');
    } finally {
      setSubmittingReport(false);
    }
  };

  const fallbackLogo = 'https://api.dicebear.com/9.x/initials/svg?seed=' + encodeURIComponent(store.name);
  const coverImage = getImageUrl(store.cover_image, FALLBACK_COVER);
  const logoImage = getImageUrl(store.logo, fallbackLogo);
  const safeInstagram = isSafeHttpUrl(store.instagram_url);
  const safeTiktok = isSafeHttpUrl(store.tiktok_url);
  const cleanWhatsapp = cleanWhatsAppPhone(store.whatsapp_number);
  const whatsappHref = cleanWhatsapp
    ? `https://wa.me/${cleanWhatsapp}?text=${encodeURIComponent(`Salam, AzCloth-da ${store.name} mağazasından məhsullarınızla maraqlanıram.`)}`
    : null;

  const renderBreadcrumbBar = (dark = false) => (
    <nav
      aria-label="Breadcrumb"
      className={`flex items-center gap-2 text-xs font-medium flex-wrap ${
        dark ? 'text-gray-300' : 'text-gray-500'
      }`}
    >
      <Link to="/" className={dark ? 'hover:text-white transition' : 'hover:text-orange-500 transition'}>
        Ana Səhifə
      </Link>
      <ChevronRight size={14} />
      <Link to="/stores" className={dark ? 'hover:text-white transition' : 'hover:text-orange-500 transition'}>
        Mağazalar
      </Link>
      <ChevronRight size={14} />
      <span className={dark ? 'text-white font-bold' : 'text-gray-900 font-bold'}>{store.name}</span>
    </nav>
  );

  const renderContactDetails = (dark = false) => {
    if (!store.address && !store.phone && !safeTiktok) return null;
    const textCls = dark ? 'text-gray-300' : 'text-gray-600';
    return (
      <div className={`flex flex-wrap items-center gap-4 mt-4 text-sm ${textCls}`}>
        {store.address && (
          <span className="inline-flex items-center gap-1.5">
            <MapPin size={15} className="text-orange-500 flex-shrink-0" />
            {store.address}
          </span>
        )}
        {store.phone && (
          <a href={`tel:${store.phone}`} className="inline-flex items-center gap-1.5 hover:underline">
            <Phone size={15} className="text-orange-500 flex-shrink-0" />
            {formatAzPhone(store.phone)}
          </a>
        )}
        {safeTiktok && (
          <a href={safeTiktok} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 hover:underline">
            <Link2 size={15} className="text-orange-500 flex-shrink-0" />
            TikTok
          </a>
        )}
      </div>
    );
  };

  // Modern Theme
  const renderModern = () => (
    <div className="bg-gray-50 min-h-screen">
      <div className="relative h-64 md:h-80 w-full">
        <img
          src={coverImage}
          alt={`${store.name} mağaza üzlüyü`}
          width={1280}
          height={320}
          className="w-full h-full object-cover"
          onError={fallbackToPlaceholder}
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent"></div>
      </div>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 relative -mt-20">
        <div className="bg-white rounded-3xl p-6 sm:p-8 shadow-xl flex flex-col md:flex-row gap-8 items-start md:items-center">
          <img
            src={logoImage}
            alt={`${store.name} loqosu`}
            width={128}
            height={128}
            className="w-28 h-28 sm:w-32 sm:h-32 rounded-2xl shadow-lg border-4 border-white bg-white object-cover"
            onError={(e) => {
              if (e.currentTarget.src !== fallbackLogo) e.currentTarget.src = fallbackLogo;
            }}
          />
          <div className="flex-1">
            <div className="mb-3">{renderBreadcrumbBar()}</div>
            <h1 className="text-3xl sm:text-4xl font-bold text-gray-900 tracking-tight mb-2">{store.name}</h1>
            <p className="text-gray-600 max-w-2xl">
              {store.description || 'Bu mağaza haqqında məlumat daxil edilməyib.'}
            </p>
            {renderContactDetails()}
          </div>
          <div className="flex flex-col gap-3 min-w-[200px] w-full md:w-auto">
            <div className="flex items-center gap-2 text-gray-700 bg-gray-100 px-4 py-2 rounded-xl font-medium">
              <Star className="text-orange-500" size={18} fill="currentColor" /> {store.avg_rating?.toFixed(1) || 0} Reytinq
            </div>
            {safeInstagram && (
              <a
                href={safeInstagram}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 text-pink-600 bg-pink-50 hover:bg-pink-100 transition px-4 py-2 rounded-xl font-medium"
              >
                <Link2 size={18} /> Instagram
              </a>
            )}
            {whatsappHref && (
              <a
                href={whatsappHref}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 text-green-600 bg-green-50 hover:bg-green-100 transition px-4 py-2 rounded-xl font-medium"
              >
                <Phone size={18} /> {formatAzPhone(store.whatsapp_number)}
              </a>
            )}
          </div>
        </div>

        <div className="mt-12 mb-20">
          <h2 className="text-2xl font-bold text-gray-900 mb-8">Kolleksiya ({products.length})</h2>
          <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-x-3 gap-y-6 sm:gap-8">
            {products.map((p, index) => (
              <ProductCard key={p.id} product={p} priority={index < 4} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );

  // Minimal Theme
  const renderMinimal = () => (
    <div className="bg-white min-h-screen">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-8">{renderBreadcrumbBar()}</div>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 md:py-16 flex flex-col md:flex-row gap-12 items-center">
        <div className="w-full md:w-1/3">
          <div className="aspect-[4/5] overflow-hidden rounded-sm relative">
            <img
              src={coverImage}
              alt={`${store.name} mağaza üzlüyü`}
              width={600}
              height={750}
              className="w-full h-full object-cover grayscale hover:grayscale-0 transition duration-1000"
              onError={fallbackToPlaceholder}
            />
            <div className="absolute inset-0 border border-black/10"></div>
          </div>
        </div>
        <div className="w-full md:w-2/3 flex flex-col">
          <img
            src={logoImage}
            alt={`${store.name} loqosu`}
            width={80}
            height={80}
            className="w-20 h-20 rounded-full object-cover mb-6 border border-gray-200 p-1"
            onError={(e) => {
              if (e.currentTarget.src !== fallbackLogo) e.currentTarget.src = fallbackLogo;
            }}
          />
          <h1 className="text-4xl sm:text-5xl font-light text-gray-900 tracking-widest uppercase mb-6">{store.name}</h1>
          <p className="text-gray-500 font-light text-lg leading-relaxed max-w-2xl mb-6">
            {store.description || 'Minimalist dizayn və xüsusi kolleksiya.'}
          </p>
          {renderContactDetails()}

          <div className="flex flex-wrap gap-6 text-sm tracking-widest uppercase font-medium mt-8">
            <div className="flex items-center gap-2 border-b border-black pb-1">
              <Star size={16} /> {store.avg_rating?.toFixed(1) || 0} Reytinq
            </div>
            {whatsappHref && (
              <a
                href={whatsappHref}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 border-b border-black pb-1 hover:text-gray-500 transition"
              >
                <Phone size={16} /> Əlaqə
              </a>
            )}
            {safeInstagram && (
              <a
                href={safeInstagram}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 border-b border-black pb-1 hover:text-gray-500 transition"
              >
                <Link2 size={16} /> Instagram
              </a>
            )}
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-12 border-t border-gray-100">
        <div className="flex justify-between items-end mb-10">
          <h2 className="text-sm font-bold tracking-widest uppercase text-gray-400">Yeni Kolleksiya</h2>
          <span className="text-sm text-gray-400">{products.length} məhsul</span>
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-x-3 gap-y-6 sm:gap-x-8 sm:gap-y-16">
          {products.map((p, index) => (
            <ProductCard key={p.id} product={p} priority={index < 4} />
          ))}
        </div>
      </div>
    </div>
  );

  // Boutique Theme
  const renderBoutique = () => (
    <div className="bg-[#FAF7F2] min-h-screen font-serif">
      <div className="relative h-[50vh] min-h-[400px] w-full">
        <img
          src={coverImage}
          alt={`${store.name} mağaza üzlüyü`}
          width={1280}
          height={400}
          className="w-full h-full object-cover"
          onError={fallbackToPlaceholder}
        />
        <div className="absolute inset-0 bg-[#FAF7F2]/40 backdrop-blur-sm"></div>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-6">
          <div className="mb-4">{renderBreadcrumbBar()}</div>
          <div className="bg-white/80 p-8 rounded-full shadow-2xl backdrop-blur-md mb-6 border border-rose-100">
            <img
              src={logoImage}
              alt={`${store.name} loqosu`}
              width={96}
              height={96}
              className="w-24 h-24 rounded-full object-cover"
              onError={(e) => {
                if (e.currentTarget.src !== fallbackLogo) e.currentTarget.src = fallbackLogo;
              }}
            />
          </div>
          <h1 className="text-4xl sm:text-5xl md:text-7xl text-rose-950 mb-4 drop-shadow-sm">{store.name}</h1>
          <div className="flex items-center gap-4 text-rose-900/80 font-medium tracking-widest text-sm uppercase">
            <span>Boutique</span>
            <span>•</span>
            <span className="flex items-center gap-1">
              <Star size={14} fill="currentColor" /> {store.avg_rating?.toFixed(1) || 0}
            </span>
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-16 text-center">
        <p className="text-rose-950/70 text-xl leading-loose italic mb-6">
          "{store.description || 'Bizim hər bir geyimimiz xüsusi diqqət və zövqlə seçilir.'}"
        </p>
        <div className="flex justify-center mb-8 font-sans">{renderContactDetails()}</div>
        <div className="flex justify-center gap-4 sm:gap-6 flex-wrap font-sans">
          {whatsappHref && (
            <a
              href={whatsappHref}
              target="_blank"
              rel="noopener noreferrer"
              className="px-8 py-3 bg-rose-900 text-rose-50 rounded-full hover:bg-rose-950 transition tracking-wider text-sm"
            >
              Bizimlə Əlaqə
            </a>
          )}
          {safeInstagram && (
            <a
              href={safeInstagram}
              target="_blank"
              rel="noopener noreferrer"
              className="px-8 py-3 bg-white border border-rose-200 text-rose-900 rounded-full hover:bg-rose-50 transition tracking-wider text-sm"
            >
              Instagram
            </a>
          )}
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-12 font-sans">
        <h2 className="font-serif text-3xl text-center text-rose-950 mb-12">Eksklüziv Məhsullar</h2>
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-x-3 gap-y-6 sm:gap-10">
          {products.map((p, index) => (
            <ProductCard key={p.id} product={p} priority={index < 3} />
          ))}
        </div>
      </div>
    </div>
  );

  // Classic Theme
  const renderClassic = () => (
    <div className="bg-[#f4f4f4] min-h-screen">
      <div className="bg-[#1a202c] text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-auto min-h-[20rem] py-8 relative flex flex-col justify-between">
          <div className="absolute inset-0 opacity-30">
            <img
              src={coverImage}
              alt={`${store.name} mağaza üzlüyü`}
              width={1280}
              height={500}
              className="w-full h-full object-cover"
              onError={fallbackToPlaceholder}
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#1a202c] via-[#1a202c]/50 to-transparent"></div>
          </div>

          <div className="relative z-10 mb-6">{renderBreadcrumbBar(true)}</div>

          <div className="relative z-10 flex flex-col md:flex-row items-center md:items-end gap-6 w-full text-center md:text-left">
            <img
              src={logoImage}
              alt={`${store.name} loqosu`}
              width={128}
              height={128}
              className="w-28 h-28 sm:w-32 sm:h-32 rounded-lg border-4 border-[#1a202c] shadow-xl object-cover bg-white"
              onError={(e) => {
                if (e.currentTarget.src !== fallbackLogo) e.currentTarget.src = fallbackLogo;
              }}
            />
            <div className="flex-1">
              <h1 className="text-4xl md:text-5xl font-bold font-serif mb-2 tracking-wide">{store.name}</h1>
              <p className="text-gray-300 max-w-2xl text-lg">
                {store.description || 'Keyfiyyət və güvənin ünvanı.'}
              </p>
              {renderContactDetails(true)}
            </div>
            <div className="flex flex-row md:flex-col gap-3 mt-4 md:mt-0">
              <div className="flex items-center gap-2 bg-white/10 px-4 py-2 rounded border border-white/20">
                <Star className="text-yellow-500" size={16} fill="currentColor" />
                <span className="font-bold">{store.avg_rating?.toFixed(1) || 0}</span>
              </div>
              {whatsappHref && (
                <a
                  href={whatsappHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-2 bg-white/10 px-4 py-2 rounded border border-white/20 hover:bg-white/20 transition"
                >
                  <Phone size={16} /> <span>Əlaqə</span>
                </a>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-16">
        <div className="bg-white p-6 sm:p-8 rounded-xl shadow-sm border border-gray-200 mb-12 flex flex-wrap gap-4 justify-between items-center">
          <h2 className="text-2xl font-bold text-gray-900 border-l-4 border-[#1a202c] pl-4">
            Bütün Məhsullar ({products.length})
          </h2>
          {safeInstagram && (
            <a
              href={safeInstagram}
              target="_blank"
              rel="noopener noreferrer"
              className="text-gray-500 hover:text-[#1a202c] font-medium flex items-center gap-2"
            >
              <Link2 size={18} /> Bizi izləyin
            </a>
          )}
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-x-3 gap-y-6 sm:gap-6">
          {products.map((p, index) => (
            <ProductCard key={p.id} product={p} priority={index < 4} />
          ))}
        </div>
      </div>
    </div>
  );

  const renderTheme = () => {
    if (store.theme === 'minimal') return renderMinimal();
    if (store.theme === 'boutique') return renderBoutique();
    if (store.theme === 'classic') return renderClassic();
    return renderModern();
  };

  const storeOgImage = store.cover_image
    ? getImageUrl(store.cover_image, FALLBACK_COVER)
    : store.logo
      ? getImageUrl(store.logo, fallbackLogo)
      : undefined;

  const storeDescription =
    store.description && store.description.trim().length >= 30
      ? truncateMeta(`${store.name}: ${store.description} (${products.length} məhsul)`, 158)
      : `${store.name} mağazasının AzCloth kataloqu: ${products.length} aktiv məhsul, ölçülər və qiymətlər. Birbaşa WhatsApp-da yazın.`;

  const breadcrumbs = [
    { name: 'Ana Səhifə', url: '/' },
    { name: 'Mağazalar', url: '/stores' },
    { name: store.name, url: `/store/${store.slug}` },
  ];

  return (
    <>
      <SEO
        title={store.name}
        description={storeDescription}
        ogImage={storeOgImage}
        type="website"
        store={store}
        breadcrumbs={breadcrumbs}
      />
      {renderTheme()}

      {user?.role === 'BUYER' && (
        <button
          onClick={() => setReportModalOpen(true)}
          className="fixed bottom-6 left-6 bg-red-50 text-red-600 font-bold px-4 py-3 rounded-2xl shadow-lg border border-red-100 flex items-center gap-2 hover:bg-red-100 transition z-40 text-sm"
        >
          <AlertTriangle size={18} /> Mağazanı Şikayət Et
        </button>
      )}

      {/* Report Modal */}
      {reportModalOpen && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-3xl p-8 w-full max-w-md relative shadow-2xl">
            <button
              onClick={() => setReportModalOpen(false)}
              className="absolute top-6 right-6 text-gray-400 hover:text-gray-900"
            >
              <X size={24} />
            </button>

            {reportSuccess ? (
              <div className="text-center py-12">
                <div className="w-20 h-20 bg-green-100 text-green-500 rounded-full flex items-center justify-center mx-auto mb-6">
                  <AlertTriangle size={40} />
                </div>
                <h2 className="text-2xl font-bold text-gray-900 mb-2">Şikayət Göndərildi</h2>
                <p className="text-gray-500">Təşəkkür edirik. Adminlərimiz qısa zamanda incələyəcək.</p>
              </div>
            ) : (
              <>
                <div className="flex items-center gap-3 mb-2">
                  <div className="w-10 h-10 bg-red-50 text-red-500 rounded-full flex items-center justify-center">
                    <AlertTriangle size={20} />
                  </div>
                  <h2 className="text-2xl font-bold text-gray-900">Şikayət Et</h2>
                </div>
                <p className="text-sm text-gray-500 mb-6">
                  <strong className="text-gray-900">{store.name}</strong> mağazası haqqında şikayətinizi qeyd edin. Adminlərimiz qısa zamanda incələyəcək.
                </p>

                {reportError && (
                  <div className="mb-4 p-3 bg-red-50 text-red-600 rounded-xl text-sm font-medium">{reportError}</div>
                )}

                <form onSubmit={handleReportSubmit} className="flex flex-col gap-5">
                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Səbəb</label>
                    <select
                      value={reportReason}
                      onChange={(e) => setReportReason(e.target.value)}
                      className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-red-500 transition"
                      required
                    >
                      <option value="">Seçin...</option>
                      <option value="scam">Dələduzluq (Scam)</option>
                      <option value="inappropriate">Təhqiramiz davranış</option>
                      <option value="fake_product">Saxta / Replik məhsullar</option>
                      <option value="other">Digər</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Əlavə Açıqlama</label>
                    <textarea
                      value={reportDesc}
                      onChange={(e) => setReportDesc(e.target.value)}
                      rows={3}
                      className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-red-500 transition resize-none"
                      placeholder="Problemi detallı yazın..."
                      required
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">
                      Şəkillər / Sübutlar (İstəyə bağlı)
                    </label>
                    <input
                      type="file"
                      multiple
                      accept="image/*"
                      onChange={(e) => {
                        if (e.target.files) {
                          const files = Array.from(e.target.files);
                          setReportImages((prev) => [...prev, ...files]);
                          setReportImagePreviews((prev) => [...prev, ...files.map((f) => URL.createObjectURL(f))]);
                        }
                      }}
                      className="w-full text-sm file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-red-50 file:text-red-600 hover:file:bg-red-100"
                    />

                    {reportImagePreviews.length > 0 && (
                      <div className="flex gap-2 mt-4 overflow-x-auto pb-2 custom-scrollbar">
                        {reportImagePreviews.map((src, idx) => (
                          <div key={idx} className="relative flex-shrink-0">
                            <img
                              src={src}
                              alt={`Sübut önizləmə ${idx + 1}`}
                              width={64}
                              height={64}
                              className="w-16 h-16 object-cover rounded-xl border border-gray-200"
                            />
                            <button
                              type="button"
                              onClick={() => {
                                setReportImages((prev) => prev.filter((_, i) => i !== idx));
                                setReportImagePreviews((prev) => prev.filter((_, i) => i !== idx));
                              }}
                              className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full p-0.5 hover:bg-red-600 shadow-sm"
                            >
                              <X size={12} />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <button
                    type="submit"
                    disabled={submittingReport || !reportReason || !reportDesc}
                    className="w-full bg-red-500 text-white font-bold py-4 rounded-xl hover:bg-red-600 transition disabled:opacity-50 mt-2"
                  >
                    {submittingReport ? 'Göndərilir...' : 'Şikayəti Göndər'}
                  </button>
                </form>
              </>
            )}
          </div>
        </div>
      )}
    </>
  );
};
