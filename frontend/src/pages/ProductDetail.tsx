import { useCallback, useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { Star, AlertTriangle, X, ChevronRight, MessageCircle, RefreshCw } from 'lucide-react';
import { SEO } from '../components/SEO';
import { cleanWhatsAppPhone, fallbackToPlaceholder, getImageUrl, PLACEHOLDER_IMAGE, truncateMeta } from '../utils/url';

const PRODUCT_FALLBACK_IMG = PLACEHOLDER_IMAGE;

export const ProductDetail = () => {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { addToCart } = useCart();
  const { isAuthenticated, user } = useAuth();

  const [product, setProduct] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [fetchError, setFetchError] = useState(false);

  const [selectedVariant, setSelectedVariant] = useState<any>(null);
  const [selectedSize, setSelectedSize] = useState<string | null>(null);
  const [selectedColor, setSelectedColor] = useState<string | null>(null);
  const [quantity, setQuantity] = useState(1);
  const [currentImage, setCurrentImage] = useState<string | null>(null);

  // Reviews state
  const [reviews, setReviews] = useState<any[]>([]);
  const [reviewRating, setReviewRating] = useState(5);
  const [reviewComment, setReviewComment] = useState('');
  const [reviewImages, setReviewImages] = useState<File[]>([]);
  const [reviewImagePreviews, setReviewImagePreviews] = useState<string[]>([]);
  const [submittingReview, setSubmittingReview] = useState(false);
  const [reviewFeedback, setReviewFeedback] = useState('');
  const [editingReviewId, setEditingReviewId] = useState<number | null>(null);
  const [editReviewRating, setEditReviewRating] = useState(5);
  const [editReviewComment, setEditReviewComment] = useState('');

  // Report state
  const [reportModalOpen, setReportModalOpen] = useState(false);
  const [reportType, setReportType] = useState<'STORE' | 'PRODUCT'>('PRODUCT');
  const [reportReason, setReportReason] = useState('');
  const [reportDesc, setReportDesc] = useState('');
  const [reportImages, setReportImages] = useState<File[]>([]);
  const [reportImagePreviews, setReportImagePreviews] = useState<string[]>([]);
  const [submittingReport, setSubmittingReport] = useState(false);
  const [reportSuccess, setReportSuccess] = useState(false);
  const [reportError, setReportError] = useState('');

  const loadProduct = useCallback(async () => {
    if (!slug) return;
    setLoading(true);
    setNotFound(false);
    setFetchError(false);

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/products/${encodeURIComponent(slug)}/`);
      if (res.status === 404) {
        setProduct(null);
        setNotFound(true);
        return;
      }
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }

      const found = await res.json();
      setProduct(found);

      if (found?.main_image) {
        setCurrentImage(getImageUrl(found.main_image, PRODUCT_FALLBACK_IMG));
      } else {
        setCurrentImage(null);
      }

      if (found?.variants?.length > 0) {
        const firstSize = found.variants[0].size;
        setSelectedSize(firstSize);
        const colorsForFirstSize = [
          ...new Set(
            found.variants
              .filter((v: any) => v.size === firstSize && v.color && v.color !== 'null' && v.color !== '')
              .map((v: any) => v.color)
          ),
        ];
        if (colorsForFirstSize.length > 0) {
          const firstColor = colorsForFirstSize[0] as string;
          setSelectedColor(firstColor);
          const match = found.variants.find((v: any) => v.size === firstSize && v.color === firstColor);
          setSelectedVariant(match || found.variants[0]);
        } else {
          setSelectedColor(null);
          setSelectedVariant(found.variants.find((v: any) => v.size === firstSize) || found.variants[0]);
        }
      }

      fetch(`${import.meta.env.VITE_API_URL}/api/products/${encodeURIComponent(slug)}/track_view/`, {
        method: 'POST',
      }).catch(console.error);
    } catch (err) {
      console.error('Product API error:', err);
      setFetchError(true);
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    let active = true;
    void Promise.resolve().then(() => {
      if (active) loadProduct();
    });

    if (!slug) return;
    fetch(`${import.meta.env.VITE_API_URL}/api/products/${encodeURIComponent(slug)}/reviews/`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => {
        if (!active) return;
        const arr = Array.isArray(data) ? data : data?.results || [];
        setReviews(Array.isArray(arr) ? arr : []);
      })
      .catch((err) => console.error('Reviews API error:', err));

    return () => {
      active = false;
    };
  }, [slug, loadProduct]);

  // Reserve space for the fixed mobile contact bar so it never covers the end of the page/footer.
  const hasMobileCta = Boolean(product) && (!isAuthenticated || user?.role === 'BUYER');
  useEffect(() => {
    if (!hasMobileCta) return;
    document.body.classList.add('has-mobile-cta');
    return () => document.body.classList.remove('has-mobile-cta');
  }, [hasMobileCta]);

  if (loading) {
    return <div className="p-20 text-center text-gray-500 font-medium">Yüklənir...</div>;
  }

  if (fetchError) {
    return (
      <div className="max-w-xl mx-auto my-20 p-10 bg-white rounded-3xl border border-gray-100 text-center shadow-sm">
        <SEO title="Yükləmə xətası" />
        <p className="text-gray-700 font-bold mb-4">Məhsul məlumatlarını yükləmək mümkün olmadı.</p>
        <button
          onClick={loadProduct}
          className="inline-flex items-center gap-2 bg-gray-900 text-white font-bold px-6 py-3 rounded-xl hover:bg-gray-800 transition"
        >
          <RefreshCw size={16} /> Yenidən cəhd et
        </button>
      </div>
    );
  }

  if (notFound || !product) {
    return (
      <div className="p-20 text-center">
        <SEO title="Məhsul tapılmadı" noindex={true} />
        <h1 className="font-serif text-3xl font-bold text-gray-900 mb-3">Məhsul tapılmadı</h1>
        <p className="text-gray-500 mb-6">Bu məhsul silinib və ya artıq aktiv deyil.</p>
        <Link to="/" className="inline-block bg-orange-500 text-white font-bold px-6 py-3 rounded-xl hover:bg-orange-600 transition">
          Kataloqa qayıt
        </Link>
      </div>
    );
  }

  const displayPrice = selectedVariant ? selectedVariant.price : product.base_price;
  const storePhone = cleanWhatsAppPhone(product.store?.whatsapp_number);
  const productUrl = `${window.location.origin}/product/${product.slug}`;

  const buildWhatsAppHref = () => {
    if (!storePhone) return null;
    const sizeLabel = selectedVariant?.size || selectedSize || 'Standart';
    const colorLabel = selectedVariant?.color || selectedColor || '';
    const details = [
      `Ölçü: ${sizeLabel}`,
      colorLabel ? `Rəng: ${colorLabel}` : null,
      `Qiymət: ${displayPrice} ₼`,
    ]
      .filter(Boolean)
      .join(' | ');
    const text = `Salam, AzCloth-da "${product.name}" məhsulu haqqında məlumat almaq istəyirəm.\n${details}\nLink: ${productUrl}`;
    return `https://wa.me/${storePhone}?text=${encodeURIComponent(text)}`;
  };

  const whatsappHref = buildWhatsAppHref();

  const handleWhatsAppClick = () => {
    if (!slug) return;
    fetch(`${import.meta.env.VITE_API_URL}/api/products/${encodeURIComponent(slug)}/track_whatsapp/`, {
      method: 'POST',
    }).catch(console.error);
  };

  // Shoppers (and logged-out visitors) get the contact CTA; sellers/admins don't.
  const showContactCta = !isAuthenticated || user?.role === 'BUYER';

  const handleAddToCart = () => {
    if (selectedVariant) {
      addToCart(product, selectedVariant, quantity);
      navigate('/cart');
    }
  };

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!isAuthenticated) {
      navigate('/login');
      return;
    }
    setSubmittingReview(true);
    setReviewFeedback('');
    try {
      const token = localStorage.getItem('azcloth_token');
      const formData = new FormData();
      formData.append('rating', reviewRating.toString());
      formData.append('comment', reviewComment);
      reviewImages.forEach((img) => {
        formData.append('images', img);
      });

      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/products/${slug}/reviews/`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });
      if (res.ok) {
        const newReview = await res.json();
        setReviews([newReview, ...reviews]);
        setReviewComment('');
        setReviewRating(5);
        setReviewImages([]);
        setReviewImagePreviews([]);
      } else {
        const errData = await res.json().catch(() => ({}));
        setReviewFeedback(errData.error || 'Rəy əlavə edilərkən xəta baş verdi. Bəlkə artıq rəy yazmısınız?');
      }
    } catch (err) {
      console.error(err);
      setReviewFeedback('Şəbəkə xətası baş verdi.');
    } finally {
      setSubmittingReview(false);
    }
  };

  const handleDeleteReview = async (reviewId: number) => {
    if (!window.confirm('Rəyinizi silmək istədiyinizə əminsiniz?')) return;
    setReviewFeedback('');
    try {
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/reviews/${reviewId}/`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setReviews(reviews.filter((r) => r.id !== reviewId));
      } else {
        setReviewFeedback('Rəy silinərkən xəta baş verdi.');
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleAdminReviewAction = async (reviewId: number, action: 'hide' | 'delete') => {
    if (!window.confirm(`Rəyi ${action === 'hide' ? 'gizlətmək' : 'silmək'} istədiyinizə əminsiniz?`)) return;
    setReviewFeedback('');
    try {
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/admin/reviews/${reviewId}/action/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ action }),
      });
      if (res.ok) {
        setReviews(reviews.filter((r) => r.id !== reviewId));
      } else {
        setReviewFeedback('Əməliyyat xətası.');
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleEditReviewSubmit = async (reviewId: number) => {
    setReviewFeedback('');
    try {
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/reviews/${reviewId}/`, {
        method: 'PATCH',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          rating: editReviewRating,
          comment: editReviewComment,
        }),
      });
      if (res.ok) {
        const updatedReview = await res.json();
        setReviews(reviews.map((r) => (r.id === reviewId ? updatedReview : r)));
        setEditingReviewId(null);
      } else {
        setReviewFeedback('Rəy yenilənərkən xəta baş verdi.');
      }
    } catch (err) {
      console.error(err);
    }
  };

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

      const url =
        reportType === 'STORE'
          ? `${import.meta.env.VITE_API_URL}/api/stores/${product.store.id}/report/`
          : `${import.meta.env.VITE_API_URL}/api/products/${slug}/report/`;

      const res = await fetch(url, {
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

  const storeName = product.store?.name || 'AzCloth';
  const seoDescription = product.description?.trim()
    ? truncateMeta(`${product.name} (${displayPrice} ₼) — ${storeName}. ${product.description}`, 158)
    : `${product.name} (${displayPrice} ₼) — ${storeName} mağazasında. Ölçü və rəng seçimlərinə baxın, birbaşa WhatsApp ilə əlaqə saxlayın.`;

  const breadcrumbs = [
    { name: 'Ana Səhifə', url: '/' },
    ...(product.category?.slug
      ? [{ name: product.category.name, url: `/category/${product.category.slug}` }]
      : []),
    ...(product.store?.slug
      ? [{ name: product.store.name, url: `/store/${product.store.slug}` }]
      : []),
    { name: product.name, url: `/product/${product.slug}` },
  ];

  const filledStars = Number(product.review_count || 0) > 0 ? Math.round(Number(product.avg_rating || 0)) : 0;

  return (
    <div className="max-w-6xl mx-auto py-8 sm:py-12 px-4 sm:px-6 lg:px-12">
      <SEO
        title={product.name}
        description={seoDescription}
        ogImage={product.main_image ? getImageUrl(product.main_image, PRODUCT_FALLBACK_IMG) : undefined}
        type="product"
        product={product}
        selectedVariant={selectedVariant}
        price={displayPrice}
        breadcrumbs={breadcrumbs}
      />

      {/* Visible Breadcrumbs */}
      <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-xs font-medium text-gray-500 mb-6 flex-wrap">
        <Link to="/" className="hover:text-orange-500 transition">Ana Səhifə</Link>
        {product.category?.slug && (
          <>
            <ChevronRight size={14} />
            <Link to={`/category/${product.category.slug}`} className="hover:text-orange-500 transition">
              {product.category.name}
            </Link>
          </>
        )}
        {product.store?.slug && (
          <>
            <ChevronRight size={14} />
            <Link to={`/store/${product.store.slug}`} className="hover:text-orange-500 transition">
              {product.store.name}
            </Link>
          </>
        )}
        <ChevronRight size={14} />
        <span className="text-gray-900 font-bold truncate max-w-[200px] sm:max-w-xs">{product.name}</span>
      </nav>

      <div className="flex flex-col md:flex-row gap-8 lg:gap-12 bg-white p-5 sm:p-8 rounded-3xl shadow-sm border border-gray-100 mb-12">
        {/* Image Gallery */}
        <div className="w-full md:w-1/2">
          <div className="bg-gray-100 rounded-2xl aspect-[4/5] overflow-hidden mb-4 relative group">
            <img
              src={currentImage || getImageUrl(product.main_image, PRODUCT_FALLBACK_IMG)}
              alt={product.name}
              width={600}
              height={750}
              className="w-full h-full object-cover group-hover:scale-105 transition duration-700"
              onError={fallbackToPlaceholder}
            />
          </div>
          {/* Thumbnails */}
          {(product.main_image || product.images?.length > 0) && (
            <div className="flex gap-4 overflow-x-auto pb-2 custom-scrollbar">
              {product.main_image && (
                <button
                  onClick={() => setCurrentImage(getImageUrl(product.main_image, PRODUCT_FALLBACK_IMG))}
                  className={`flex-shrink-0 w-20 h-24 rounded-xl overflow-hidden border-2 transition ${
                    currentImage === getImageUrl(product.main_image, PRODUCT_FALLBACK_IMG)
                      ? 'border-orange-500'
                      : 'border-transparent hover:border-gray-300'
                  }`}
                >
                  <img
                    src={getImageUrl(product.main_image, PRODUCT_FALLBACK_IMG)}
                    alt={`${product.name} əsas şəkil`}
                    width={80}
                    height={96}
                    loading="lazy"
                    className="w-full h-full object-cover"
                  />
                </button>
              )}
              {product.images?.map((img: any) => (
                <button
                  key={img.id}
                  onClick={() => setCurrentImage(getImageUrl(img.image, PRODUCT_FALLBACK_IMG))}
                  className={`flex-shrink-0 w-20 h-24 rounded-xl overflow-hidden border-2 transition ${
                    currentImage === getImageUrl(img.image, PRODUCT_FALLBACK_IMG)
                      ? 'border-orange-500'
                      : 'border-transparent hover:border-gray-300'
                  }`}
                >
                  <img
                    src={getImageUrl(img.image, PRODUCT_FALLBACK_IMG)}
                    alt={`${product.name} əlavə şəkil`}
                    width={80}
                    height={96}
                    loading="lazy"
                    className="w-full h-full object-cover"
                  />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Product Info */}
        <div className="w-full md:w-1/2 flex flex-col justify-center">
          <div className="flex justify-between items-start gap-3 mb-2 flex-wrap">
            <div className="flex items-center gap-2 flex-wrap">
              <Link
                to={`/store/${product.store?.slug}`}
                className="text-xs font-bold tracking-widest text-orange-500 uppercase hover:underline"
              >
                {product.store?.name}
              </Link>
              {product.category?.slug && (
                <Link
                  to={`/category/${product.category.slug}`}
                  className="text-xs font-semibold text-gray-500 bg-gray-100 px-2.5 py-0.5 rounded-full hover:bg-gray-200 transition"
                >
                  {product.category.name}
                </Link>
              )}
            </div>
            {isAuthenticated && user?.role === 'BUYER' && (
              <button
                onClick={() => {
                  setReportType('PRODUCT');
                  setReportModalOpen(true);
                }}
                className="text-xs text-red-500 font-bold flex items-center gap-1 hover:underline"
              >
                <AlertTriangle size={14} /> Məhsulu Şikayət Et
              </button>
            )}
          </div>

          <h1 className="font-serif text-3xl sm:text-4xl font-bold text-gray-900 mb-2">{product.name}</h1>

          <div className="flex items-center gap-2 mb-4">
            <div className="flex text-orange-400">
              {[...Array(5)].map((_, i) => (
                <Star key={i} size={16} fill={i < filledStars ? 'currentColor' : 'none'} />
              ))}
            </div>
            <span className="text-sm text-gray-500 font-medium">({product.review_count || 0} rəy)</span>
          </div>

          <div className="text-3xl font-bold text-gray-900 mb-6">{displayPrice} ₼</div>
          <p className="text-gray-600 mb-8 leading-relaxed">
            {product.description?.trim() ||
              'Bu məhsul haqqında ətraflı məlumat, ölçü və çatdırılma şərtləri üçün satıcı mağaza ilə birbaşa WhatsApp üzərindən əlaqə saxlaya bilərsiniz.'}
          </p>

          <div className="mb-8">
            <h3 className="text-sm font-bold text-gray-900 mb-3">ÖLÇÜ SEÇİN</h3>
            <div className="flex gap-3 flex-wrap">
              {[...new Set(product.variants?.map((v: any) => v.size))].map((size: any) => (
                <button
                  key={size || 'standart'}
                  onClick={() => {
                    setSelectedSize(size);
                    setSelectedColor(null);
                    const colorsForSize = [
                      ...new Set(
                        product.variants
                          .filter((v: any) => v.size === size && v.color && v.color !== 'null' && v.color !== '')
                          .map((v: any) => v.color)
                      ),
                    ];
                    if (colorsForSize.length > 0) {
                      const firstColor = colorsForSize[0] as string;
                      setSelectedColor(firstColor);
                      const match = product.variants.find((v: any) => v.size === size && v.color === firstColor);
                      setSelectedVariant(match || null);
                    } else {
                      const match = product.variants.find((v: any) => v.size === size);
                      setSelectedVariant(match || null);
                    }
                  }}
                  className={`min-w-12 h-12 px-3 flex items-center justify-center border-2 rounded-xl text-sm font-bold transition ${
                    selectedSize === size
                      ? 'border-orange-500 text-orange-500 bg-orange-50'
                      : 'border-gray-200 text-gray-600 hover:border-gray-300'
                  }`}
                >
                  {size || 'Standart'}
                </button>
              ))}
            </div>

            {selectedSize !== null &&
              (() => {
                const colors = [
                  ...new Set(
                    product.variants
                      .filter((v: any) => v.size === selectedSize && v.color && v.color !== 'null' && v.color !== '')
                      .map((v: any) => v.color)
                  ),
                ];
                if (colors.length === 0) return null;
                return (
                  <div className="mt-4">
                    <h3 className="text-sm font-bold text-gray-900 mb-3">RƏNGİ SEÇİN</h3>
                    <div className="flex gap-2 flex-wrap">
                      {colors.map((color: any) => (
                        <button
                          key={color}
                          onClick={() => {
                            setSelectedColor(color);
                            const match = product.variants.find(
                              (v: any) => v.size === selectedSize && v.color === color
                            );
                            setSelectedVariant(match || null);
                          }}
                          className={`px-4 py-2 rounded-xl text-sm font-bold border-2 transition ${
                            selectedColor === color
                              ? 'border-orange-500 text-orange-500 bg-orange-50'
                              : 'border-gray-200 text-gray-600 hover:border-gray-300'
                          }`}
                        >
                          {color}
                        </button>
                      ))}
                    </div>
                  </div>
                );
              })()}

            {selectedVariant && (
              <div className="mt-3 flex flex-col gap-1.5">
                <p className={`text-xs font-bold ${selectedVariant.stock > 0 ? 'text-gray-500' : 'text-red-500'}`}>
                  {selectedVariant.stock > 0
                    ? `Anbarda ${selectedVariant.stock} ədəd qalıb`
                    : 'Bu variant tükənib'}
                </p>
              </div>
            )}
          </div>

          {showContactCta && (
            <div className="flex flex-col gap-3 mb-4">
              {/* Desktop CTA. On mobile the same CTA lives in the sticky bottom bar below. */}
              {whatsappHref ? (
                <a
                  href={whatsappHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={handleWhatsAppClick}
                  className="hidden md:flex w-full bg-[#25D366] text-white font-bold py-4 px-6 rounded-xl hover:bg-[#20bd5a] transition items-center justify-center gap-2.5 shadow-sm shadow-[#25D366]/30"
                >
                  <MessageCircle size={20} />
                  WhatsApp-da yaz
                </a>
              ) : (
                <Link
                  to={`/store/${product.store?.slug}`}
                  className="hidden md:block w-full bg-gray-100 text-gray-700 font-bold py-4 px-6 rounded-xl hover:bg-gray-200 transition text-center"
                >
                  Mağaza Səhifəsindən Əlaqə Saxla
                </Link>
              )}

              <div className="flex gap-3">
                <div className="flex items-center border-2 border-gray-200 rounded-xl px-3 w-28 sm:w-32">
                  <button
                    type="button"
                    onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                    className="text-gray-500 hover:text-gray-900 w-full text-center font-bold text-lg"
                  >
                    -
                  </button>
                  <span className="font-bold text-gray-900 w-full text-center">{quantity}</span>
                  <button
                    type="button"
                    onClick={() => setQuantity((q) => Math.min(selectedVariant?.stock || 1, q + 1))}
                    className="text-gray-500 hover:text-gray-900 w-full text-center font-bold text-lg"
                  >
                    +
                  </button>
                </div>
                <button
                  type="button"
                  onClick={handleAddToCart}
                  disabled={!selectedVariant || selectedVariant.stock === 0}
                  className="flex-1 bg-gray-900 text-white font-medium py-4 rounded-xl hover:bg-gray-800 transition disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {!selectedVariant || selectedVariant.stock === 0 ? 'Tükənib' : 'Səbətə Əlavə Et'}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Reviews Section */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl shadow-sm border border-gray-100">
        <h2 className="font-serif text-2xl font-bold text-gray-900 mb-8">Məhsul Rəyləri</h2>

        {reviewFeedback && (
          <div className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium">{reviewFeedback}</div>
        )}

        <div className="flex flex-col md:flex-row gap-10 lg:gap-12">
          <div className="w-full md:w-1/3">
            <h3 className="font-bold text-gray-900 mb-4">Rəy Yazın</h3>
            {!isAuthenticated ? (
              <div className="bg-gray-50 p-6 rounded-2xl text-center">
                <p className="text-gray-600 mb-4">Rəy yazmaq üçün sistemə daxil olmalısınız.</p>
                <button
                  onClick={() => navigate('/login')}
                  className="bg-gray-900 text-white font-bold py-2 px-6 rounded-xl text-sm"
                >
                  Daxil ol
                </button>
              </div>
            ) : user?.role !== 'BUYER' ? (
              <div className="bg-gray-50 p-6 rounded-2xl text-center">
                <p className="text-gray-600">Yalnız müştərilər rəy yaza bilər.</p>
              </div>
            ) : (
              <form onSubmit={handleReviewSubmit} className="flex flex-col gap-4">
                <div>
                  <label className="block text-sm font-bold text-gray-700 mb-2">Qiymətləndirmə</label>
                  <div className="flex gap-1">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        key={star}
                        type="button"
                        onClick={() => setReviewRating(star)}
                        className="focus:outline-none"
                      >
                        <Star
                          size={24}
                          fill={star <= reviewRating ? '#fb923c' : 'none'}
                          className={star <= reviewRating ? 'text-orange-400' : 'text-gray-300'}
                        />
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-bold text-gray-700 mb-2">Şərhiniz</label>
                  <textarea
                    value={reviewComment}
                    onChange={(e) => setReviewComment(e.target.value)}
                    className="w-full bg-gray-50 border border-gray-200 rounded-xl p-3 outline-none focus:border-orange-500 transition resize-none h-24"
                    placeholder="Məhsul haqqında fikirləriniz..."
                    required
                  ></textarea>
                </div>
                <div>
                  <label className="block text-sm font-bold text-gray-700 mb-2">Şəkillər (İstəyə bağlı)</label>
                  <input
                    type="file"
                    accept="image/*"
                    multiple
                    onChange={(e) => {
                      if (e.target.files) {
                        const files = Array.from(e.target.files);
                        setReviewImages((prev) => [...prev, ...files]);
                        setReviewImagePreviews((prev) => [...prev, ...files.map((f) => URL.createObjectURL(f))]);
                      }
                    }}
                    className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-2 outline-none focus:border-orange-500 transition text-sm"
                  />
                  {reviewImagePreviews.length > 0 && (
                    <div className="flex gap-2 mt-3 flex-wrap">
                      {reviewImagePreviews.map((preview, idx) => (
                        <div key={idx} className="relative w-16 h-16">
                          <img
                            src={preview}
                            alt={`Rəy şəkli önizləmə ${idx + 1}`}
                            width={64}
                            height={64}
                            className="w-full h-full object-cover rounded-lg border border-gray-200"
                          />
                          <button
                            type="button"
                            onClick={() => {
                              setReviewImages((prev) => prev.filter((_, i) => i !== idx));
                              setReviewImagePreviews((prev) => prev.filter((_, i) => i !== idx));
                            }}
                            className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full p-0.5 shadow-md"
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
                  disabled={submittingReview}
                  className="bg-orange-500 text-white font-bold py-3 rounded-xl hover:bg-orange-600 transition disabled:opacity-50"
                >
                  {submittingReview ? 'Göndərilir...' : 'Göndər'}
                </button>
              </form>
            )}
          </div>

          <div className="w-full md:w-2/3 flex flex-col gap-6">
            {reviews.length === 0 ? (
              <p className="text-gray-500">Bu məhsul üçün hələ heç bir rəy yazılmayıb. İlk rəyi siz yazın!</p>
            ) : (
              reviews.map((rev: any) => (
                <div key={rev.id} className="border-b border-gray-100 pb-6 last:border-0 last:pb-0">
                  <div className="flex justify-between items-start mb-2 gap-2 flex-wrap">
                    <div>
                      <span className="font-bold text-gray-900">{rev.user?.display_name || rev.user?.username}</span>
                      <span className="text-gray-400 text-xs ml-3">
                        {new Date(rev.created_at).toLocaleDateString()}
                      </span>
                    </div>
                    <div className="flex items-center gap-4">
                      {user && user.id === rev.user?.id && (
                        <div className="flex gap-2">
                          <button
                            onClick={() => {
                              setEditingReviewId(rev.id);
                              setEditReviewRating(rev.rating);
                              setEditReviewComment(rev.comment);
                            }}
                            className="text-xs text-blue-500 hover:underline"
                          >
                            Redaktə et
                          </button>
                          <button
                            onClick={() => handleDeleteReview(rev.id)}
                            className="text-xs text-red-500 hover:underline"
                          >
                            Sil
                          </button>
                        </div>
                      )}
                      {user && user.role === 'ADMIN' && (
                        <div className="flex gap-2 mr-4 border-r pr-4 border-gray-200">
                          <span className="text-xs font-bold text-gray-400">Admin:</span>
                          <button
                            onClick={() => handleAdminReviewAction(rev.id, 'hide')}
                            className="text-xs text-yellow-500 hover:underline"
                          >
                            Gizlət
                          </button>
                          <button
                            onClick={() => handleAdminReviewAction(rev.id, 'delete')}
                            className="text-xs text-red-500 hover:underline"
                          >
                            Sil
                          </button>
                        </div>
                      )}
                      <div className="flex text-orange-400">
                        {[...Array(5)].map((_, i) => (
                          <Star key={i} size={14} fill={i < rev.rating ? 'currentColor' : 'none'} />
                        ))}
                      </div>
                    </div>
                  </div>
                  {editingReviewId === rev.id ? (
                    <div className="mt-2 bg-gray-50 p-4 rounded-xl">
                      <div className="flex gap-1 mb-2">
                        {[1, 2, 3, 4, 5].map((star) => (
                          <button
                            key={star}
                            type="button"
                            onClick={() => setEditReviewRating(star)}
                            className={star <= editReviewRating ? 'text-orange-400' : 'text-gray-300'}
                          >
                            <Star size={18} fill={star <= editReviewRating ? 'currentColor' : 'none'} />
                          </button>
                        ))}
                      </div>
                      <textarea
                        value={editReviewComment}
                        onChange={(e) => setEditReviewComment(e.target.value)}
                        className="w-full bg-white border border-gray-200 rounded-xl p-3 outline-none focus:border-orange-500 resize-none mb-2 text-sm"
                        rows={2}
                      />
                      <div className="flex gap-2">
                        <button
                          onClick={() => handleEditReviewSubmit(rev.id)}
                          className="bg-orange-500 text-white text-xs font-bold py-2 px-4 rounded-lg hover:bg-orange-600"
                        >
                          Yadda Saxla
                        </button>
                        <button
                          onClick={() => setEditingReviewId(null)}
                          className="bg-gray-200 text-gray-700 text-xs font-bold py-2 px-4 rounded-lg hover:bg-gray-300"
                        >
                          Ləğv Et
                        </button>
                      </div>
                    </div>
                  ) : (
                    <p className="text-gray-600 text-sm leading-relaxed">{rev.comment}</p>
                  )}
                  {rev.images && rev.images.length > 0 && (
                    <div className="flex gap-2 mt-3 flex-wrap">
                      {rev.images.map((img: any) => (
                        <a
                          key={img.id}
                          href={getImageUrl(img.image, PRODUCT_FALLBACK_IMG)}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          <img
                            src={getImageUrl(img.image, PRODUCT_FALLBACK_IMG)}
                            alt={`${product.name} — müştəri rəyi şəkli`}
                            width={80}
                            height={80}
                            className="w-20 h-20 object-cover rounded-xl border border-gray-200 hover:opacity-80 transition"
                          />
                        </a>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Mobile contact bar: keeps "WhatsApp-da yaz" within thumb reach on the whole page.
          body.has-mobile-cta (index.css) adds matching bottom padding so nothing stays covered. */}
      {showContactCta && (
        <div className="md:hidden fixed inset-x-0 bottom-0 z-30 bg-white/95 backdrop-blur border-t border-gray-200 shadow-[0_-4px_16px_rgba(0,0,0,0.06)] pb-[env(safe-area-inset-bottom)]">
          <div className="flex items-center gap-3 px-4 py-3">
            <div className="min-w-0 shrink-0">
              <p className="text-lg font-bold text-gray-900 leading-tight">{displayPrice} ₼</p>
              {(selectedVariant?.size || selectedSize) && (
                <p className="text-xs text-gray-500 truncate max-w-[7rem]">
                  Ölçü: {selectedVariant?.size || selectedSize}
                </p>
              )}
            </div>
            {whatsappHref ? (
              <a
                href={whatsappHref}
                target="_blank"
                rel="noopener noreferrer"
                onClick={handleWhatsAppClick}
                className="flex-1 min-h-12 bg-[#25D366] text-white font-bold px-4 rounded-xl active:bg-[#1ebd59] transition flex items-center justify-center gap-2 shadow-sm shadow-[#25D366]/30"
              >
                <MessageCircle size={20} aria-hidden="true" />
                WhatsApp-da yaz
              </a>
            ) : (
              <Link
                to={`/store/${product.store?.slug}`}
                className="flex-1 min-h-12 bg-gray-900 text-white font-bold px-4 rounded-xl flex items-center justify-center text-center"
              >
                Mağaza Səhifəsindən Əlaqə Saxla
              </Link>
            )}
          </div>
        </div>
      )}

      {/* Report Modal */}
      {reportModalOpen && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-3xl p-8 max-w-md w-full relative shadow-2xl">
            <button
              onClick={() => setReportModalOpen(false)}
              className="absolute top-6 right-6 text-gray-400 hover:text-gray-900"
            >
              <X size={24} />
            </button>

            <div className="flex items-center gap-3 mb-6">
              <div className="w-12 h-12 bg-red-100 text-red-500 rounded-full flex items-center justify-center">
                <AlertTriangle size={24} />
              </div>
              <h2 className="font-serif text-2xl font-bold text-gray-900">Şikayət Et</h2>
            </div>

            {reportSuccess ? (
              <div className="bg-green-50 text-green-600 p-4 rounded-xl font-medium text-center">
                Şikayətiniz uğurla adminlərə göndərildi. Təşəkkür edirik!
              </div>
            ) : (
              <form onSubmit={handleReportSubmit} className="flex flex-col gap-4">
                {reportError && (
                  <div className="p-3 bg-red-50 text-red-600 rounded-xl text-sm font-medium">{reportError}</div>
                )}
                <p className="text-gray-600 text-sm mb-2">
                  {reportType === 'STORE' ? (
                    <>
                      <strong className="text-gray-900">{product.store?.name}</strong> mağazası haqqında şikayətinizi qeyd edin.
                    </>
                  ) : (
                    <>
                      <strong className="text-gray-900">{product.name}</strong> məhsulu haqqında şikayətinizi qeyd edin.
                    </>
                  )}{' '}
                  Adminlərimiz qısa zamanda incələyəcək.
                </p>
                <div>
                  <label className="block text-xs font-bold text-gray-500 mb-2 uppercase">Səbəb</label>
                  <select
                    value={reportReason}
                    onChange={(e) => setReportReason(e.target.value)}
                    className="w-full bg-gray-50 border border-gray-200 rounded-xl p-3 outline-none focus:border-red-500"
                    required
                  >
                    <option value="">Seçin...</option>
                    {reportType === 'STORE' ? (
                      <>
                        <option value="fake_store">Saxta mağaza</option>
                        <option value="scam">Dələduzluq / Pulu mənimsəmə</option>
                      </>
                    ) : (
                      <>
                        <option value="fake_product">Saxta / Replik məhsul</option>
                        <option value="wrong_price">Yanlış qiymət</option>
                        <option value="wrong_stock">Yanlış stok məlumatı</option>
                        <option value="spam">Spam</option>
                      </>
                    )}
                    <option value="inappropriate">Uyğunsuz məzmun</option>
                    <option value="other">Digər</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-500 mb-2 uppercase">Əlavə Açıqlama</label>
                  <textarea
                    value={reportDesc}
                    onChange={(e) => setReportDesc(e.target.value)}
                    className="w-full bg-gray-50 border border-gray-200 rounded-xl p-3 outline-none focus:border-red-500 resize-none h-24"
                    placeholder="Problemi detallı yazın..."
                    required
                  ></textarea>
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-500 mb-2 uppercase">Şəkillər / Sübutlar (İstəyə bağlı)</label>
                  <input
                    type="file"
                    accept="image/*"
                    multiple
                    onChange={(e) => {
                      if (e.target.files) {
                        const files = Array.from(e.target.files);
                        setReportImages((prev) => [...prev, ...files]);
                        setReportImagePreviews((prev) => [...prev, ...files.map((f) => URL.createObjectURL(f))]);
                      }
                    }}
                    className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-2 outline-none focus:border-red-500 transition text-sm"
                  />
                  {reportImagePreviews.length > 0 && (
                    <div className="flex gap-2 mt-3 flex-wrap">
                      {reportImagePreviews.map((preview, idx) => (
                        <div key={idx} className="relative w-16 h-16">
                          <img
                            src={preview}
                            alt={`Sübut önizləmə ${idx + 1}`}
                            width={64}
                            height={64}
                            className="w-full h-full object-cover rounded-lg border border-gray-200"
                          />
                          <button
                            type="button"
                            onClick={() => {
                              setReportImages((prev) => prev.filter((_, i) => i !== idx));
                              setReportImagePreviews((prev) => prev.filter((_, i) => i !== idx));
                            }}
                            className="absolute -top-2 -right-2 bg-red-500 text-white rounded-full p-0.5 shadow-md"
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
                  disabled={submittingReport}
                  className="w-full bg-red-500 text-white font-bold py-3.5 rounded-xl mt-2 hover:bg-red-600 transition disabled:opacity-50"
                >
                  {submittingReport ? 'Göndərilir...' : 'Şikayəti Göndər'}
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
