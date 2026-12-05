import { useEffect, useState, useCallback } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ChevronRight, RefreshCw, ShoppingBag } from 'lucide-react';
import { ProductCard } from '../components/ProductCard';
import { SEO } from '../components/SEO';
import { getCategoryMeta } from '../config/categoryMeta';

export const CategoryPage = () => {
  const { slug = '' } = useParams();
  const [categories, setCategories] = useState<any[]>([]);
  const [products, setProducts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState(false);

  const loadCategoryData = useCallback(async () => {
    setLoading(true);
    setFetchError(false);
    try {
      const [catRes, prodRes] = await Promise.all([
        fetch(`${import.meta.env.VITE_API_URL}/api/categories/`),
        fetch(`${import.meta.env.VITE_API_URL}/api/products/?category=${encodeURIComponent(slug)}`),
      ]);

      if (!prodRes.ok) {
        throw new Error(`HTTP ${prodRes.status}`);
      }

      const prodData = await prodRes.json();
      const prodArr = prodData.results || prodData;
      setProducts(Array.isArray(prodArr) ? prodArr : []);

      if (catRes.ok) {
        const catData = await catRes.json();
        const catArr = catData.results || catData;
        setCategories(Array.isArray(catArr) ? catArr : []);
      }
    } catch (err) {
      console.error('Category fetch error:', err);
      setFetchError(true);
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    let active = true;
    void Promise.resolve().then(() => {
      if (active) loadCategoryData();
    });
    return () => {
      active = false;
    };
  }, [loadCategoryData]);

  const currentCategory = categories.find((c) => c.slug === slug);
  const meta = getCategoryMeta(slug, currentCategory?.name);
  const breadcrumbs = [
    { name: 'Ana Səhifə', url: '/' },
    { name: meta.h1, url: `/category/${slug}` },
  ];
  const collectionItems = products.slice(0, 24).map((p) => ({
    name: p.name,
    url: `/product/${p.slug}`,
  }));

  return (
    <div className="bg-[#fcfbf8] min-h-screen pb-20">
      <SEO
        title={meta.title}
        description={meta.description}
        noindex={!loading && !fetchError && products.length < 4}
        breadcrumbs={breadcrumbs}
        collectionItems={collectionItems}
      />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-8 pb-6">
        <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-xs font-medium text-gray-500 mb-6 flex-wrap">
          <Link to="/" className="hover:text-orange-500 transition">Ana Səhifə</Link>
          <ChevronRight size={14} />
          <span className="text-gray-900 font-bold">{meta.h1}</span>
        </nav>

        <h1 className="font-serif text-3xl sm:text-4xl md:text-5xl font-bold text-gray-900 mb-4">
          {meta.h1}
        </h1>
        <p className="text-gray-600 max-w-3xl text-base sm:text-lg leading-relaxed mb-8">
          {meta.intro}
        </p>

        {/* Category Navigation Pills */}
        <div className="flex items-center gap-3 overflow-x-auto pb-4 no-scrollbar">
          <Link
            to="/"
            className="whitespace-nowrap px-5 py-2.5 rounded-full font-bold text-sm bg-white text-gray-600 border border-gray-200 hover:border-gray-300 hover:bg-gray-50 transition"
          >
            Hamısı
          </Link>
          {categories.map((cat) => (
            <Link
              key={cat.id}
              to={`/category/${cat.slug}`}
              className={`whitespace-nowrap px-5 py-2.5 rounded-full font-bold text-sm transition ${
                cat.slug === slug
                  ? 'bg-gray-900 text-white shadow-md'
                  : 'bg-white text-gray-600 border border-gray-200 hover:border-gray-300 hover:bg-gray-50'
              }`}
            >
              {cat.name}
            </Link>
          ))}
        </div>
      </div>

      <section className="max-w-7xl mx-auto px-4 sm:px-6">
        {loading ? (
          <div className="flex flex-col items-center justify-center py-20">
            <div className="w-10 h-10 border-4 border-orange-200 border-t-orange-500 rounded-full animate-spin mb-4" />
            <p className="text-gray-500 font-bold">Məhsullar yüklənir...</p>
          </div>
        ) : fetchError ? (
          <div className="text-center py-20 bg-white rounded-3xl border border-gray-100 shadow-sm px-6">
            <p className="text-gray-700 font-bold mb-4">Məhsulları yükləmək mümkün olmadı.</p>
            <button
              onClick={loadCategoryData}
              className="inline-flex items-center gap-2 bg-gray-900 text-white font-bold px-6 py-3 rounded-xl hover:bg-gray-800 transition"
            >
              <RefreshCw size={16} /> Yenidən cəhd et
            </button>
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-20 bg-white rounded-3xl border border-gray-100 shadow-sm px-6">
            <ShoppingBag size={48} className="mx-auto text-gray-300 mb-4" />
            <h2 className="font-serif text-2xl font-bold text-gray-900 mb-2">Bu kateqoriyada məhsul yoxdur</h2>
            <p className="text-gray-500 font-medium mb-6">Digər kateqoriyalara və ya bütün kataloqa baxa bilərsiniz.</p>
            <Link to="/" className="inline-block bg-orange-500 text-white font-bold px-6 py-3 rounded-xl hover:bg-orange-600 transition">
              Bütün Məhsullara Bax
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-x-3 gap-y-6 sm:gap-x-8 sm:gap-y-12">
            {products.map((product, index) => (
              <ProductCard key={product.id} product={product} priority={index < 4} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
