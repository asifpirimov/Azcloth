import type { FC, MouseEvent } from 'react';
import { useEffect, useRef, useState } from 'react';
import { ShoppingBag, Store, Check } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import QuickAddSheet from './QuickAddSheet';
import { quickAddMode } from '../utils/variantSelection';
import { fallbackToPlaceholder, getImageUrl } from '../utils/url';

interface ProductCardProps {
  product: any;
  priority?: boolean;
}

export const ProductCard: FC<ProductCardProps> = ({ product, priority = false }) => {
  const { addToCart } = useCart();
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const [added, setAdded] = useState(false);
  const [sheetOpen, setSheetOpen] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => {
    if (timerRef.current) clearTimeout(timerRef.current);
  }, []);

  const imageUrl = getImageUrl(product.main_image);
  const canUseCart = !isAuthenticated || user?.role === 'BUYER';
  const mode = quickAddMode(product.variants);
  const soldOut = mode === 'none' && (product.variants?.length ?? 0) > 0;

  const showAdded = () => {
    setAdded(true);
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => setAdded(false), 1800);
  };

  const handleBagClick = (e: MouseEvent<HTMLButtonElement>) => {
    e.preventDefault();
    e.stopPropagation();

    if (mode === 'direct') {
      if (added) return;
      addToCart(product, product.variants[0], 1);
      showAdded();
    } else if (mode === 'sheet') {
      setSheetOpen(true);
    } else {
      navigate(`/product/${product.slug}`);
    }
  };

  return (
    <article className="group block">
      <div className="relative aspect-[3/4] rounded-2xl overflow-hidden mb-2 sm:mb-4 bg-gray-100">
        <Link to={`/product/${product.slug}`} className="block w-full h-full">
          <img
            src={imageUrl}
            alt={product.name}
            width={600}
            height={800}
            loading={priority ? undefined : 'lazy'}
            className="w-full h-full object-cover group-hover:scale-105 transition duration-500"
            onError={fallbackToPlaceholder}
          />
        </Link>

        {/* Store badge (sibling link, valid HTML5) */}
        {product.store?.slug && (
          <div className={`absolute top-2 left-2 sm:top-4 sm:left-4 z-10 ${soldOut ? 'max-w-[55%]' : 'max-w-[80%]'}`}>
            <Link
              to={`/store/${product.store.slug}`}
              className="bg-white/90 backdrop-blur-sm px-2 py-1 sm:px-3 sm:py-1.5 rounded-full text-[11px] sm:text-xs font-bold text-gray-900 shadow-sm flex items-center gap-1.5 hover:bg-white hover:text-orange-500 transition max-w-full"
            >
              <Store size={12} className="text-orange-500 shrink-0" />
              <span className="truncate">{product.store.name}</span>
            </Link>
          </div>
        )}

        {soldOut && (
          <span className="absolute top-2 right-2 sm:top-4 sm:right-4 z-10 bg-gray-900/80 text-white text-[11px] sm:text-xs font-bold px-2 py-1 rounded-full">
            Tükənib
          </span>
        )}

        {canUseCart && (
          <>
            {added && (
              <span
                role="status"
                className="absolute bottom-14 right-3 z-10 bg-green-600 text-white text-xs font-bold px-2.5 py-1 rounded-full shadow-sm whitespace-nowrap"
              >
                Səbətə atıldı
              </span>
            )}
            <button
              type="button"
              onClick={handleBagClick}
              aria-label={`Səbətə at: ${product.name}`}
              className="absolute bottom-3 right-3 z-10 h-10 w-10 rounded-full bg-white text-gray-900 shadow-md flex items-center justify-center hover:bg-gray-50 transition"
            >
              {added ? <Check size={18} className="text-green-600" /> : <ShoppingBag size={18} />}
            </button>
          </>
        )}
      </div>

      <div className="flex flex-col sm:flex-row sm:justify-between items-start gap-1 sm:gap-4">
        <div className="min-w-0 w-full">
          <Link to={`/product/${product.slug}`} className="block">
            <h3 className="font-bold text-gray-900 text-sm sm:text-lg leading-tight mb-1 group-hover:text-orange-500 transition truncate">
              {product.name}
            </h3>
          </Link>
          {product.category?.slug ? (
            <Link to={`/category/${product.category.slug}`} className="text-xs sm:text-sm text-gray-500 font-medium hover:text-orange-500 transition">
              {product.category.name}
            </Link>
          ) : (
            <p className="text-xs sm:text-sm text-gray-500 font-medium">{product.category?.name}</p>
          )}
        </div>
        <div className="sm:text-right flex-shrink-0">
          <div className="font-bold text-sm sm:text-lg text-gray-900">{product.base_price} ₼</div>
        </div>
      </div>
      {sheetOpen && (
        <QuickAddSheet
          product={product}
          onClose={() => setSheetOpen(false)}
          onAdded={showAdded}
        />
      )}
    </article>
  );
};
