import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ArrowLeft, X } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { SellerLayout } from '../../components/SellerLayout';
import { StickyActionBar } from '../../components/StickyActionBar';
import { errorMessage, parseApiError } from '../../utils/apiErrors';
import { PREDEFINED_SIZES, PREDEFINED_COLORS } from '../../config/productOptions';
import { addOption, buildVariants, cellKey, normalizePrice } from '../../utils/variantGrid';

const NO_STOCK_MSG = 'Ən azı bir ölçü/rəng üçün stok daxil edin.';
const BAD_PRICE_MSG = 'Qiyməti düzgün daxil edin, məsələn 45.50 və ya 45,50.';

interface ChipGroupProps {
  label: string;
  presets: string[];
  custom: string[];
  selected: string[];
  onToggle: (value: string) => void;
  onAdd: (value: string) => void;
}

const ChipGroup = ({ label, presets, custom, selected, onToggle, onAdd }: ChipGroupProps) => {
  const [adding, setAdding] = useState(false);
  const [draft, setDraft] = useState('');
  const chipBase = 'min-h-10 px-4 rounded-full border text-sm font-bold transition';

  const commit = () => {
    if (draft.trim()) onAdd(draft);
    setDraft('');
    setAdding(false);
  };

  return (
    <div className="sm:col-span-2">
      <p className="block text-sm font-bold text-gray-900 mb-2">{label}</p>
      <div className="flex flex-wrap gap-2">
        {[...presets, ...custom].map((opt) => {
          const on = selected.includes(opt);
          return (
            <button
              key={opt}
              type="button"
              aria-pressed={on}
              onClick={() => onToggle(opt)}
              className={`${chipBase} ${on ? 'bg-orange-500 border-orange-500 text-white' : 'bg-white border-gray-200 text-gray-700'}`}
            >
              {opt}
            </button>
          );
        })}
        {!adding && (
          <button
            type="button"
            onClick={() => setAdding(true)}
            className={`${chipBase} bg-white border-dashed border-gray-300 text-gray-600`}
          >
            + yeni
          </button>
        )}
      </div>
      {adding && (
        <div className="mt-3 flex gap-2">
          <input
            type="text"
            autoFocus
            maxLength={50}
            aria-label={`${label}: yeni`}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                commit();
              }
            }}
            className="min-w-0 flex-1 min-h-10 bg-gray-50 border border-gray-200 rounded-xl px-4 outline-none focus:border-orange-500 transition"
          />
          <button
            type="button"
            onClick={commit}
            className="min-h-10 px-4 rounded-xl bg-orange-500 text-white text-sm font-bold"
          >
            Əlavə et
          </button>
        </div>
      )}
    </div>
  );
};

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
    status: 'PUBLISHED',
  });
  const [customSizes, setCustomSizes] = useState<string[]>([]);
  const [customColors, setCustomColors] = useState<string[]>([]);
  const [pickedSizes, setPickedSizes] = useState<string[]>([]);
  const [pickedColors, setPickedColors] = useState<string[]>([]);
  const [stock, setStock] = useState<Record<string, string>>({});

  // Selected values in list order (presets first, then custom in the order added) so the grid is stable.
  const sizes = [...PREDEFINED_SIZES, ...customSizes].filter((v) => pickedSizes.includes(v));
  const colors = [...PREDEFINED_COLORS, ...customColors].filter((v) => pickedColors.includes(v));
  const variantCount = buildVariants(sizes, colors, formData.price, stock).length;
  const toggle = (set: React.Dispatch<React.SetStateAction<string[]>>) => (v: string) =>
    set((prev) => (prev.includes(v) ? prev.filter((x) => x !== v) : [...prev, v]));
  const addCustom =
    (presets: string[], custom: string[], setCustom: (l: string[]) => void, setPicked: React.Dispatch<React.SetStateAction<string[]>>) =>
    (value: string) => {
      const all = [...presets, ...custom];
      const next = addOption(all, value);
      const entry = next.length > all.length ? next[next.length - 1] : all.find((x) => x.toLowerCase() === value.trim().toLowerCase());
      if (!entry) return;
      if (next.length > all.length) setCustom([...custom, entry]);
      setPicked((prev) => (prev.includes(entry) ? prev : [...prev, entry]));
    };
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
    const price = normalizePrice(formData.price);
    if (!price) {
      setError(BAD_PRICE_MSG);
      document.getElementById('new-product-price')?.focus();
      return;
    }
    const variants = buildVariants(sizes, colors, price, stock);
    if (variants.length === 0) {
      setError(NO_STOCK_MSG);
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
    payload.append('variants', JSON.stringify(variants));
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
        const parsed = parseApiError(data, 'Məhsul əlavə edilərkən xəta baş verdi.', ['main_image', 'variants']);
        if (parsed.fields.main_image) {
          setMainImageError(parsed.fields.main_image);
          throw new Error(parsed.fields.main_image);
        }
        if (parsed.fields.variants) throw new Error(parsed.fields.variants);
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

            <ChipGroup
              label="Ölçülər"
              presets={PREDEFINED_SIZES}
              custom={customSizes}
              selected={pickedSizes}
              onToggle={toggle(setPickedSizes)}
              onAdd={addCustom(PREDEFINED_SIZES, customSizes, setCustomSizes, setPickedSizes)}
            />
            <ChipGroup
              label="Rənglər"
              presets={PREDEFINED_COLORS}
              custom={customColors}
              selected={pickedColors}
              onToggle={toggle(setPickedColors)}
              onAdd={addCustom(PREDEFINED_COLORS, customColors, setCustomColors, setPickedColors)}
            />

            <div className="sm:col-span-2">
              <label htmlFor="new-product-price" className="block text-sm font-bold text-gray-900 mb-2">Qiymət (hamısı üçün)</label>
              <input
                type="text"
                inputMode="decimal"
                placeholder="0.00"
                id="new-product-price"
                name="price"
                value={formData.price}
                onChange={handleChange}
                className="w-full min-h-10 bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                required
              />
            </div>

            <div className="sm:col-span-2">
              <p className="block text-sm font-bold text-gray-900 mb-2">Stok</p>
              <div className="overflow-x-auto rounded-xl border border-gray-200">
                <table className="border-collapse text-sm">
                  <thead>
                    <tr>
                      <th className="sticky left-0 bg-white p-2" />
                      {(colors.length ? colors : ['']).map((c) => (
                        <th key={c} className="p-2 text-left font-bold text-gray-700 whitespace-nowrap">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {(sizes.length ? sizes : ['']).map((sz) => (
                      <tr key={sz}>
                        <th scope="row" className="sticky left-0 bg-white p-2 text-left font-bold text-gray-700 whitespace-nowrap">{sz}</th>
                        {(colors.length ? colors : ['']).map((c) => {
                          const key = cellKey(sz, c);
                          return (
                            <td key={key} className="p-1">
                              <input
                                type="number"
                                min={0}
                                step={1}
                                inputMode="numeric"
                                aria-label={[sz, c].some(Boolean) ? `Stok: ${[sz, c].filter(Boolean).join(' / ')}` : 'Stok'}
                                value={stock[key] ?? ''}
                                onChange={(e) => setStock((prev) => ({ ...prev, [key]: e.target.value }))}
                                className="w-20 min-h-10 bg-gray-50 border border-gray-200 rounded-lg px-2 text-center outline-none focus:border-orange-500"
                              />
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mt-2 text-sm text-gray-500">{variantCount} variant yaradılacaq</p>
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
