import { useCallback, useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Store, Save, Image as ImageIcon, Ban, EyeOff, Mail, Globe, MapPin, Send } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { SellerLayout } from '../../components/SellerLayout';
import { StickyActionBar } from '../../components/StickyActionBar';
import {
  ApplicationStatusCard,
  type StoreApplicationEntry,
} from '../../components/seller/ApplicationStatusCard';
import { siteConfig, supportEmailLink } from '../../config/site';
import { errorMessage, NETWORK_ERROR_MESSAGE, parseApiError } from '../../utils/apiErrors';
import { fallbackToPlaceholder, getImageUrl } from '../../utils/url';

const INLINE_ERROR_FIELDS = ['name', 'theme', 'whatsapp_number', 'phone', 'instagram_url', 'tiktok_url', 'address', 'description', 'store_type', 'city', 'district', 'other_url'] as const;

const inputClass = (hasError: boolean) =>
  `w-full bg-gray-50 border rounded-xl px-4 py-3 outline-none transition ${
    hasError ? 'border-red-400 focus:border-red-500' : 'border-gray-200 focus:border-orange-500'
  }`;

const storeTypeOptions: { value: 'ONLINE' | 'PHYSICAL'; title: string; desc: string; Icon: typeof Globe }[] = [
  { value: 'ONLINE', title: 'Onlayn', desc: 'Yalnız internet üzərindən', Icon: Globe },
  { value: 'PHYSICAL', title: 'Fiziki mağaza', desc: 'Ünvanı olan mağaza', Icon: MapPin },
];

const labelClass = 'block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider';

const FieldError = ({ id, text }: { id: string; text?: string }) =>
  text ? (
    <p id={id} className="mt-1.5 text-sm font-medium text-red-600">
      {text}
    </p>
  ) : null;

