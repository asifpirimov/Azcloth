import { useEffect, useRef, useState } from 'react';
import { useCart } from '../context/CartContext';
import type { CartItem } from '../context/CartContext';
import { Trash2, ShoppingCart, Store as StoreIcon, RefreshCw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { SEO } from '../components/SEO';
import { cleanWhatsAppPhone, fallbackToPlaceholder, getImageUrl } from '../utils/url';

type PriceCheck = 'checking' | 'done' | 'error';

// A Render cold start can take far longer; after this the CTA falls back to cached prices.
const PRICE_CHECK_TIMEOUT_MS = 8000;

const lineKey = (item: CartItem) => `${item.product.id}-${item.variant.id}`;
const toNumber = (value: unknown) => {
  const n = parseFloat(String(value));
  return Number.isFinite(n) ? n : 0;
};

export const Cart = () => {
  const { items, removeFromCart, clearCart, updateItems } = useCart();

  // A1.3: prices cached in localStorage can be stale. Re-fetch every product in the cart on page
  // load and use the current variant price/stock and store WhatsApp number for the message.
  const [priceCheck, setPriceCheck] = useState<PriceCheck>(() => (items.length > 0 ? 'checking' : 'done'));
  const [changedPrices, setChangedPrices] = useState<Record<string, string>>({});
  const [unavailable, setUnavailable] = useState<Record<string, true>>({});
  const [reloadKey, setReloadKey] = useState(0);
  const itemsRef = useRef(items);

  useEffect(() => {
    itemsRef.current = items;
  }, [items]);

  // Runs on page load and on manual retry only; the functional updater merges into the latest cart,
  // so lines removed while the check is in flight are not re-added.
  useEffect(() => {
    const snapshot = itemsRef.current;
    let active = true;
    if (snapshot.length === 0) {
      void Promise.resolve().then(() => {
        if (active) setPriceCheck('done');
      });
      return () => {
        active = false;
      };
    }

    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), PRICE_CHECK_TIMEOUT_MS);
    const slugs = [...new Set(snapshot.map((i) => String(i.product.slug)))];
    Promise.all(
      slugs.map(async (slug) => {
        try {
          const res = await fetch(`${import.meta.env.VITE_API_URL}/api/products/${encodeURIComponent(slug)}/`, {
            signal: controller.signal,
          });
          if (res.status === 404) return [slug, null] as const; // product removed / unpublished
          if (!res.ok) return [slug, undefined] as const; // unknown: keep cached data
          return [slug, await res.json()] as const;
        } catch {
          // Network failure or timeout (AbortError): keep cached data, show the 'error' state.
          return [slug, undefined] as const;
        }
      })
    ).then((results) => {
      window.clearTimeout(timer);
      if (!active) return;
      const fresh = new Map<string, any>(results);
      const changes: Record<string, string> = {};
      const gone: Record<string, true> = {};
      let hadError = false;

      for (const item of snapshot) {
        const product = fresh.get(String(item.product.slug));
        if (product === undefined) {
          hadError = true;
          continue;
        }
        const variant = product?.variants?.find((v: any) => v.id === item.variant.id);
        if (!product || !variant) {
          gone[lineKey(item)] = true;
          continue;
        }
        // Compare with the price at the time of adding, so the badge survives "Yenidən yoxla".
        const baseline = item.addedPrice ?? String(item.variant.price);
        if (toNumber(variant.price) !== toNumber(baseline)) {
          changes[lineKey(item)] = baseline;
        }
      }

      updateItems((prev) =>
        prev.map((item) => {
          const product = fresh.get(String(item.product.slug));
          const variant = product?.variants?.find((v: any) => v.id === item.variant.id);
          return product && variant
            ? { ...item, addedPrice: item.addedPrice ?? String(item.variant.price), product, variant }
            : item;
        })
      );
      setChangedPrices(changes);
      setUnavailable(gone);
      setPriceCheck(hadError ? 'error' : 'done');
    });

    return () => {
      active = false;
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [reloadKey, updateItems]);

  const retryPriceCheck = () => {
    setPriceCheck('checking');
    setReloadKey((k) => k + 1);
  };

  if (items.length === 0) {
    return (
      <div className="max-w-4xl mx-auto py-20 px-4 sm:px-6 lg:px-12 text-center bg-white mt-12 rounded-3xl border border-gray-100 shadow-sm">
        <SEO title="Səbət" noindex={true} />
        <div className="flex justify-center mb-6 text-gray-300">
          <ShoppingCart size={64} />
        </div>
        <h2 className="font-serif text-3xl font-bold text-gray-900 mb-4">Səbətiniz boşdur</h2>
        <p className="text-gray-500 mb-8">Hələ heç bir məhsul əlavə etməmisiniz. Yeni geyimlər kəşf etməyə başlayın!</p>
        <Link to="/" className="inline-block bg-orange-500 text-white font-medium px-8 py-3 rounded-full hover:bg-orange-600 transition">
          Alış-verişə Davam Et
        </Link>
      </div>
    );
  }

  const isAvailable = (item: CartItem) => !unavailable[lineKey(item)];

  // Mağazalara görə qruplaşdırma
  const groupedByStore = items.reduce((acc: Record<string, { store: any; items: CartItem[] }>, item: CartItem) => {
    const storeId = String(item.product.store?.id || 'unknown');
    if (!acc[storeId]) {
      acc[storeId] = {
        store: item.product.store,
        items: [],
      };
    }
    acc[storeId].items.push(item);
    return acc;
  }, {});

  const generateWhatsAppLink = (storeGroup: { store: any; items: CartItem[] }) => {
    const { store } = storeGroup;
    const groupItems = storeGroup.items.filter(isAvailable);
    if (groupItems.length === 0) return null;

    let message = `Salam, AzCloth-da gördüyüm bu məhsullar haqqında soruşmaq istəyirəm:\n\n`;

    let total = 0;
    groupItems.forEach((item: CartItem, index: number) => {
      const price = toNumber(item.variant.price) * item.quantity;
      total += price;
      const colorPart = item.variant.color ? ` | Rəng: ${item.variant.color}` : '';
      const sizePart = item.variant.size ? `Ölçü: ${item.variant.size}` : 'Standart';
      message += `${index + 1}. *${item.product.name}*\n   ${sizePart}${colorPart} | Say: ${item.quantity} | Qiymət: ${price.toFixed(2)} ₼\n   Link: ${window.location.origin}/product/${item.product.slug}\n\n`;
    });

    message += `Saytdakı cəmi: *${total.toFixed(2)} ₼*\nMövcudluğu və son qiyməti təsdiqləyə bilərsinizmi?`;

    const phone = cleanWhatsAppPhone(store?.whatsapp_number);
    return phone ? `https://wa.me/${phone}?text=${encodeURIComponent(message)}` : null;
  };

  return (
    <div className="max-w-5xl mx-auto py-12 px-4 sm:px-6 lg:px-12">
      <SEO title="Səbət" noindex={true} />
      <div className="flex flex-wrap items-center justify-between gap-4 mb-3">
        <h1 className="font-serif text-3xl sm:text-4xl font-bold text-gray-900">Səbətiniz</h1>
        <button
          onClick={clearCart}
          className="min-h-11 px-2 text-sm font-bold text-gray-500 hover:text-red-500 transition"
        >
          Səbəti Təmizlə
        </button>
      </div>
      <p className="text-sm text-gray-500 mb-6">
        AzCloth-da ödəniş edilmir. Seçdiyiniz məhsullar barədə birbaşa mağazaya WhatsApp-da yazırsınız; qiyməti və
        mövcudluğu mağaza təsdiqləyir.
      </p>

      <div role="status" aria-live="polite" className="mb-6 empty:mb-0">
        {priceCheck === 'checking' && (
          <p className="text-sm text-gray-500 flex items-center gap-2">
            <RefreshCw size={16} className="animate-spin" aria-hidden="true" /> Qiymətlər yoxlanılır…
          </p>
        )}
        {priceCheck === 'error' && (
          <div className="p-3 rounded-xl bg-yellow-50 border border-yellow-100 text-sm text-yellow-800 flex flex-wrap items-center gap-3">
            <span>Bəzi qiymətləri yeniləmək alınmadı. Mesajdakı qiyməti mağaza təsdiqləyəcək.</span>
            <button type="button" onClick={retryPriceCheck} className="min-h-11 px-3 font-bold underline">
              Yenidən yoxla
            </button>
          </div>
        )}
        {priceCheck !== 'checking' && Object.keys(changedPrices).length > 0 && (
          <p className="p-3 rounded-xl bg-orange-50 border border-orange-100 text-sm text-orange-800 font-medium">
            Bəzi məhsulların qiyməti dəyişib. Aşağıda yeni qiymətlər göstərilir.
          </p>
        )}
      </div>

      <div className="flex flex-col gap-8">
        {Object.values(groupedByStore).map((group) => {
          const waUrl = generateWhatsAppLink(group);
          const groupTotal = group.items
            .filter(isAvailable)
            .reduce((sum: number, item: CartItem) => sum + toNumber(item.variant.price) * item.quantity, 0);

          return (
            <div key={group.store?.id || 'unknown'} className="bg-white rounded-3xl p-5 sm:p-8 border border-gray-100 shadow-sm">
              <div className="flex justify-between items-center gap-3 border-b pb-4 mb-6">
                <Link to={`/store/${group.store?.slug}`} className="font-bold text-xl text-gray-900 flex items-center gap-3 hover:text-orange-500 transition min-w-0">
                  <span className="w-8 h-8 bg-gray-100 text-gray-500 rounded-full flex items-center justify-center shrink-0">
                    <StoreIcon size={16} />
                  </span>
                  <span className="truncate">{group.store?.name}</span>
                </Link>
                <span className="text-xs font-bold text-orange-500 bg-orange-50 px-3 py-1 rounded-full uppercase shrink-0">
                  {group.items.filter(isAvailable).length} Məhsul
                </span>
              </div>

              <div className="flex flex-col gap-6 mb-8">
                {group.items.map((item: CartItem) => {
                  const key = lineKey(item);
                  const oldPrice = changedPrices[key];
                  const gone = !isAvailable(item);
                  return (
                    <div key={key} className={`flex items-center gap-4 sm:gap-6 ${gone ? 'opacity-60' : ''}`}>
                      <div className="w-20 h-24 bg-gray-100 rounded-xl overflow-hidden flex-shrink-0">
                        <img
                          src={getImageUrl(item.product.main_image)}
                          alt={item.product.name}
                          width={80}
                          height={96}
                          loading="lazy"
                          className="w-full h-full object-cover"
                          onError={fallbackToPlaceholder}
                        />
                      </div>
                      <div className="flex-1 min-w-0">
                        <Link to={`/product/${item.product.slug}`} className="font-bold text-gray-900 text-base sm:text-lg mb-1 block hover:text-orange-500 transition truncate">
                          {item.product.name}
                        </Link>
                        <p className="text-sm text-gray-500 mb-2">
                          Ölçü: <span className="font-medium text-gray-900">{item.variant.size || 'Standart'}</span>
                          {item.variant.color && (
                            <>
                              {' • '}Rəng: <span className="font-medium text-gray-900">{item.variant.color}</span>
                            </>
                          )}
                        </p>
                        {gone ? (
                          <p className="text-sm font-bold text-red-500">Artıq mövcud deyil</p>
                        ) : (
                          <div className="text-orange-500 font-bold flex flex-wrap items-baseline gap-x-2">
                            {oldPrice && (
                              <span className="text-gray-400 line-through font-normal text-sm">
                                {toNumber(oldPrice).toFixed(2)} ₼
                              </span>
                            )}
                            <span>
                              {item.variant.price} ₼ <span className="text-gray-400 text-xs font-normal">x {item.quantity}</span>
                            </span>
                            {oldPrice && (
                              <span className="text-[11px] font-bold uppercase text-orange-700 bg-orange-100 px-2 py-0.5 rounded-full">
                                Qiymət dəyişib
                              </span>
                            )}
                          </div>
                        )}
                        {!gone && Number(item.variant.stock) === 0 && (
                          <p className="text-xs font-bold text-red-500 mt-1">Hazırda stokda yoxdur</p>
                        )}
                      </div>
                      <div className="text-right flex flex-col items-end gap-3">
                        {!gone && (
                          <div className="text-lg sm:text-xl font-bold text-gray-900">
                            {(toNumber(item.variant.price) * item.quantity).toFixed(2)} ₼
                          </div>
                        )}
                        <button
                          onClick={() => removeFromCart(item.product.id, item.variant.id)}
                          aria-label="Məhsulu sil"
                          className="w-11 h-11 flex items-center justify-center text-red-400 hover:text-red-600 bg-red-50 rounded-full transition"
                        >
                          <Trash2 size={18} />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="bg-[#fcfbf8] p-5 sm:p-6 rounded-2xl flex flex-col md:flex-row justify-between items-center gap-6">
                <div>
                  <p className="text-sm text-gray-500 mb-1">Mağaza üzrə cəmi (saytdakı qiymətlə)</p>
                  <p className="font-serif text-3xl font-bold text-gray-900">
                    {groupTotal.toFixed(2)} ₼
                  </p>
                </div>
                {priceCheck === 'checking' ? (
                  <span
                    aria-disabled="true"
                    className="w-full md:w-auto min-h-12 bg-[#25D366]/60 text-white font-bold py-3.5 px-8 rounded-xl text-center flex items-center justify-center gap-2 cursor-wait"
                  >
                    <RefreshCw size={18} className="animate-spin" aria-hidden="true" />
                    Qiymətlər yoxlanılır…
                  </span>
                ) : waUrl ? (
                  <a
                    href={waUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={() => {
                      group.items.filter(isAvailable).forEach((item: CartItem) => {
                        fetch(`${import.meta.env.VITE_API_URL}/api/products/${encodeURIComponent(item.product.slug)}/track_whatsapp/`, { method: 'POST' }).catch(console.error);
                      });
                    }}
                    className="w-full md:w-auto min-h-12 bg-[#25D366] text-white font-bold py-3.5 px-8 rounded-xl hover:bg-[#20bd5a] transition text-center flex items-center justify-center gap-2 shadow-sm shadow-[#25D366]/30"
                  >
                    <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51a12.8 12.8 0 0 0-.57-.01c-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 0 1-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 0 1-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 0 1 2.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0 0 12.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 0 0 5.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 0 0-3.48-8.413z"/></svg>
                    Mağazaya WhatsApp-da yaz
                  </a>
                ) : (
                  <Link
                    to={`/store/${group.store?.slug}`}
                    className="w-full md:w-auto min-h-12 bg-gray-900 text-white font-bold py-3.5 px-8 rounded-xl hover:bg-gray-800 transition text-center"
                  >
                    Mağaza Səhifəsinə Bax
                  </Link>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
