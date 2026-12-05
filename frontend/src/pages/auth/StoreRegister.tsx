import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Store, Globe, MapPin } from 'lucide-react';
import { OtpStep } from '../../components/OtpStep';
import { AccountTypeSwitch } from '../../components/AccountTypeSwitch';
import { SEO } from '../../components/SEO';
import { WhatsAppCard } from '../../components/WhatsAppCard';
import { parseApiError, errorMessage } from '../../utils/apiErrors';

const INLINE_ERROR_FIELDS = [
  'first_name',
  'last_name',
  'username',
  'email',
  'password',
  'name',
  'whatsapp_number',
  'store_type',
  'city',
  'district',
  'address',
  'instagram_url',
  'tiktok_url',
  'other_url',
  'description',
  'terms_accepted',
] as const;

const inputClass = (hasError: boolean) =>
  `w-full bg-gray-50 border rounded-xl px-4 py-3 text-base outline-none transition ${
    hasError ? 'border-red-400 focus:border-red-500' : 'border-gray-200 focus:border-orange-500'
  }`;

const labelClass = 'block text-xs font-bold text-gray-500 mb-2 uppercase tracking-wider';

const FieldError = ({ id, text }: { id: string; text?: string }) =>
  text ? (
    <p id={id} className="mt-1.5 text-sm font-medium text-red-600">
      {text}
    </p>
  ) : null;

const SectionTitle = ({ children }: { children: React.ReactNode }) => (
  <div className="relative mt-4 mb-1">
    <div className="absolute inset-0 flex items-center">
      <div className="w-full border-t border-gray-200"></div>
    </div>
    <div className="relative flex justify-center">
      <span className="px-2 bg-white text-gray-500 font-bold uppercase tracking-wider text-xs">{children}</span>
    </div>
  </div>
);

type StoreType = '' | 'ONLINE' | 'PHYSICAL';

const initialForm = {
  first_name: '',
  last_name: '',
  username: '',
  email: '',
  password: '',
  name: '',
  whatsapp_number: '',
  store_type: '' as StoreType,
  city: '',
  district: '',
  address: '',
  instagram_url: '',
  tiktok_url: '',
  other_url: '',
  description: '',
  terms_accepted: false,
};

