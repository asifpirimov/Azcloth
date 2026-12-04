import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { SEO } from '../../components/SEO';
import { SupportHelpLink } from '../../components/SupportHelpLink';

export const ForgotPassword = () => {
  const [step, setStep] = useState<'REQUEST' | 'CONFIRM' | 'DONE'>('REQUEST');
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [infoMsg, setInfoMsg] = useState('');
  const [cooldown, setCooldown] = useState(0);

  useEffect(() => {
    if (cooldown <= 0) return;
    const id = setInterval(() => setCooldown((c) => c - 1), 1000);
    return () => clearInterval(id);
  }, [cooldown]);

  const requestReset = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError('');
    setInfoMsg('');

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/auth/password-reset/request/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim().toLowerCase() }),
      });

      if (res.status === 429) {
        const retryAfter = parseInt(res.headers.get('Retry-After') || '60', 10);
        setCooldown(retryAfter);
        setError(`Çox tez-tez cəhd edirsiniz. ${retryAfter} saniyə sonra yenidən cəhd edin.`);
        return;
      }

      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.error || 'Sorğu göndərilərkən xəta baş verdi.');
      }

      setInfoMsg(data.message || 'Şifrə sıfırlama kodu email ünvanınıza göndərildi.');
      setCooldown(60);
      setStep('CONFIRM');
    } catch (err: any) {
      setError(err.message || 'Şəbəkə xətası baş verdi.');
    } finally {
      setLoading(false);
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (newPassword !== confirmPassword) {
      setError('Yeni şifrələr uyğun gəlmir.');
      return;
    }

    setLoading(true);
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/api/auth/password-reset/confirm/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: email.trim().toLowerCase(),
          otp: otp.trim(),
          new_password: newPassword,
        }),
      });

      if (res.status === 429) {
        const retryAfter = parseInt(res.headers.get('Retry-After') || '60', 10);
        setError(`Çox sayda yanlış cəhd. ${retryAfter} saniyə sonra yenidən cəhd edin.`);
        return;
      }

      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.error || 'Şifrə yenilənə bilmədi.');
      }

      setStep('DONE');
    } catch (err: any) {
      setError(err.message || 'Xəta baş verdi.');
    } finally {
      setLoading(false);
    }
  };

  if (step === 'DONE') {
    return (
      <div className="w-full max-w-md mx-auto mt-16 mb-16 p-8 bg-white rounded-3xl border border-gray-100 shadow-sm text-center">
        <SEO title="Şifrə Yeniləndi" noindex={true} />
        <h1 className="font-serif text-3xl font-bold text-gray-900 mb-3">Şifrə Yeniləndi</h1>
        <p className="text-gray-600 mb-8 text-sm">
          Şifrəniz uğurla dəyişdirildi. İndi yeni şifrənizlə hesabınıza daxil ola bilərsiniz.
        </p>
        <Link
          to="/login"
          className="inline-block w-full bg-gray-900 text-white font-bold py-3.5 rounded-xl hover:bg-gray-800 transition"
        >
          Daxil Ol
        </Link>
      </div>
    );
  }

  return (
    <div className="w-full max-w-md mx-auto mt-16 mb-16 p-8 bg-white rounded-3xl border border-gray-100 shadow-sm">
      <SEO title="Şifrəni Sıfırla" noindex={true} />
      <div className="text-center mb-8">
        <h1 className="font-serif text-3xl font-bold text-gray-900 mb-2">Şifrəni Sıfırla</h1>
        <p className="text-gray-500 text-sm">
          {step === 'REQUEST'
            ? 'Qeydiyyatdan keçdiyiniz e-poçt ünvanını daxil edin'
            : `${email} ünvanına göndərilən 6 rəqəmli kodu və yeni şifrənizi daxil edin`}
        </p>
      </div>

      {error && (
        <div className="mb-4 p-4 bg-red-50 text-red-600 rounded-xl text-sm font-medium">
          {error}
        </div>
      )}

      {infoMsg && !error && (
        <div className="mb-4 p-4 bg-green-50 text-green-700 rounded-xl text-sm font-medium">
          {infoMsg}
        </div>
      )}

      {step === 'REQUEST' ? (
        <form onSubmit={requestReset} className="flex flex-col gap-5">
          <div>
            <label className="block text-sm font-bold text-gray-900 mb-2">E-poçt ünvanı</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
              placeholder="ornek@email.com"
              required
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-gray-900 text-white font-bold py-3.5 rounded-xl hover:bg-gray-800 transition disabled:opacity-70"
          >
            {loading ? 'Göndərilir...' : 'Təsdiq Kodu Göndər'}
          </button>
        </form>
      ) : (
        <form onSubmit={handleConfirm} className="flex flex-col gap-5">
          <div>
            <label className="block text-sm font-bold text-gray-900 mb-2">6 Rəqəmli OTP Kodu</label>
            <input
              type="text"
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
              className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition text-center tracking-widest font-bold text-xl"
              placeholder="000000"
              maxLength={6}
              required
              autoComplete="one-time-code"
              inputMode="numeric"
            />
            <p className="mt-2 text-xs text-gray-400 text-center">
              Kodu görmürsünüzsə, spam/zibil qutusunu yoxlayın.
            </p>
          </div>
          <div>
            <label className="block text-sm font-bold text-gray-900 mb-2">Yeni Şifrə</label>
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
              placeholder="••••••••"
              required
            />
          </div>
          <div>
            <label className="block text-sm font-bold text-gray-900 mb-2">Yeni Şifrə (Təkrar)</label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 outline-none focus:border-orange-500 transition"
              placeholder="••••••••"
              required
            />
          </div>
          <button
            type="submit"
            disabled={loading || otp.trim().length < 6}
            className="w-full bg-orange-500 text-white font-bold py-3.5 rounded-xl hover:bg-orange-600 transition disabled:opacity-70"
          >
            {loading ? 'Yenilənir...' : 'Şifrəni Yenilə'}
          </button>

          <div className="text-center mt-2">
            {cooldown > 0 ? (
              <span className="text-sm text-gray-400 font-medium">
                Kodu {cooldown} saniyə sonra yenidən göndər
              </span>
            ) : (
              <button
                type="button"
                onClick={() => requestReset()}
                disabled={loading}
                className="text-sm font-bold text-gray-500 hover:text-gray-900 transition underline"
              >
                Kodu yenidən göndər
              </button>
            )}
          </div>
        </form>
      )}

      <div className="mt-6 text-center text-sm text-gray-500 space-y-2">
        <div>
          <Link to="/login" className="text-orange-500 font-bold hover:underline">
            Giriş səhifəsinə qayıt
          </Link>
        </div>
        <div>
          <SupportHelpLink
            message="Salam, şifrə sıfırlama kodu ala bilmirəm."
            lead="Kod gəlmirsə"
            className="text-xs text-gray-400 hover:text-gray-700 transition"
          />
        </div>
      </div>
    </div>
  );
};