export const Settings = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  // Server-side validation errors shown under the matching input (e.g. invalid WhatsApp number).
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const [formData, setFormData] = useState({
    name: '',
    description: '',
    phone: '',
    whatsapp_number: '',
    address: '',
    instagram_url: '',
    tiktok_url: '',
    theme: 'modern',
    status: '',
    suspension_reason: '',
    store_type: '',
    city: '',
    district: '',
    other_url: '',
  });
  const [application, setApplication] = useState<StoreApplicationEntry[]>([]);

  const isRejected = formData.status === 'REJECTED';
  // PENDING_EMAIL / PENDING: the application is under review, so the profile cannot be changed.
  const isReadOnly = formData.status === 'PENDING_EMAIL' || formData.status === 'PENDING';

  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [coverFile, setCoverFile] = useState<File | null>(null);

  const [previewLogo, setPreviewLogo] = useState<string | null>(null);
  const [previewCover, setPreviewCover] = useState<string | null>(null);

  const fetchStoreData = useCallback(() => {
    const token = localStorage.getItem('azcloth_token');
    fetch(`${import.meta.env.VITE_API_URL}/api/seller/store/`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (res) => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(data.error || data.detail || 'Mağaza məlumatları yüklənmədi.');
        }
        return data;
      })
      .then((data) => {
        setFormData({
          name: data.name || '',
          description: data.description || '',
          phone: data.phone || '',
          whatsapp_number: data.whatsapp_number || '',
          address: data.address || '',
          instagram_url: data.instagram_url || '',
          tiktok_url: data.tiktok_url || '',
          theme: data.theme || 'modern',
          status: data.status || '',
          suspension_reason: data.suspension_reason || '',
          store_type: data.store_type || '',
          city: data.city || '',
          district: data.district || '',
          other_url: data.other_url || '',
        });
        setApplication(Array.isArray(data.application) ? data.application : []);
        setPreviewLogo(data.logo ? getImageUrl(data.logo) : null);
        setPreviewCover(data.cover_image ? getImageUrl(data.cover_image) : null);
        setLoading(false);
      })
      .catch((err: unknown) => {
        console.error(err);
        setMessage({ type: 'error', text: errorMessage(err, 'Mağaza məlumatları yüklənərkən xəta baş verdi.') });
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    if (!user || user.role !== 'SELLER') {
      navigate('/login');
      return;
    }

    fetchStoreData();
  }, [user, navigate, fetchStoreData]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
    if (fieldErrors[e.target.name]) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next[e.target.name];
        return next;
      });
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>, type: 'logo' | 'cover') => {
    const file = e.target.files?.[0];
    if (file) {
      if (type === 'logo') {
        setLogoFile(file);
        setPreviewLogo(URL.createObjectURL(file));
      } else {
        setCoverFile(file);
        setPreviewCover(URL.createObjectURL(file));
      }
    }
  };

  // PATCHes the form. Returns true on success; on failure the error state is already set.
  const patchStore = async (successText: string | null): Promise<boolean> => {
    const data = new FormData();
    data.append('name', formData.name);
    data.append('description', formData.description);
    data.append('phone', formData.phone);
    data.append('whatsapp_number', formData.whatsapp_number);
    data.append('address', formData.address);
    data.append('instagram_url', formData.instagram_url);
    data.append('tiktok_url', formData.tiktok_url);
    data.append('theme', formData.theme);
    if (isRejected) {
      // Application fields are only editable while REJECTED. ONLINE shops carry no address.
      const physical = formData.store_type === 'PHYSICAL';
      if (formData.store_type) data.append('store_type', formData.store_type);
      data.set('address', physical ? formData.address : '');
      data.append('city', physical ? formData.city : '');
      data.append('district', physical ? formData.district : '');
      data.append('other_url', formData.other_url);
    }

    if (logoFile) data.append('logo', logoFile);
    if (coverFile) data.append('cover_image', coverFile);

    try {
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/store/`, {
        method: 'PATCH',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: data,
      });

      if (res.ok) {
        const updated = await res.json().catch(() => ({}));
        if (updated.logo) setPreviewLogo(getImageUrl(updated.logo));
        if (updated.cover_image) setPreviewCover(getImageUrl(updated.cover_image));
        // Backend normalises numbers to 994XXXXXXXXX; show the saved form if it is returned.
        setFormData((prev) => ({
          ...prev,
          whatsapp_number: typeof updated.whatsapp_number === 'string' ? updated.whatsapp_number : prev.whatsapp_number,
          phone: typeof updated.phone === 'string' ? updated.phone : prev.phone,
        }));
        if (successText) setMessage({ type: 'success', text: successText });
        return true;
      }
      const errorData = await res.json().catch(() => ({}));
      const parsed = parseApiError(errorData, 'Xəta baş verdi.', INLINE_ERROR_FIELDS);
      setFieldErrors(parsed.fields);
      setMessage({ type: 'error', text: parsed.message });
      return false;
    } catch {
      setMessage({ type: 'error', text: NETWORK_ERROR_MESSAGE });
      return false;
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isReadOnly) return;
    setSaving(true);
    setMessage(null);
    setFieldErrors({});
    try {
      await patchStore('Məlumatlar uğurla yadda saxlanıldı!');
    } finally {
      setSaving(false);
    }
  };

  // REJECTED -> PENDING: save the corrections first, then resubmit. Both calls can answer 400
  // with field errors (e.g. missing address for a physical shop); they share one error mapping.
  const handleResubmit = async () => {
    if (!isRejected) return;
    setSaving(true);
    setMessage(null);
    setFieldErrors({});
    try {
      const saved = await patchStore(null);
      if (!saved) return;
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/store/resubmit/`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setLogoFile(null);
        setCoverFile(null);
        setMessage({ type: 'success', text: 'Müraciətiniz yenidən göndərildi və yoxlamaya alındı.' });
        fetchStoreData();
      } else {
        const errorData = await res.json().catch(() => ({}));
        const parsed = parseApiError(errorData, 'Müraciət yenidən göndərilə bilmədi.', INLINE_ERROR_FIELDS);
        setFieldErrors(parsed.fields);
        setMessage({ type: 'error', text: parsed.message });
      }
    } catch {
      setMessage({ type: 'error', text: NETWORK_ERROR_MESSAGE });
    } finally {
      setSaving(false);
    }
  };

  // Sellers may only hide their store (ACTIVE -> INACTIVE). Reactivation is admin-only;
  // the backend rejects a seller's status=ACTIVE with 403.
  const handleHideStore = async () => {
    if (formData.status !== 'ACTIVE') return;

    if (
      !window.confirm(
        'Gizlətdikdən sonra mağazanı yalnız AzCloth admini yenidən aktivləşdirə bilər. Davam edilsin?'
      )
    ) {
      return;
    }

    try {
      const token = localStorage.getItem('azcloth_token');
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/store/`, {
        method: 'PATCH',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ status: 'INACTIVE' }),
      });

      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        setMessage({ type: 'success', text: 'Mağaza gizlədildi.' });
        fetchStoreData();
      } else {
        // Show the server's message (e.g. 403 "Mağazanı yalnız admin aktivləşdirə bilər.").
        const parsed = parseApiError(data, 'Status dəyişdirilə bilmədi.', ['status']);
        setMessage({ type: 'error', text: parsed.fields.status || parsed.message });
      }
    } catch {
      setMessage({ type: 'error', text: NETWORK_ERROR_MESSAGE });
    }
  };

  if (loading) {
    return (
      <SellerLayout>
        <div className="p-10 text-center">Yüklənir...</div>
      </SellerLayout>
    );
  }

  const isSuspended = formData.status === 'SUSPENDED';
  const reactivationEmailLink =
    formData.status === 'INACTIVE'
      ? supportEmailLink(
          'Mağazanın yenidən aktivləşdirilməsi',
          `Salam, AzCloth komandası.\n\n"${formData.name}" mağazasının yenidən aktivləşdirilməsini xahiş edirəm.\n\nTəşəkkürlər.`
        )
      : null;

  return (
    <SellerLayout>
      <SEO title="Tənzimləmələr" noindex={true} />
      <div className="max-w-4xl">
        <div className="flex justify-between items-center mb-8">
          <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900">Mağaza Tənzimləmələri</h1>
        </div>

        <ApplicationStatusCard status={formData.status} application={application} />

        {isSuspended && (
          <div className="mb-6 p-6 rounded-3xl bg-red-50 border border-red-200 flex items-start gap-4">
            <div className="w-10 h-10 bg-red-100 text-red-600 rounded-full flex items-center justify-center flex-shrink-0">
              <Ban size={20} />
            </div>
            <div>
              <h2 className="font-bold text-red-900 text-lg mb-1">Mağazanız Dayandırılıb (Suspended)</h2>
              <p className="text-red-700 text-sm leading-relaxed">
                Səbəb: {formData.suspension_reason || 'Platforma qaydalarına uyğunluq yoxlanışı.'}
              </p>
              <p className="text-red-600/80 text-xs mt-2">
                Mağaza dayandırıldığı müddətdə tənzimləmələri dəyişmək və ya mağazanı özbaşına aktiv etmək mümkün deyil. Zəhmət olmasa dəstək ilə əlaqə saxlayın.
              </p>
            </div>
          </div>
        )}

        <div className="bg-white rounded-3xl border border-gray-100 p-5 sm:p-8 shadow-sm">
          <form onSubmit={handleSubmit} className="flex flex-col gap-8">
            <fieldset disabled={isReadOnly} className="flex flex-col gap-8 min-w-0 border-0 p-0 m-0">
            <div className="flex flex-col md:flex-row gap-8 items-start">
              {/* Logo Upload */}
              <div className="flex flex-col items-center gap-4">
                <div className="relative w-32 h-32 rounded-full border-4 border-gray-100 overflow-hidden bg-gray-50 flex items-center justify-center group">
                  {previewLogo ? (
                    <img
                      src={previewLogo}
                      alt="Mağaza loqosu"
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        e.currentTarget.src =
                          'https://api.dicebear.com/9.x/initials/svg?seed=' +
                          encodeURIComponent(formData.name || 'Store');
                      }}
                    />
                  ) : (
                    <Store size={40} className="text-gray-300" />
                  )}
                  <label className="absolute inset-0 bg-black/50 text-white flex flex-col items-center justify-center opacity-0 group-hover:opacity-100 cursor-pointer transition">
                    <ImageIcon size={24} />
                    <span className="text-xs font-bold mt-1">Dəyiş</span>
                    <input type="file" className="hidden" accept="image/*" onChange={(e) => handleFileChange(e, 'logo')} />
                  </label>
                </div>
                <span className="text-xs font-bold text-gray-400 uppercase tracking-wider">Mağaza Loqosu</span>
              </div>

              {/* Cover Upload */}
              <div className="flex-1 w-full">
                <div className="relative w-full h-40 rounded-2xl border-4 border-gray-100 overflow-hidden bg-gray-50 flex items-center justify-center group">
                  {previewCover ? (
                    <img
                      src={previewCover}
                      alt="Mağaza üzlüyü"
                      className="w-full h-full object-cover"
                      onError={fallbackToPlaceholder}
                    />
                  ) : (
                    <span className="text-gray-400 font-medium flex items-center gap-2">
                      <ImageIcon /> Qapaq şəkli yüklə
                    </span>
                  )}
                  <label className="absolute inset-0 bg-black/50 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 cursor-pointer transition gap-2">
                    <ImageIcon size={24} /> <span className="font-bold">Yeni qapaq şəkli seç</span>
                    <input type="file" className="hidden" accept="image/*" onChange={(e) => handleFileChange(e, 'cover')} />
                  </label>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label htmlFor="store-name" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Mağaza Adı</label>
                <input
                  type="text"
                  id="store-name"
                  name="name"
                  value={formData.name}
                  onChange={handleChange}
                  aria-invalid={Boolean(fieldErrors.name)}
                  aria-describedby={fieldErrors.name ? 'store-name-error' : undefined}
                  className={inputClass(Boolean(fieldErrors.name))}
                />
                <FieldError id="store-name-error" text={fieldErrors.name} />
              </div>

              <div>
                <label htmlFor="store-theme" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Mağaza Şablonu</label>
                <select
                  id="store-theme"
                  name="theme"
                  value={formData.theme}
                  onChange={handleChange}
                  aria-invalid={Boolean(fieldErrors.theme)}
                  aria-describedby={fieldErrors.theme ? 'store-theme-error' : undefined}
                  className={`${inputClass(Boolean(fieldErrors.theme))} appearance-none`}
                >
                  <option value="modern">Modern (Canlı və müasir)</option>
                  <option value="minimal">Minimal (Sadə və təmiz)</option>
                  <option value="boutique">Boutique (Zərif və lüks)</option>
                  <option value="classic">Classic (Ənənəvi stil)</option>
                </select>
                <FieldError id="store-theme-error" text={fieldErrors.theme} />
              </div>
            </div>

            <div>
              <label htmlFor="store-description" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Açıqlama</label>
              <textarea
                id="store-description"
                name="description"
                value={formData.description}
                onChange={handleChange}
                rows={4}
                aria-invalid={Boolean(fieldErrors.description)}
                aria-describedby={fieldErrors.description ? 'store-description-error' : undefined}
                className={`${inputClass(Boolean(fieldErrors.description))} resize-none`}
                placeholder="Mağazanız haqqında məlumat..."
              ></textarea>
              <FieldError id="store-description-error" text={fieldErrors.description} />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label htmlFor="store-whatsapp" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">WhatsApp Nömrəsi</label>
                <input
                  id="store-whatsapp"
                  type="tel"
                  inputMode="tel"
                  autoComplete="tel"
                  name="whatsapp_number"
                  value={formData.whatsapp_number}
                  onChange={handleChange}
                  placeholder="050 123 45 67"
                  aria-invalid={Boolean(fieldErrors.whatsapp_number)}
                  aria-describedby={fieldErrors.whatsapp_number ? 'store-whatsapp-error store-whatsapp-hint' : 'store-whatsapp-hint'}
                  className={inputClass(Boolean(fieldErrors.whatsapp_number))}
                />
                <p id="store-whatsapp-hint" className="mt-1.5 text-xs text-gray-500">
                  Alıcılar sizə bu nömrə ilə WhatsApp-da yazacaq.
                </p>
                <FieldError id="store-whatsapp-error" text={fieldErrors.whatsapp_number} />
              </div>

              <div>
                <label htmlFor="store-phone" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Əlaqə Telefonu</label>
                <input
                  id="store-phone"
                  type="tel"
                  inputMode="tel"
                  autoComplete="tel"
                  name="phone"
                  value={formData.phone}
                  onChange={handleChange}
                  placeholder="050 123 45 67"
                  aria-invalid={Boolean(fieldErrors.phone)}
                  aria-describedby={fieldErrors.phone ? 'store-phone-error store-phone-hint' : 'store-phone-hint'}
                  className={inputClass(Boolean(fieldErrors.phone))}
                />
                <p id="store-phone-hint" className="mt-1.5 text-xs text-gray-500">
                  Yalnız mobil nömrə qəbul olunur.
                </p>
                <FieldError id="store-phone-error" text={fieldErrors.phone} />
              </div>

              <div>
                <label htmlFor="store-instagram" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Instagram Linki</label>
                <input
                  type="text"
                  inputMode="url"
                  autoCapitalize="none"
                  autoCorrect="off"
                  spellCheck={false}
                  id="store-instagram"
                  name="instagram_url"
                  value={formData.instagram_url}
                  onChange={handleChange}
                  placeholder="https://instagram.com/..."
                  aria-invalid={Boolean(fieldErrors.instagram_url)}
                  aria-describedby={fieldErrors.instagram_url ? 'store-instagram-error' : undefined}
                  className={inputClass(Boolean(fieldErrors.instagram_url))}
                />
                <FieldError id="store-instagram-error" text={fieldErrors.instagram_url} />
              </div>

              <div>
                <label htmlFor="store-tiktok" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">TikTok Linki</label>
                <input
                  type="text"
                  inputMode="url"
                  autoCapitalize="none"
                  autoCorrect="off"
                  spellCheck={false}
                  id="store-tiktok"
                  name="tiktok_url"
                  value={formData.tiktok_url}
                  onChange={handleChange}
                  placeholder="https://tiktok.com/@..."
                  aria-invalid={Boolean(fieldErrors.tiktok_url)}
                  aria-describedby={fieldErrors.tiktok_url ? 'store-tiktok-error' : undefined}
                  className={inputClass(Boolean(fieldErrors.tiktok_url))}
                />
                <FieldError id="store-tiktok-error" text={fieldErrors.tiktok_url} />
              </div>
            </div>

            {isRejected && (
              <>
                <fieldset className="min-w-0 border-0 p-0 m-0">
                  <legend className={labelClass}>Mağaza növü</legend>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {storeTypeOptions.map(({ value, title, desc, Icon }) => {
                      const selected = formData.store_type === value;
                      return (
                        <label
                          key={value}
                          className={`relative flex items-center gap-3 min-h-[56px] border-2 rounded-xl p-4 cursor-pointer transition ${
                            selected
                              ? 'border-orange-500 bg-orange-50/40 ring-2 ring-orange-500/20'
                              : fieldErrors.store_type
                                ? 'border-red-300 hover:bg-gray-50'
                                : 'border-gray-100 hover:border-gray-300 hover:bg-gray-50'
                          }`}
                        >
                          <input
                            type="radio"
                            name="store_type"
                            value={value}
                            checked={selected}
                            onChange={handleChange}
                            className="sr-only"
                          />
                          <span
                            className={`shrink-0 w-10 h-10 rounded-lg flex items-center justify-center ${
                              selected ? 'bg-orange-500 text-white' : 'bg-gray-100 text-gray-500'
                            }`}
                          >
                            <Icon size={20} />
                          </span>
                          <span className="min-w-0">
                            <span className="block font-bold text-gray-900 text-sm">{title}</span>
                            <span className="block text-xs text-gray-500 font-medium">{desc}</span>
                          </span>
                        </label>
                      );
                    })}
                  </div>
                  <FieldError id="store-type-error" text={fieldErrors.store_type} />
                </fieldset>

                {formData.store_type === 'PHYSICAL' && (
                  <div className="flex flex-col gap-6">
                    <div>
                      <label htmlFor="store-city" className={labelClass}>Şəhər</label>
                      <input
                        type="text"
                        id="store-city"
                        name="city"
                        value={formData.city}
                        onChange={handleChange}
                        autoComplete="address-level2"
                        placeholder="Bakı"
                        aria-invalid={Boolean(fieldErrors.city)}
                        aria-describedby={fieldErrors.city ? 'store-city-error' : undefined}
                        className={inputClass(Boolean(fieldErrors.city))}
                      />
                      <FieldError id="store-city-error" text={fieldErrors.city} />
                    </div>
                    <div>
                      <label htmlFor="store-district" className={labelClass}>Rayon/ərazi</label>
                      <input
                        type="text"
                        id="store-district"
                        name="district"
                        value={formData.district}
                        onChange={handleChange}
                        placeholder="Nəsimi"
                        aria-invalid={Boolean(fieldErrors.district)}
                        aria-describedby={fieldErrors.district ? 'store-district-error' : undefined}
                        className={inputClass(Boolean(fieldErrors.district))}
                      />
                      <FieldError id="store-district-error" text={fieldErrors.district} />
                    </div>
                    <div>
                      <label htmlFor="store-address" className={labelClass}>Tam ünvan</label>
                      <input
                        type="text"
                        id="store-address"
                        name="address"
                        value={formData.address}
                        onChange={handleChange}
                        autoComplete="street-address"
                        placeholder="Küçə, bina, mərtəbə"
                        aria-invalid={Boolean(fieldErrors.address)}
                        aria-describedby={fieldErrors.address ? 'store-address-error' : undefined}
                        className={inputClass(Boolean(fieldErrors.address))}
                      />
                      <FieldError id="store-address-error" text={fieldErrors.address} />
                    </div>
                  </div>
                )}

                <div>
                  <label htmlFor="store-other-url" className={labelClass}>Digər link</label>
                  <input
                    type="text"
                    inputMode="url"
                    autoCapitalize="none"
                    autoCorrect="off"
                    spellCheck={false}
                    id="store-other-url"
                    name="other_url"
                    value={formData.other_url}
                    onChange={handleChange}
                    placeholder="https://..."
                    aria-invalid={Boolean(fieldErrors.other_url)}
                    aria-describedby={fieldErrors.other_url ? 'store-other-url-error' : undefined}
                    className={inputClass(Boolean(fieldErrors.other_url))}
                  />
                  <FieldError id="store-other-url-error" text={fieldErrors.other_url} />
                </div>
              </>
            )}

            {!isRejected && (
            <div>
              <label htmlFor="store-address" className="block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider">Mağaza Ünvanı</label>
              <input
                type="text"
                id="store-address"
                name="address"
                value={formData.address}
                onChange={handleChange}
                placeholder="Məs: Bakı, Nizami küç. 45"
                aria-invalid={Boolean(fieldErrors.address)}
                aria-describedby={fieldErrors.address ? 'store-address-error' : undefined}
                className={inputClass(Boolean(fieldErrors.address))}
              />
              <FieldError id="store-address-error" text={fieldErrors.address} />
            </div>
            )}
            </fieldset>

            {/* M2: sticky Save + status, always visible at 375px */}
            <StickyActionBar
              status={message}
              onDismiss={() => setMessage(null)}
              className="-mx-5 sm:-mx-8 -mb-5 sm:-mb-8 rounded-b-3xl"
            >
              <div className="flex flex-col sm:flex-row gap-3 w-full sm:w-auto">
              <button
                type="submit"
                disabled={saving || isSuspended || isReadOnly}
                className={`w-full sm:w-auto min-h-12 font-bold px-8 rounded-xl transition flex items-center justify-center gap-2 disabled:opacity-50 ${
                  isRejected
                    ? 'bg-white border border-gray-200 text-gray-900 hover:border-orange-500'
                    : 'bg-orange-500 text-white hover:bg-orange-600 shadow-sm shadow-orange-200'
                }`}
              >
                {saving ? (
                  'Yadda saxlanılır...'
                ) : (
                  <>
                    <Save size={20} /> Yadda Saxla
                  </>
                )}
              </button>
              {isRejected && (
                <button
                  type="button"
                  onClick={handleResubmit}
                  disabled={saving}
                  className="w-full sm:w-auto min-h-12 bg-orange-500 text-white font-bold px-8 rounded-xl hover:bg-orange-600 transition shadow-sm shadow-orange-200 flex items-center justify-center gap-2 disabled:opacity-50"
                >
                  <Send size={20} /> Yenidən göndər
                </button>
              )}
              </div>
            </StickyActionBar>
          </form>
        </div>

        {formData.status === 'ACTIVE' && (
          <div className="mt-12">
            <div className="bg-red-50 border border-red-100 rounded-3xl p-6 sm:p-8 flex flex-col md:flex-row items-center justify-between gap-4">
              <div>
                <h3 className="text-red-800 font-bold text-lg mb-1">Mağazanı gizlət</h3>
                <p className="text-red-600/80 text-sm">
                  Bu əməliyyat mağazanızı və məhsullarınızı platformadan gizlədəcək. Mağazanı yenidən yalnız AzCloth admini aktivləşdirə bilər.
                </p>
              </div>
              <button
                type="button"
                onClick={handleHideStore}
                className="w-full md:w-auto min-h-12 bg-red-600 text-white font-bold px-6 py-3 rounded-xl hover:bg-red-700 transition whitespace-nowrap"
              >
                Mağazanı gizlət
              </button>
            </div>
          </div>
        )}

        {formData.status === 'INACTIVE' && (
          <div className="mt-12">
            <div className="bg-gray-50 border border-gray-200 rounded-3xl p-6 sm:p-8 flex items-start gap-4">
              <div className="w-10 h-10 bg-gray-100 text-gray-600 rounded-full flex items-center justify-center flex-shrink-0">
                <EyeOff size={20} />
              </div>
              <div>
                <h3 className="text-gray-900 font-bold text-lg mb-1">Mağazanız gizlədilib</h3>
                <p className="text-gray-600 text-sm leading-relaxed">
                  Mağazanız və məhsullarınız hazırda alıcılara görünmür. Mağazanı yenidən görünən etmək üçün AzCloth ilə əlaqə saxlayın.
                </p>
                {reactivationEmailLink && (
                  <a
                    href={reactivationEmailLink}
                    className="mt-4 inline-flex items-center gap-2 min-h-12 px-5 rounded-xl bg-white border border-gray-200 text-gray-900 font-bold hover:border-orange-500 transition"
                  >
                    <Mail size={18} /> {siteConfig.contact.email}
                  </a>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </SellerLayout>
  );
};