export const StoreRegister = () => {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [step, setStep] = useState<'register' | 'otp'>('register');
  const [otp, setOtp] = useState('');
  const [formData, setFormData] = useState(initialForm);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});

  const clearFieldError = (name: string) => {
    if (fieldErrors[name]) {
      setFieldErrors((prev) => {
        const next = { ...prev };
        delete next[name];
        return next;
      });
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    clearFieldError(name);
  };

  const setStoreType = (value: 'ONLINE' | 'PHYSICAL') => {
    setFormData((prev) => ({ ...prev, store_type: value }));
    clearFieldError('store_type');
  };

  const handleTermsChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData((prev) => ({ ...prev, terms_accepted: e.target.checked }));
    clearFieldError('terms_accepted');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setFieldErrors({});

    const isPhysical = formData.store_type === 'PHYSICAL';
    const payload = {
      ...formData,
      city: isPhysical ? formData.city : '',
      district: isPhysical ? formData.district : '',
      address: isPhysical ? formData.address : '',
    };

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/auth/store-register/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const data = await res.json().catch(() => ({}));

      if (!res.ok) {
        const parsed = parseApiError(data, 'Müraciət zamanı xəta baş verdi.', INLINE_ERROR_FIELDS);
        setFieldErrors(parsed.fields);
        throw new Error(parsed.message);
      }

      setStep('otp');
    } catch (err: unknown) {
      setError(errorMessage(err, 'Müraciət zamanı xəta baş verdi.'));
    } finally {
      setLoading(false);
    }
  };

  const handleOtpSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/auth/verify-email/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: formData.email, otp }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.error || 'OTP xətası.');
      }

      login(data);
      navigate('/seller/dashboard');
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (step === 'otp') {
    return (
      <>
        <SEO title="E-poçt Təsdiqi" noindex={true} />
        <OtpStep
          email={formData.email}
          error={error}
          setError={setError}
          loading={loading}
          otp={otp}
          setOtp={setOtp}
          onSubmit={handleOtpSubmit}
          apiBase={import.meta.env.VITE_API_URL}
        />
      </>
    );
  }

  const isPhysical = formData.store_type === 'PHYSICAL';

  const textField = (
    key: 'first_name' | 'last_name' | 'username' | 'email' | 'password' | 'name' | 'city' | 'district' | 'address',
    label: string,
    opts: {
      type?: string;
      placeholder?: string;
      autoComplete?: string;
      inputMode?: React.HTMLAttributes<HTMLInputElement>['inputMode'];
      required?: boolean;
      noCaps?: boolean;
    } = {}
  ) => {
    const id = `store-reg-${key}`;
    const err = fieldErrors[key];
    return (
      <div>
        <label htmlFor={id} className={labelClass}>{label}</label>
        <input
          id={id}
          name={key}
          type={opts.type || 'text'}
          value={formData[key]}
          onChange={handleChange}
          autoComplete={opts.autoComplete}
          inputMode={opts.inputMode}
          autoCapitalize={opts.noCaps ? 'none' : undefined}
          autoCorrect={opts.noCaps ? 'off' : undefined}
          spellCheck={opts.noCaps ? false : undefined}
          aria-invalid={Boolean(err)}
          aria-describedby={err ? `${id}-error` : undefined}
          className={inputClass(Boolean(err))}
          placeholder={opts.placeholder}
          required={opts.required !== false}
        />
        <FieldError id={`${id}-error`} text={err} />
      </div>
    );
  };

  const urlField = (key: 'instagram_url' | 'tiktok_url' | 'other_url', label: string, placeholder: string) => {
    const id = `store-reg-${key}`;
    const err = fieldErrors[key];
    return (
      <div>
        <label htmlFor={id} className={labelClass}>{label}</label>
        <input
          id={id}
          name={key}
          type="text"
          inputMode="url"
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          value={formData[key]}
          onChange={handleChange}
          aria-invalid={Boolean(err)}
          aria-describedby={err ? `${id}-error` : undefined}
          className={inputClass(Boolean(err))}
          placeholder={placeholder}
        />
        <FieldError id={`${id}-error`} text={err} />
      </div>
    );
  };

  const storeTypeOptions: { value: 'ONLINE' | 'PHYSICAL'; title: string; desc: string; Icon: typeof Globe }[] = [
    { value: 'ONLINE', title: 'Onlayn', desc: 'Yalnız internet üzərindən', Icon: Globe },
    { value: 'PHYSICAL', title: 'Fiziki mağaza', desc: 'Ünvanı olan mağaza', Icon: MapPin },
  ];

  return (
    <div className="min-h-screen bg-[#fcfbf8] px-4 py-6 sm:py-12 flex justify-center">
      <SEO title="Mağaza Müraciəti" noindex={true} />
      <div className="bg-white rounded-3xl border border-gray-100 p-5 sm:p-10 max-w-xl w-full shadow-xl self-start min-w-0">
        <AccountTypeSwitch active="seller" />
        <div className="text-center mb-8">
          <div className="w-16 h-16 bg-orange-100 text-orange-500 rounded-full flex items-center justify-center mx-auto mb-6">
            <Store size={32} />
          </div>
          <h1 className="font-serif text-2xl font-bold text-gray-900 mb-2">Mağaza yarat</h1>
          <p className="text-gray-600">
            Məlumatlarınızı doldurun. Müraciətiniz yoxlandıqdan sonra mağazanız aktivləşdiriləcək.
          </p>
        </div>

        {error && (
          <div role="alert" className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium text-center">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col gap-5" noValidate={false}>
          <SectionTitle>Hesab məlumatları</SectionTitle>

          {textField('first_name', 'Ad', { autoComplete: 'given-name', placeholder: 'Aysel' })}
          {textField('last_name', 'Soyad', { autoComplete: 'family-name', placeholder: 'Məmmədova' })}
          {textField('username', 'İstifadəçi adı', {
            autoComplete: 'username',
            placeholder: 'zara_baku',
            noCaps: true,
          })}
          {textField('email', 'Email', {
            type: 'email',
            autoComplete: 'email',
            inputMode: 'email',
            placeholder: 'shop@example.com',
            noCaps: true,
          })}
          {textField('password', 'Şifrə', {
            type: 'password',
            autoComplete: 'new-password',
            placeholder: '••••••••',
          })}

          <SectionTitle>Mağaza məlumatları</SectionTitle>

          {textField('name', 'Mağaza adı', { placeholder: 'Zara Baku' })}

          <div>
            <label htmlFor="store-reg-whatsapp_number" className={labelClass}>WhatsApp nömrəsi</label>
            <input
              id="store-reg-whatsapp_number"
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              name="whatsapp_number"
              value={formData.whatsapp_number}
              onChange={handleChange}
              aria-invalid={Boolean(fieldErrors.whatsapp_number)}
              aria-describedby={
                fieldErrors.whatsapp_number
                  ? 'store-reg-whatsapp_number-error store-reg-whatsapp-hint'
                  : 'store-reg-whatsapp-hint'
              }
              className={inputClass(Boolean(fieldErrors.whatsapp_number))}
              placeholder="050 123 45 67"
              required
            />
            <p id="store-reg-whatsapp-hint" className="mt-1.5 text-xs text-gray-500">
              Alıcılar sizə bu nömrə ilə WhatsApp-da yazacaq.
            </p>
            <FieldError id="store-reg-whatsapp_number-error" text={fieldErrors.whatsapp_number} />
          </div>

          <fieldset
            aria-describedby={fieldErrors.store_type ? 'store-reg-store_type-error' : undefined}
            className="min-w-0"
          >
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
                      onChange={() => setStoreType(value)}
                      className="sr-only"
                      required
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
            <FieldError id="store-reg-store_type-error" text={fieldErrors.store_type} />
          </fieldset>

          {isPhysical && (
            <div className="flex flex-col gap-5">
              {textField('city', 'Şəhər', { autoComplete: 'address-level2', placeholder: 'Bakı' })}
              {textField('district', 'Rayon/ərazi', { placeholder: 'Nəsimi' })}
              {textField('address', 'Tam ünvan', { autoComplete: 'street-address', placeholder: 'Küçə, bina, mərtəbə' })}
            </div>
          )}

          <SectionTitle>Sosial şəbəkələr</SectionTitle>
          <p className="text-xs text-gray-500 -mt-2 text-center">İstəyə bağlıdır — yoxlamanı sürətləndirir</p>

          {urlField('instagram_url', 'Instagram', 'https://instagram.com/...')}
          {urlField('tiktok_url', 'TikTok', 'https://tiktok.com/@...')}
          {urlField('other_url', 'Digər link', 'https://...')}

          <div>
            <label htmlFor="store-reg-description" className={labelClass}>Qısa təsvir</label>
            <textarea
              id="store-reg-description"
              name="description"
              rows={4}
              value={formData.description}
              onChange={handleChange}
              aria-invalid={Boolean(fieldErrors.description)}
              aria-describedby={fieldErrors.description ? 'store-reg-description-error' : undefined}
              className={`${inputClass(Boolean(fieldErrors.description))} resize-y`}
              placeholder="Mağazanız və satdığınız məhsullar haqqında qısa məlumat"
            />
            <FieldError id="store-reg-description-error" text={fieldErrors.description} />
          </div>

          <div>
            <label htmlFor="store-reg-terms_accepted" className="flex items-start gap-3 cursor-pointer min-h-[44px]">
              <input
                id="store-reg-terms_accepted"
                type="checkbox"
                name="terms_accepted"
                checked={formData.terms_accepted}
                onChange={handleTermsChange}
                aria-invalid={Boolean(fieldErrors.terms_accepted)}
                aria-describedby={fieldErrors.terms_accepted ? 'store-reg-terms_accepted-error' : undefined}
                className="mt-0.5 w-6 h-6 shrink-0 accent-orange-500"
                required
              />
              <span className="text-sm text-gray-700">
                <Link
                  to="/seller-terms"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-orange-600 font-semibold underline"
                >
                  Satıcı qaydalarını
                </Link>{' '}
                oxudum və qəbul edirəm.
              </span>
            </label>
            <FieldError id="store-reg-terms_accepted-error" text={fieldErrors.terms_accepted} />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-orange-500 text-white font-bold py-4 min-h-[56px] rounded-xl mt-2 hover:bg-orange-600 transition shadow-sm shadow-orange-200 disabled:opacity-70 flex items-center justify-center gap-2 text-lg"
          >
            {loading ? 'Göndərilir...' : (
              <>Müraciət göndər <Store size={22} /></>
            )}
          </button>
        </form>

        <div className="mt-10">
          <WhatsAppCard message="Salam, AzCloth-da mağaza yaratmaq istəyirəm." />
        </div>
      </div>
    </div>
  );
};
