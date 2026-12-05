import type { FC, ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, Package, Settings as SettingsIcon, TrendingUp } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface SellerLayoutProps {
  children: ReactNode;
}

const NAV_ITEMS = [
  { to: '/seller/dashboard', label: 'Məhsullarım', icon: Package },
  { to: '/seller/statistics', label: 'Statistika', icon: TrendingUp },
  { to: '/seller/settings', label: 'Tənzimləmələr', icon: SettingsIcon },
];

export const SellerLayout: FC<SellerLayoutProps> = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const isActive = (to: string) =>
    location.pathname === to ||
    (to === '/seller/dashboard' && location.pathname.startsWith('/seller/products'));

  const renderLinks = () => (
    <nav className="flex-1 flex flex-col gap-2">
      {NAV_ITEMS.map(({ to, label, icon: Icon }) => {
        const active = isActive(to);
        return (
          <Link
            key={to}
            to={to}
            className={`flex items-center gap-3 px-4 py-3 rounded-xl transition ${
              active
                ? 'bg-orange-50 text-orange-500 font-bold'
                : 'text-gray-600 font-medium hover:bg-gray-50'
            }`}
          >
            <Icon size={20} /> {label}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen bg-[#fcfbf8] flex flex-col md:flex-row">
      {/* Mobile: one row of seller tabs under the site navbar (no second logo or menu) */}
      <nav aria-label="Satıcı paneli" className="md:hidden bg-white border-b border-gray-100 px-2 grid grid-cols-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => {
          const active = isActive(to);
          return (
            <Link
              key={to}
              to={to}
              aria-current={active ? 'page' : undefined}
              className={`min-h-12 flex flex-col items-center justify-center gap-0.5 text-[11px] font-bold border-b-2 transition ${
                active ? 'border-orange-500 text-orange-500' : 'border-transparent text-gray-500 hover:text-gray-900'
              }`}
            >
              <Icon size={18} /> {label}
            </Link>
          );
        })}
      </nav>

      {/* Desktop Sidebar */}
      <aside className="hidden md:flex md:w-64 md:flex-col md:flex-shrink-0 bg-white border-r border-gray-100 p-6">
        <Link to="/seller/dashboard" className="flex items-center gap-2 mb-10">
          <img src="/logo.svg" alt="AzCloth" className="h-7" />
          <span className="text-xs font-bold text-gray-400 uppercase">Satıcı</span>
        </Link>

        {renderLinks()}

        <div className="mt-auto border-t pt-4">
          <p className="text-sm font-bold text-gray-900 mb-4">{user?.username}</p>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full bg-gray-100 text-gray-600 font-bold py-3 rounded-xl hover:bg-gray-200 transition flex items-center justify-center gap-2"
          >
            <LogOut size={18} /> Çıxış Et
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-10">{children}</main>
    </div>
  );
};
