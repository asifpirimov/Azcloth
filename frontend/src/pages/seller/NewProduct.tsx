import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ArrowLeft, X } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { SellerLayout } from '../../components/SellerLayout';
import { StickyActionBar } from '../../components/StickyActionBar';
import { errorMessage, parseApiError } from '../../utils/apiErrors';

// Backend rule (A2.6): a PUBLISHED product needs a main image; drafts may be saved without one.
const MAIN_IMAGE_REQUIRED_MSG = 'Məhsulu dərc etmək üçün əsas şəkil yükləyin.';

export const NewProduct = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [categories, setCategories] = useState<any[]>([]);

  const [formData, setFormData] = useState({
    name: '',
    description: '',
    category_id: '',
    price: '',
    stock: '',
    size: '',
    color: '',
    status: 'PUBLISHED',
  });
  const [image, setImage] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);

  const [additionalImages, setAdditionalImages] = useState<File[]>([]);
  const [additionalImagePreviews, setAdditionalImagePreviews] = useState<string[]>([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [mainImageError, setMainImageError] = useState('');

  useEffect(() => {
    if (!user || user.role !== 'SELLER') {
      navigate('/login');
      return;
    }

    fetch(`${import.meta.env.VITE_API_URL}/api/categories/`)
      .then((res) => res.json())
      .then((data) => setCategories(Array.isArray(data) ? data : data?.results || []))
      .catch((err) => console.error(err));
  }, [user, navigate]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setImage(file);
      setImagePreview(URL.createObjectURL(file));
      setMainImageError('');
    }
  };

  const handleAdditionalImagesChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files);
      setAdditionalImages((prev) => [...prev, ...files]);
      setAdditionalImagePreviews((prev) => [...prev, ...files.map((f) => URL.createObjectURL(f))]);
    }
  };

  const removeAdditionalImage = (index: number) => {
    setAdditionalImages((prev) => prev.filter((_, i) => i !== index));
    setAdditionalImagePreviews((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setMainImageError('');

    if (formData.status === 'PUBLISHED' && !image) {
      setMainImageError(MAIN_IMAGE_REQUIRED_MSG);
      setError(`${MAIN_IMAGE_REQUIRED_MSG} Şəkilsiz yalnız qaralama kimi saxlaya bilərsiniz.`);
      document.getElementById('new-product-main-image')?.focus();
      return;
    }
    setLoading(true);

    const token = localStorage.getItem('azcloth_token');
    if (!token) {
      setError('Sessiya müddəti bitib. Yenidən daxil olun.');
      setLoading(false);
      return;
    }

    const payload = new FormData();
    payload.append('name', formData.name);
    payload.append('description', formData.description);
    payload.append('category_id', formData.category_id);
    payload.append('price', formData.price);
    payload.append('stock', formData.stock);
    payload.append('size', formData.size);
    payload.append('color', formData.color);
    payload.append('status', formData.status);
    if (image) {
      payload.append('main_image', image);
    }

    additionalImages.forEach((img) => {
      payload.append('additional_images', img);
    });

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/products/`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: payload,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        const parsed = parseApiError(data, 'Məhsul əlavə edilərkən xəta baş verdi.', ['main_image']);
        if (parsed.fields.main_image) {
          setMainImageError(parsed.fields.main_image);
          throw new Error(parsed.fields.main_image);
        }
        throw new Error(parsed.message);
      }

      navigate('/seller/dashboard');
    } catch (err: unknown) {
      setError(errorMessage(err, 'Məhsul əlavə edilərkən xəta baş verdi.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <SellerLayout>
      <SEO title="Yeni Məhsul" noindex={true} />
      <div className="max-w-4xl">
        <button
          type="button"
          onClick={() => navigate('/seller/dashboard')}
          className="inline-flex items-center gap-2 text-sm font-bold text-gray-500 hover:text-gray-900 mb-4 transition"
        >
          <ArrowLeft size={16} /> Məhsullara qayıt
        </button>
        <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900 mb-8">Yeni Məhsul Əlavə Et</h1>

        <form onSubmit={handleSubmit} className="bg-white rounded-3xl border border-gray-100 p-5 sm:p-8 shadow-sm flex flex-col gap-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
            <div className="sm:col-span-2">
              <label htmlFor="new-product-name" className="block text-sm font-bold text-gray-900 mb-2">Məhsulun adı</label>
              <input
                type="text"
                id="new-product-name"
                name="name"
                value={formData.name}
                onChange={handleChange}
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                required
              />
            </div>

            <div>
              <label htmlFor="new-product-category" className="block text-sm font-bold text-gray-900 mb-2">Kateqoriya</label>
              <select
                id="new-product-category"
                name="category_id"
                value={formData.category_id}
                onChange={handleChange}
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                required
              >
                <option value="">Seçin...</option>
                {categories.map((c: any) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="new-product-status" className="block text-sm font-bold text-gray-900 mb-2">Status</label>
              <select
                id="new-product-status"
                name="status"
                value={formData.status}
                onChange={handleChange}
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
              >
                <option value="PUBLISHED">Dərc edilib (Saytda görünür)</option>
                <option value="DRAFT">Qaralama (Gizli)</option>
              </select>
            </div>

            <div>
              <label htmlFor="new-product-price" className="block text-sm font-bold text-gray-900 mb-2">Qiymət (AZN)</label>
              <input
                type="number"
                inputMode="decimal"
                step="0.01"
                min="0.01"
                placeholder="0.00"
                id="new-product-price"
                name="price"
                value={formData.price}
                onChange={handleChange}
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                required
              />
            </div>

            <div>
              <label htmlFor="new-product-stock" className="block text-sm font-bold text-gray-900 mb-2">Stok (Ədəd)</label>
              <input
                type="number"
                inputMode="numeric"
                step="1"
                min="0"
                placeholder="0"
                id="new-product-stock"
                name="stock"
                value={formData.stock}
                onChange={handleChange}
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                required
              />
            </div>

            <div>
              <label htmlFor="new-product-size" className="block text-sm font-bold text-gray-900 mb-2">İlkin Ölçü (İstəyə bağlı)</label>
              <input
                type="text"
                id="new-product-size"
                name="size"
                value={formData.size}
                onChange={handleChange}
                placeholder="Məs: S, M, L və ya 38"
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
              />
            </div>

            <div>
              <label htmlFor="new-product-color" className="block text-sm font-bold text-gray-900 mb-2">İlkin Rəng (İstəyə bağlı)</label>
              <input
                type="text"
                id="new-product-color"
                name="color"
                value={formData.color}
                onChange={handleChange}
                placeholder="Məs: Qara, Ağ"
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
              />
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="new-product-main-image" className="block text-sm font-bold text-gray-900 mb-2">
                Əsas Şəkil{formData.status === 'PUBLISHED' ? ' *' : ' (qaralama üçün istəyə bağlı)'}
              </label>
              <input
                id="new-product-main-image"
                type="file"
                accept="image/*"
                onChange={handleImageChange}
                aria-invalid={Boolean(mainImageError)}
                aria-describedby="new-product-main-image-hint"
                className={`w-full bg-gray-50 border rounded-xl px-4 py-2 outline-none focus:border-orange-500 transition ${
                  mainImageError ? 'border-red-400' : 'border-gray-200'
                }`}
              />
              <p
                id="new-product-main-image-hint"
                className={`mt-1.5 text-sm ${mainImageError ? 'font-medium text-red-600' : 'text-gray-500'}`}
              >
                {mainImageError ||
                  (formData.status === 'PUBLISHED'
                    ? 'Dərc etmək üçün əsas şəkil vacibdir. Şəkil olmadan "Qaralama" kimi saxlaya bilərsiniz.'
                    : 'Qaralamanı şəkilsiz saxlaya bilərsiniz; dərc etmədən əvvəl şəkil əlavə edin.')}
              </p>
            </div>

            {imagePreview && (
              <div className="sm:col-span-2">
                <p className="text-sm font-bold text-gray-900 mb-2">Önizləmə</p>
                <img src={imagePreview} alt="Əsas şəkil önizləməsi" className="w-32 h-32 object-cover rounded-xl border border-gray-200" />
              </div>
            )}

            <div className="sm:col-span-2">
              <label htmlFor="new-product-images" className="block text-sm font-bold text-gray-900 mb-2">Əlavə Şəkillər (İstəyə bağlı)</label>
              <input
                id="new-product-images"
                type="file"
                accept="image/*"
                multiple
                onChange={handleAdditionalImagesChange}
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-2 outline-none focus:border-orange-500 transition"
              />
            </div>

            {additionalImagePreviews.length > 0 && (
              <div className="sm:col-span-2 grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-4 mt-2">
                {additionalImagePreviews.map((preview, idx) => (
                  <div key={idx} className="relative">
                    <img
                      src={preview}
                      alt={`Əlavə şəkil önizləməsi ${idx + 1}`}
                      className="w-full aspect-square object-cover rounded-xl border border-gray-200"
                    />
                    <button
                      type="button"
                      onClick={() => removeAdditionalImage(idx)}
                      aria-label="Şəkli çıxar"
                      className="absolute top-1.5 right-1.5 w-10 h-10 bg-red-500 text-white rounded-full flex items-center justify-center shadow-md active:bg-red-600"
                    >
                      <X size={18} />
                    </button>
                  </div>
                ))}
              </div>
            )}

            <div className="sm:col-span-2">
              <label htmlFor="new-product-description" className="block text-sm font-bold text-gray-900 mb-2">Məhsul haqqında</label>
              <textarea
                id="new-product-description"
                name="description"
                value={formData.description}
                onChange={handleChange}
                rows={4}
                className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
              />
            </div>
          </div>

          {/* M2: sticky submit + error status, always visible at 375px */}
          <StickyActionBar
            status={error ? { type: 'error', text: error } : null}
            onDismiss={() => setError('')}
            className="-mx-5 sm:-mx-8 -mb-5 sm:-mb-8 rounded-b-3xl"
          >
            <button
              type="submit"
              disabled={loading}
              className="w-full sm:w-auto min-h-12 bg-orange-500 text-white font-bold px-8 rounded-xl hover:bg-orange-600 transition shadow-sm shadow-orange-200 disabled:opacity-70"
            >
              {loading ? 'Yüklənir...' : formData.status === 'PUBLISHED' ? 'Yadda Saxla və Dərc Et' : 'Qaralama Kimi Saxla'}
            </button>
          </StickyActionBar>
        </form>
      </div>
    </SellerLayout>
  );
};
