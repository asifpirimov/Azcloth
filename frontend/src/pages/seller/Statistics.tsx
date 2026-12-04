import { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Package, Eye, MessageCircle, Star } from 'lucide-react';
import { SEO } from '../../components/SEO';
import { SellerLayout } from '../../components/SellerLayout';

export const Statistics = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user || user.role !== 'SELLER') {
      navigate('/login');
      return;
    }

    const fetchStats = async () => {
      try {
        const token = localStorage.getItem('azcloth_token');
        const res = await fetch(`${import.meta.env.VITE_API_URL}/api/seller/statistics/`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) {
          const data = await res.json();
          setStats(data);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
  }, [user, navigate]);

  return (
    <SellerLayout>
      <SEO title="Statistika" noindex={true} />
      <div className="flex justify-between items-center mb-8">
        <h1 className="font-serif text-2xl sm:text-3xl font-bold text-gray-900">Mağaza Statistikası</h1>
      </div>

      {loading ? (
        <div className="text-center p-20 text-gray-500">Yüklənir...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <div className="bg-white p-6 rounded-3xl border border-gray-100 shadow-sm flex items-center gap-6">
            <div className="w-16 h-16 bg-blue-50 text-blue-500 rounded-2xl flex items-center justify-center flex-shrink-0">
              <Package size={32} />
            </div>
            <div>
              <p className="text-gray-500 text-sm font-medium">Aktiv Məhsullar</p>
              <h3 className="font-serif text-3xl font-bold text-gray-900">
                {stats?.active_products || 0}{' '}
                <span className="text-sm text-gray-400 font-sans">/ {stats?.total_products || 0}</span>
              </h3>
            </div>
          </div>

          <div className="bg-white p-6 rounded-3xl border border-gray-100 shadow-sm flex items-center gap-6">
            <div className="w-16 h-16 bg-purple-50 text-purple-500 rounded-2xl flex items-center justify-center flex-shrink-0">
              <Eye size={32} />
            </div>
            <div>
              <p className="text-gray-500 text-sm font-medium">Ümumi Baxışlar</p>
              <h3 className="font-serif text-3xl font-bold text-gray-900">{stats?.total_views || 0}</h3>
            </div>
          </div>

          <div className="bg-white p-6 rounded-3xl border border-gray-100 shadow-sm flex items-center gap-6">
            <div className="w-16 h-16 bg-green-50 text-green-500 rounded-2xl flex items-center justify-center flex-shrink-0">
              <MessageCircle size={32} />
            </div>
            <div>
              <p className="text-gray-500 text-sm font-medium">WhatsApp Müraciətləri</p>
              <h3 className="font-serif text-3xl font-bold text-gray-900">{stats?.total_whatsapp_clicks || 0}</h3>
            </div>
          </div>

          <div className="bg-white p-6 rounded-3xl border border-gray-100 shadow-sm flex items-center gap-6">
            <div className="w-16 h-16 bg-orange-50 text-orange-500 rounded-2xl flex items-center justify-center flex-shrink-0">
              <Star size={32} />
            </div>
            <div>
              <p className="text-gray-500 text-sm font-medium">Ortalama Reytinq</p>
              <h3 className="font-serif text-3xl font-bold text-gray-900">
                {stats?.avg_rating || 0}{' '}
                <span className="text-sm text-gray-400 font-sans">({stats?.total_reviews || 0} rəy)</span>
              </h3>
            </div>
          </div>
        </div>
      )}
    </SellerLayout>
  );
};
