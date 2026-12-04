import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Trash2, Plus, ImagePlus, X, Save, ArrowLeft } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { SellerLayout } from '../../components/SellerLayout';
import { StickyActionBar } from '../../components/StickyActionBar';
import { errorMessage, parseApiError } from '../../utils/apiErrors';
import { fallbackToPlaceholder, getImageUrl } from '../../utils/url';

interface Variant {
  id?: number;
  size: string;
  color: string;
  price: string;
  stock: string;
}

interface ExistingImage {
  id: number;
  image: string;
}

const PREDEFINED_SIZES = ['XXS', 'XS', 'S', 'M', 'L', 'XL', 'XXL', '3XL', '36', '38', '40', '42', '44', '46', 'One Size'];
const PREDEFINED_COLORS = ['Qara', 'Ağ', 'Qırmızı', 'Göy', 'Yaşıl', 'Sarı', 'Boz', 'Qəhvəyi', 'Çəhrayı', 'Bənövşəyi', 'Narıncı', 'Bej', 'Çoxrəngli'];

export const EditProduct = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { id } = useParams();

  const [categories, setCategories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Product fields
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [status, setStatus] = useState('PUBLISHED');
  const [mainImage, setMainImage] = useState<string | null>(null);
  const [newMainImage, setNewMainImage] = useState<File | null>(null);

  // Variants
  const [variants, setVariants] = useState<Variant[]>([]);
  const [customSizeMode, setCustomSizeMode] = useState<Record<number, boolean>>({});
  const [customColorMode, setCustomColorMode] = useState<Record<number, boolean>>({});

  // Images
  const [existingImages, setExistingImages] = useState<ExistingImage[]>([]);
  const [deleteImageIds, setDeleteImageIds] = useState<number[]>([]);
  const [newImages, setNewImages] = useState<File[]>([]);
  const [newImagePreviews, setNewImagePreviews] = useState<string[]>([]);
  // M1: saved photos need an explicit confirm tap before they are marked for deletion.
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);

  useEffect(() => {
    if (!user || user.role !== 'SELLER') {
      navigate('/login');
      return;
    }

    const token = localStorage.getItem('azcloth_token');

    // Fetch categories
    fetch(`${import.meta.env.VITE_API_URL}/api/categories/`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setCategories(Array.isArray(data) ? data : data?.results || []))
      .catch((err) => console.error(err));

    // Fetch product detail
    fetch(`${import.meta.env.VITE_API_URL}/api/seller/products/${id}/`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (res) => {
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(
            res.status === 404
              ? 'Məhsul tapılmadı və ya bu məhsula giriş icazəniz yoxdur.'
              : errData.error || errData.detail || 'Məhsul yüklənərkən xəta baş verdi.'
          );
        }
        return res.json();
      })
      .then((data) => {
        setName(data.name || '');
        setDescription(data.description || '');
        setCategoryId(data.category?.id?.toString() || '');
        setStatus(data.status || 'PUBLISHED');
        setMainImage(data.main_image || null);
        setVariants(
          (data.variants || []).map((v: any) => ({
            id: v.id,
            size: v.size || '',
            color: v.color || '',
            price: v.price?.toString() || '0',
            stock: v.stock?.toString() || '0',
          }))
        );
        setExistingImages(data.images || []);
        setLoading(false);
      })
      .catch((err: unknown) => {
        console.error(err);
        setLoadError(errorMessage(err, 'Məhsul yüklənərkən xəta baş verdi.'));
        setLoading(false);
      });
  }, [user, navigate, id]);

  // Variant handlers
  const addVariant = () => {
    setVariants([...variants, { size: '', color: '', price: '0', stock: '0' }]);
  };

  const updateVariant = (index: number, field: keyof Variant, value: string) => {
    const updated = [...variants];
    updated[index] = { ...updated[index], [field]: value };
    setVariants(updated);
  };

  const removeVariant = (index: number) => {
    setVariants(variants.filter((_, i) => i !== index));
  };

  // Image handlers
  const handleNewImages = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files);
      setNewImages(prev => [...prev, ...files]);
      setNewImagePreviews(prev => [...prev, ...files.map(f => URL.createObjectURL(f))]);
    }
  };

  const removeNewImage = (index: number) => {
    setNewImages(prev => prev.filter((_, i) => i !== index));
    setNewImagePreviews(prev => prev.filter((_, i) => i !== index));
  };

  const markImageForDelete = (imgId: number) => {
    setDeleteImageIds(prev => [...prev, imgId]);
    setExistingImages(prev => prev.filter(img => img.id !== imgId));
    setConfirmDeleteId(null);
    setSuccess('');
    setError('');
  };

  const handleMainImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setNewMainImage(e.target.files[0]);
      setMainImage(URL.createObjectURL(e.target.files[0]));
    }
  };

  // Save
  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    setSuccess('');

    const token = localStorage.getItem('azcloth_token');
    const formData = new FormData();
    formData.append('name', name);
    formData.append('description', description);
    formData.append('status', status);
    if (categoryId) formData.append('category_id', categoryId);
    if (newMainImage) formData.append('main_image', newMainImage);

    // Variants as JSON
    formData.append('variants', JSON.stringify(variants.map(v => ({
      id: v.id || undefined,
      size: v.size,
      color: v.color,
      price: v.price,
      stock: v.stock,
    }))));

    // Images to delete
    if (deleteImageIds.length > 0) {
      formData.append('delete_images', JSON.stringify(deleteImageIds));
    }

    // New images
    for (const img of newImages) {
      formData.append('new_images', img);
    }

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/products/${id}/`, {
        method: 'PATCH',
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData,
      });

      if (!res.ok) {
        // Publishing rules come back as {"error": "..."} and are shown in the sticky status bar.
        const data = await res.json().catch(() => ({}));
        throw new Error(parseApiError(data, 'Yeniləmə zamanı xəta baş verdi.').message);
      }

      const data = await res.json();
      // Update state with response
      setVariants(
        (data.variants || []).map((v: any) => ({
          id: v.id,
          size: v.size || '',
          color: v.color || '',
          price: v.price?.toString() || '0',
          stock: v.stock?.toString() || '0',
        }))
      );
      setExistingImages(data.images || []);
      setNewImages([]);
      setNewImagePreviews([]);
      setDeleteImageIds([]);
      setSuccess('Məhsul uğurla yeniləndi!');
    } catch (err: unknown) {
      setError(errorMessage(err, 'Yeniləmə zamanı xəta baş verdi.'));
    } finally {
      setSaving(false);
    }
  };

  const handleDeactivate = async () => {
    if (!window.confirm(status === 'PUBLISHED' ? "Məhsulu deaktiv etmək istədiyinizə əminsiniz? Məhsul mağazanızda görünməyəcək." : "Məhsulu yenidən aktiv etmək istədiyinizə əminsiniz?")) {
      return;
    }
    setSaving(true);
    const token = localStorage.getItem('azcloth_token');
    const newStatus = status === 'PUBLISHED' ? 'DRAFT' : 'PUBLISHED';
    
    const formData = new FormData();
    formData.append('status', newStatus);

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/products/${id}/`, {
        method: 'PATCH',
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData,
      });
      if (res.ok) {
        setStatus(newStatus);
        setError('');
        setSuccess(`Məhsul ${newStatus === 'PUBLISHED' ? 'aktiv' : 'deaktiv'} edildi.`);
      } else {
        // e.g. {"error": "Məhsulu dərc etmək üçün əsas şəkil yükləyin."}
        const data = await res.json().catch(() => ({}));
        throw new Error(parseApiError(data, 'Məhsul statusunu dəyişmək mümkün olmadı.').message);
      }
    } catch (err: unknown) {
      setSuccess('');
      setError(errorMessage(err, 'Məhsul statusunu dəyişmək mümkün olmadı.'));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm("Bu məhsulu birdəfəlik silmək istədiyinizə əminsiniz? Bu əməliyyatı geri qaytarmaq mümkün deyil.")) {
      return;
    }
    
    setSaving(true);
    const token = localStorage.getItem('azcloth_token');
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/products/${id}/`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        navigate('/seller/dashboard');
      } else {
        throw new Error('Xəta baş verdi');
      }
    } catch {
      setError('Məhsulu silmək mümkün olmadı.');
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <SellerLayout>
        <div className="flex py-20 items-center justify-center">
          <p className="text-gray-500 font-medium">Yüklənir...</p>
        </div>
      </SellerLayout>
    );
  }

  if (loadError) {
    return (
      <SellerLayout>
        <SEO title="Məhsul Tapılmadı" noindex={true} />
        <div className="max-w-xl bg-white rounded-3xl border border-gray-100 p-8 shadow-sm text-center">
          <p className="text-red-600 font-bold mb-4">{loadError}</p>
          <button
            type="button"
            onClick={() => navigate('/seller/dashboard')}
            className="inline-flex items-center gap-2 bg-gray-900 text-white font-bold px-6 py-3 rounded-xl hover:bg-gray-800 transition"
          >
            <ArrowLeft size={16} /> Məhsullara qayıt
          </button>
        </div>
      </SellerLayout>
    );
  }

  return (
    <SellerLayout>
      <SEO title="Məhsulu Redaktə Et" noindex={true} />
      <div className="max-w-5xl">
        <button
          type="button"
          onClick={() => navigate('/seller/dashboard')}
          className="inline-flex items-center gap-2 text-sm font-bold text-gray-500 hover:text-gray-900 mb-4 transition"
        >
          <ArrowLeft size={16} /> Məhsullara qayıt
        </button>
        <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900 mb-2">Məhsulu Redaktə Et</h1>
        <p className="text-gray-500 mb-8">Məhsulun bütün detallarını buradan dəyişə bilərsiniz.</p>

        <form onSubmit={handleSave} className="flex flex-col gap-8">
          {/* Basic Info */}
          <div className="bg-white rounded-3xl border border-gray-100 p-5 sm:p-8 shadow-sm">
            <h2 className="font-bold text-gray-900 mb-6">Əsas Məlumatlar</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              <div className="sm:col-span-2">
                <label htmlFor="product-name" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Məhsulun adı</label>
                <input
                  id="product-name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                  required
                />
              </div>
              <div>
                <label htmlFor="product-category" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Kateqoriya</label>
                <select
                  id="product-category"
                  value={categoryId}
                  onChange={(e) => setCategoryId(e.target.value)}
                  className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                >
                  <option value="">Seçin...</option>
                  {categories.map((c: any) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="product-status" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Status</label>
                <select
                  id="product-status"
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
                  className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
                >
                  <option value="DRAFT">Qaralama</option>
                  <option value="PUBLISHED">Dərc edilib (Public)</option>
                  <option value="HIDDEN">Gizlədilib (Hidden)</option>
                </select>
              </div>
              <div className="sm:col-span-2">
                <label htmlFor="product-description" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Açıqlama</label>
                <textarea
                  id="product-description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={4}
                  className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition resize-none"
                />
              </div>
            </div>
          </div>

          {/* Main Image */}
          <div className="bg-white rounded-3xl border border-gray-100 p-5 sm:p-8 shadow-sm">
            <h2 className="font-bold text-gray-900 mb-6">Əsas Şəkil</h2>
            <div className="flex flex-col sm:flex-row items-start gap-6">
              {mainImage && (
                <img src={getImageUrl(mainImage)} alt="Əsas şəkil" onError={fallbackToPlaceholder} className="w-32 h-32 object-cover rounded-xl border border-gray-200" />
              )}
              <div>
                <label htmlFor="product-main-image" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Yeni əsas şəkil seç</label>
                <input id="product-main-image" type="file" accept="image/*" onChange={handleMainImageChange} className="text-sm max-w-full" />
              </div>
            </div>
          </div>

          {/* Additional Images */}
          <div className="bg-white rounded-3xl border border-gray-100 p-5 sm:p-8 shadow-sm">
            <div className="flex items-center justify-between mb-6">
              <h2 className="font-bold text-gray-900">Əlavə Şəkillər</h2>
              <label className="min-h-11 flex items-center gap-2 text-sm font-bold text-orange-500 cursor-pointer hover:text-orange-600 transition">
                <ImagePlus size={18} /> Şəkil əlavə et
                <input type="file" accept="image/*" multiple onChange={handleNewImages} className="hidden" />
              </label>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 gap-4">
              {existingImages.map((img) => (
                <div key={img.id} className="relative">
                  <img src={getImageUrl(img.image)} alt="Məhsul şəkli" onError={fallbackToPlaceholder} className="w-full aspect-square object-cover rounded-xl border border-gray-200" />
                  {confirmDeleteId === img.id ? (
                    <div className="absolute inset-0 bg-black/70 rounded-xl flex flex-col items-center justify-center gap-2 p-2 text-center">
                      <p className="text-white text-xs font-bold">Şəkil silinsin?</p>
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={() => markImageForDelete(img.id)}
                          className="min-h-10 px-3 bg-red-500 text-white text-sm font-bold rounded-lg"
                        >
                          Sil
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteId(null)}
                          className="min-h-10 px-3 bg-white text-gray-900 text-sm font-bold rounded-lg"
                        >
                          Ləğv et
                        </button>
                      </div>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteId(img.id)}
                      aria-label="Şəkli sil"
                      className="absolute top-1.5 right-1.5 w-10 h-10 bg-red-500 text-white rounded-full flex items-center justify-center shadow-md active:bg-red-600"
                    >
                      <X size={18} />
                    </button>
                  )}
                </div>
              ))}
              {newImagePreviews.map((preview, idx) => (
                <div key={`new-${idx}`} className="relative">
                  <img src={preview} alt="" className="w-full aspect-square object-cover rounded-xl border-2 border-dashed border-orange-300" />
                  <button
                    type="button"
                    onClick={() => removeNewImage(idx)}
                    aria-label="Yeni şəkli çıxar"
                    className="absolute top-1.5 right-1.5 w-10 h-10 bg-red-500 text-white rounded-full flex items-center justify-center shadow-md active:bg-red-600"
                  >
                    <X size={18} />
                  </button>
                  <span className="absolute bottom-1 left-1 text-[10px] bg-orange-500 text-white px-1.5 py-0.5 rounded-full font-bold">Yeni</span>
                </div>
              ))}
            </div>
            {deleteImageIds.length > 0 && (
              <p className="text-xs font-medium text-orange-700 mt-3">
                {deleteImageIds.length} şəkil silinmək üçün seçilib. Dəyişiklikləri saxladıqda silinəcək.
              </p>
            )}
            {existingImages.length === 0 && newImagePreviews.length === 0 && (
              <p className="text-gray-400 text-sm text-center py-6">Hələ əlavə şəkil yoxdur.</p>
            )}
          </div>

          {/* Variants */}
          <div className="bg-white rounded-3xl border border-gray-100 p-5 sm:p-8 shadow-sm">
            <div className="flex items-center justify-between gap-3 mb-6">
              <h2 className="font-bold text-gray-900">Variantlar (Ölçü / Rəng / Qiymət / Stok)</h2>
              <button
                type="button"
                onClick={addVariant}
                className="min-h-11 shrink-0 flex items-center gap-2 text-sm font-bold text-orange-500 hover:text-orange-600 transition"
              >
                <Plus size={18} /> Yeni Variant
              </button>
            </div>

            {variants.length === 0 ? (
              <p className="text-gray-400 text-sm text-center py-6">Heç bir variant yoxdur. Ən azı bir variant əlavə edin.</p>
            ) : (
              <div className="flex flex-col gap-4">
                {/* Header */}
                <div className="hidden sm:grid grid-cols-[1fr_1fr_1fr_1fr_auto] gap-3 text-xs font-bold text-gray-500 uppercase tracking-wider px-1">
                  <span>Bədən Ölçüsü</span>
                  <span>Rəng</span>
                  <span>Qiymət (₼)</span>
                  <span>Stok</span>
                  <span className="w-10"></span>
                </div>

                {variants.map((variant, index) => (
                  <div key={index} className="grid grid-cols-2 sm:grid-cols-[1fr_1fr_1fr_1fr_auto] gap-3 items-end sm:items-center bg-gray-50 sm:bg-transparent border border-gray-100 sm:border-0 p-3 sm:p-0 rounded-2xl">
                    <div className="min-w-0">
                    <label htmlFor={`variant-${index}-size`} className="sm:hidden block text-xs font-bold text-gray-500 mb-1 uppercase tracking-wider">Ölçü</label>
                    {customSizeMode[index] ? (
                      <div className="relative">
                        <input
                          type="text"
                          id={`variant-${index}-size`}
                          value={variant.size}
                          onChange={(e) => updateVariant(index, 'size', e.target.value)}
                          placeholder="Məs: 39, 43, Standart..."
                          className="w-full bg-white sm:bg-gray-50 border border-gray-200 rounded-xl px-3 py-2.5 outline-none focus:border-orange-500 transition text-base sm:text-sm pr-10"
                          autoFocus
                        />
                        <button
                          type="button"
                          onClick={() => setCustomSizeMode((prev) => ({ ...prev, [index]: false }))}
                          aria-label="Siyahıdan seç"
                          className="absolute right-0 top-1/2 -translate-y-1/2 w-10 h-10 flex items-center justify-center text-gray-400 hover:text-red-500 transition"
                        >
                          <X size={14} />
                        </button>
                      </div>
                    ) : (
                      <select
                        id={`variant-${index}-size`}
                        value={variant.size || ''}
                        onChange={(e) => {
                          if (e.target.value === 'custom_add') {
                            setCustomSizeMode((prev) => ({ ...prev, [index]: true }));
                            updateVariant(index, 'size', '');
                          } else {
                            updateVariant(index, 'size', e.target.value);
                          }
                        }}
                        className="w-full bg-white sm:bg-gray-50 border border-gray-200 rounded-xl px-3 py-2.5 outline-none focus:border-orange-500 transition text-base sm:text-sm"
                      >
                        <option value="">Ölçü seçin...</option>
                        {PREDEFINED_SIZES.map((s) => (
                          <option key={s} value={s}>
                            {s}
                          </option>
                        ))}
                        {!PREDEFINED_SIZES.includes(variant.size) && variant.size && (
                          <option value={variant.size}>{variant.size}</option>
                        )}
                        <option value="custom_add" className="font-bold text-orange-500">
                          + Yeni Ölçü Yaz...
                        </option>
                      </select>
                    )}
                    </div>
                    <div className="min-w-0">
                    <label htmlFor={`variant-${index}-color`} className="sm:hidden block text-xs font-bold text-gray-500 mb-1 uppercase tracking-wider">Rəng</label>

                    {customColorMode[index] ? (
                      <div className="relative">
                        <input
                          type="text"
                          id={`variant-${index}-color`}
                          value={variant.color}
                          onChange={(e) => updateVariant(index, 'color', e.target.value)}
                          placeholder="Rəng yazın..."
                          className="w-full bg-white sm:bg-gray-50 border border-gray-200 rounded-xl px-3 py-2.5 outline-none focus:border-orange-500 transition text-base sm:text-sm pr-10"
                          autoFocus
                        />
                        <button 
                          type="button" 
                          onClick={() => setCustomColorMode(prev => ({...prev, [index]: false}))}
                          aria-label="Siyahıdan seç"
                          className="absolute right-0 top-1/2 -translate-y-1/2 w-10 h-10 flex items-center justify-center text-gray-400 hover:text-red-500 transition"
                        >
                          <X size={14} />
                        </button>
                      </div>
                    ) : (
                      <select
                        id={`variant-${index}-color`}
                        value={PREDEFINED_COLORS.includes(variant.color) ? variant.color : (variant.color ? variant.color : '')}
                        onChange={(e) => {
                          if (e.target.value === 'custom_add') {
                            setCustomColorMode(prev => ({...prev, [index]: true}));
                            updateVariant(index, 'color', '');
                          } else {
                            updateVariant(index, 'color', e.target.value);
                          }
                        }}
                        className="w-full bg-white sm:bg-gray-50 border border-gray-200 rounded-xl px-3 py-2.5 outline-none focus:border-orange-500 transition text-base sm:text-sm"
                      >
                        <option value="">Rəng seçin...</option>
                        {PREDEFINED_COLORS.map(c => <option key={c} value={c}>{c}</option>)}
                        {!PREDEFINED_COLORS.includes(variant.color) && variant.color && <option value={variant.color}>{variant.color}</option>}
                        <option value="custom_add" className="font-bold text-orange-500">+ Yeni Rəng Yaz...</option>
                      </select>
                    )}
                    </div>
                    <div className="min-w-0">
                      <label htmlFor={`variant-${index}-price`} className="sm:hidden block text-xs font-bold text-gray-500 mb-1 uppercase tracking-wider">Qiymət (₼)</label>
                      <input
                        id={`variant-${index}-price`}
                        type="number"
                        inputMode="decimal"
                        step="0.01"
                        min="0"
                        placeholder="0.00"
                        aria-label="Qiymət (₼)"
                        value={variant.price}
                        onChange={(e) => updateVariant(index, 'price', e.target.value)}
                        className="w-full bg-white sm:bg-gray-50 border border-gray-200 rounded-xl px-3 py-2.5 outline-none focus:border-orange-500 transition text-base sm:text-sm"
                      />
                    </div>
                    <div className="min-w-0">
                      <label htmlFor={`variant-${index}-stock`} className="sm:hidden block text-xs font-bold text-gray-500 mb-1 uppercase tracking-wider">Stok (ədəd)</label>
                      <input
                        id={`variant-${index}-stock`}
                        type="number"
                        inputMode="numeric"
                        step="1"
                        min="0"
                        placeholder="0"
                        aria-label="Stok (ədəd)"
                        value={variant.stock}
                        onChange={(e) => updateVariant(index, 'stock', e.target.value)}
                        className="w-full bg-white sm:bg-gray-50 border border-gray-200 rounded-xl px-3 py-2.5 outline-none focus:border-orange-500 transition text-base sm:text-sm"
                      />
                    </div>
                    <button
                      type="button"
                      onClick={() => removeVariant(index)}
                      aria-label="Variantı sil"
                      className="col-span-2 sm:col-span-1 w-full sm:w-11 h-11 flex items-center justify-center gap-2 text-sm font-bold text-red-500 sm:text-red-400 hover:text-red-600 bg-red-50 sm:bg-transparent hover:bg-red-50 rounded-xl transition"
                    >
                      <Trash2 size={18} />
                      <span className="sm:hidden">Variantı sil</span>
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* M2: sticky Save + status, always visible at 375px */}
          <StickyActionBar
            status={error ? { type: 'error', text: error } : success ? { type: 'success', text: success } : null}
            onDismiss={() => {
              setError('');
              setSuccess('');
            }}
            className="-mx-4 sm:mx-0 sm:rounded-2xl sm:border"
          >
            <button
              type="submit"
              disabled={saving}
              className="w-full sm:w-auto min-h-12 flex items-center justify-center gap-2 bg-orange-500 text-white font-bold px-10 rounded-xl hover:bg-orange-600 transition shadow-sm shadow-orange-200 disabled:opacity-70"
            >
              <Save size={20} />
              {saving ? 'Saxlanılır...' : 'Dəyişiklikləri Saxla'}
            </button>
          </StickyActionBar>
        </form>

        {/* Danger Zone */}
        <div className="mt-10">
          <h2 className="text-xl font-bold text-gray-900 mb-6">Təhlükəli Əməliyyatlar</h2>
          <div className="flex flex-col md:flex-row gap-6">
            <div className="flex-1 bg-yellow-50 border border-yellow-100 rounded-3xl p-8 flex flex-col items-start justify-between">
              <div className="mb-6">
                <h3 className="text-yellow-800 font-bold text-lg mb-1">Məhsulu Deaktiv/Aktiv Et</h3>
                <p className="text-yellow-700/80 text-sm">
                  {status === 'PUBLISHED' 
                    ? 'Bu əməliyyat məhsulunuzu platformadan müvəqqəti gizlədəcək, amma silməyəcək.'
                    : 'Bu əməliyyat məhsulunuzu yenidən platformada görünür edəcək.'}
                </p>
              </div>
              <button 
                type="button"
                onClick={handleDeactivate}
                disabled={saving}
                className="bg-yellow-500 text-white font-bold px-6 py-3 rounded-xl hover:bg-yellow-600 transition disabled:opacity-70"
              >
                {status === 'PUBLISHED' ? 'Məhsulu Deaktiv Et' : 'Məhsulu Aktivləşdir'}
              </button>
            </div>

            <div className="flex-1 bg-red-50 border border-red-100 rounded-3xl p-8 flex flex-col items-start justify-between">
              <div className="mb-6">
                <h3 className="text-red-800 font-bold text-lg mb-1">Məhsulu Sil</h3>
                <p className="text-red-600/80 text-sm">Bu əməliyyat məhsulunuzu və bütün bağlı məlumatları verilənlər bazasından tamamilə siləcək.</p>
              </div>
              <button 
                type="button"
                onClick={handleDelete}
                disabled={saving}
                className="bg-red-600 text-white font-bold px-6 py-3 rounded-xl hover:bg-red-700 transition disabled:opacity-70 flex items-center gap-2"
              >
                <Trash2 size={18} /> Birdəfəlik Sil
              </button>
            </div>
          </div>
        </div>

      </div>
    </SellerLayout>
  );
};
