import type { FC, MouseEvent } from 'react';
import { useState } from 'react';
import { ShoppingBag, Store, Check } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { fallbackToPlaceholder, getImageUrl } from '../utils/url';

interface ProductCardProps {
  product: any;
  priority?: boolean;
}

export const ProductCard: FC<ProductCardProps> = ({ product, priority = false }) => {
  const { addToCart } = useCart();
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const [feedback, setFeedback] = useState<'added' | 'buyer_only' | null>(null);

  const imageUrl = getImageUrl(product.main_image);
  const canUseCart = !isAuthenticated || user?.role === 'BUYER';

  const handleAddToCartClick = (e: MouseEvent<HTMLButtonElement>) => {
    e.preventDefault();
    e.stopPropagation();

    if (isAuthenticated && user?.role !== 'BUYER') {
      setFeedback('buyer_only');
      setTimeout(() => setFeedback(null), 2500);
      return;
    }

    const defaultVariant = product.variants?.find((v: any) => v.stock > 0) || product.variants?.[0];
    if (defaultVariant && defaultVariant.stock > 0) {
      addToCart(product, defaultVariant, 1);
      setFeedback('added');
      setTimeout(() => setFeedback(null), 1800);
    } else {
      navigate(`/product/${product.slug}`);
    }
  };

  return (
    <article className="group block">
      <div className="relative aspect-[3/4] rounded-2xl overflow-hidden mb-4 bg-gray-100">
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
          <div className="absolute top-4 left-4 z-10">
            <Link
              to={`/store/${product.store.slug}`}
              className="bg-white/90 backdrop-blur-sm px-3 py-1.5 rounded-full text-xs font-bold text-gray-900 shadow-sm flex items-center gap-1.5 hover:bg-white hover:text-orange-500 transition"
            >
              <Store size={12} className="text-orange-500" />
              {product.store.name}
            </Link>
          </div>
        )}

        {/* Hover overlay with Add to Cart button */}
        {canUseCart && (
          <div className="pointer-events-none absolute inset-x-0 bottom-0 p-4 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity z-10">
            <button
              type="button"
              onClick={handleAddToCartClick}
              className="pointer-events-auto w-full bg-white/95 backdrop-blur-sm text-gray-900 font-bold py-3 rounded-xl flex items-center justify-center gap-2 hover:bg-white transition shadow-sm"
            >
              {feedback === 'added' ? (
                <>
                  <Check size={18} className="text-green-600" /> Səbətə atıldı
                </>
              ) : feedback === 'buyer_only' ? (
                <span className="text-xs text-red-600">Yalnız alıcılar üçündür</span>
              ) : (
                <>
                  <ShoppingBag size={18} /> Səbətə at
                </>
              )}
            </button>
          </div>
        )}
      </div>

      <div className="flex justify-between items-start gap-4">
        <div className="min-w-0">
          <Link to={`/product/${product.slug}`} className="block">
            <h3 className="font-bold text-gray-900 text-lg leading-tight mb-1 group-hover:text-orange-500 transition truncate">
              {product.name}
            </h3>
          </Link>
          {product.category?.slug ? (
            <Link to={`/category/${product.category.slug}`} className="text-sm text-gray-500 font-medium hover:text-orange-500 transition">
              {product.category.name}
            </Link>
          ) : (
            <p className="text-sm text-gray-500 font-medium">{product.category?.name}</p>
          )}
        </div>
        <div className="text-right flex-shrink-0">
          <div className="font-bold text-lg text-gray-900">{product.base_price} ₼</div>
        </div>
      </div>
    </article>
  );
};
