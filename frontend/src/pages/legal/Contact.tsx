import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Store } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { WhatsAppCard } from '../../components/WhatsAppCard';
import { siteConfig, supportEmailLink } from '../../config/site';

const DEFAULT_SELLER_MESSAGE =
  'Salam, mağazamızı AzCloth platformasına əlavə etmək barədə sualımız var.\nMağaza adı: \nInstagram/TikTok səhifəsi: ';

export const Contact = () => {
  const [searchParams] = useSearchParams();
  const isSellerIntent = searchParams.get('intent') === 'seller';

  const [name, setName] = useState('');
  const [emailField, setEmailField] = useState('');
  const [message, setMessage] = useState(() => (isSellerIntent ? DEFAULT_SELLER_MESSAGE : ''));
  const [error, setError] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !message.trim()) {
      setError('Ad və mesaj sahələri mütləqdir.');
      return;
    }
    setError('');

    const subject = isSellerIntent ? 'AzCloth — Satıcı Müraciəti' : 'AzCloth — Əlaqə';
    const text = `Ad: ${name.trim()}${emailField.trim() ? `\nEmail: ${emailField.trim()}` : ''}\nMesaj: ${message.trim()}`;
    const url = supportEmailLink(subject, text);
    if (!url) {
      setError('Hazırda əlaqə kanalı mövcud deyil.');
      return;
    }

    window.location.href = url;
  };

  const supportEmail = siteConfig.contact.email.trim();

  return (
    <div className="max-w-4xl mx-auto px-6 py-16 text-gray-800">
      <SEO
        title={isSellerIntent ? 'Mağaza Müraciəti — Əlaqə' : 'Əlaqə'}
        description="AzCloth ilə əlaqə saxlayın. Suallarınız, təklifləriniz və mağaza əməkdaşlığı üçün bizə yazın."
      />
      <h1 className="text-4xl font-bold mb-8">
        {isSellerIntent ? 'Mağazanızı AzCloth-da Təqdim Edin' : 'Əlaqə'}
      </h1>

      {isSellerIntent && (
        <div className="mb-10 bg-orange-50 border border-orange-200 rounded-2xl p-6 flex items-start gap-4">
          <div className="w-10 h-10 bg-orange-100 text-orange-600 rounded-xl flex items-center justify-center flex-shrink-0">
            <Store size={20} />
          </div>
          <div>
            <h2 className="font-bold text-gray-900 text-lg mb-1">Mağaza Müraciəti və Admin Təsdiqi</h2>
            <p className="text-sm text-gray-700 leading-relaxed">
              Mağaza açmaq üçün{' '}
              <Link to="/store-register" className="font-bold text-orange-600 hover:underline">
                müraciət formasını
              </Link>{' '}
              doldurun. Müraciət e-poçt təsdiqindən sonra <strong>admin tərəfindən yoxlanılır</strong>; mağaza yalnız təsdiq
              edildikdən sonra platformada görünür. Mağazalar üçün AzCloth-da yer almaq{' '}
              <strong>ödənişsizdir</strong> və bütün müştəri sorğuları birbaşa sizin WhatsApp nömrənizə yönlənir.
              Suallarınız üçün aşağıdakı forma və ya e-poçt vasitəsilə bizimlə əlaqə saxlaya bilərsiniz.
            </p>
          </div>
        </div>
      )}

      <section className="mb-10">
        <p className="leading-relaxed mb-4">
          Hər hansı bir sualınız, təklifiniz və ya iradınız varsa, bizimlə əlaqə saxlamaqdan çəkinməyin. Komandamız ən
          qısa zamanda sizə geri dönüş edəcək.
        </p>
      </section>

      <div className="mb-8">
        <WhatsAppCard
          message={
            isSellerIntent
              ? 'Salam, mağazamızı AzCloth-a qoşmaq barədə sualım var.'
              : 'Salam, AzCloth haqqında məlumat almaq istəyirəm.'
          }
        />
      </div>

      {supportEmail && (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <section className="bg-white p-8 rounded-2xl shadow-sm border border-gray-100">
          <h2 className="text-2xl font-semibold mb-6">Məlumatlarımız</h2>
          <div className="space-y-4">
            <div>
              <p className="text-sm text-gray-500 uppercase tracking-wider font-bold">Email</p>
              <p className="text-lg">
                <a href={`mailto:${supportEmail}`} className="text-gray-800 hover:underline">
                  {supportEmail}
                </a>
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 uppercase tracking-wider font-bold">İş Saatları</p>
              <p className="text-lg">Bazar ertəsi - Cümə, 10:00 - 18:00</p>
            </div>
          </div>
        </section>

        <section className="bg-white p-8 rounded-2xl shadow-sm border border-gray-100">
          <h2 className="text-2xl font-semibold mb-6">
            {isSellerIntent ? 'Mağaza Müraciəti Göndər' : 'Bizə Yazın'}
          </h2>
          {error && <div className="mb-4 text-red-500 text-sm font-bold">{error}</div>}
          <form className="flex flex-col gap-4" onSubmit={handleSubmit}>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Adınız *</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full border border-gray-200 rounded-xl p-3 outline-none focus:border-gray-900"
                placeholder="Ad Soyad"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <input
                type="email"
                value={emailField}
                onChange={(e) => setEmailField(e.target.value)}
                className="w-full border border-gray-200 rounded-xl p-3 outline-none focus:border-gray-900"
                placeholder="email@nümunə.com"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Mesajınız *</label>
              <textarea
                rows={4}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                className="w-full border border-gray-200 rounded-xl p-3 outline-none focus:border-gray-900 resize-none"
                placeholder="Mesajınızı bura yazın..."
              ></textarea>
            </div>
            <div className="text-xs text-gray-500 mb-2">
              Mesajınız e-poçt proqramınızda açılacaq və oradan göndərə bilərsiniz.
            </div>
            <button
              type="submit"
              className="bg-gray-900 text-white font-bold py-3 rounded-xl hover:bg-gray-800 transition"
            >
              E-poçt ilə göndər
            </button>
          </form>
        </section>
      </div>
      )}
    </div>
  );
};
