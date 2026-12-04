import type { FC, ReactNode } from 'react';
import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogOut, Menu, Package, Settings as SettingsIcon, TrendingUp, X } from 'lucide-react';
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
  const [drawerOpen, setDrawerOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const renderLinks = (onNavigate?: () => void) => (
    <nav className="flex-1 flex flex-col gap-2">
      {NAV_ITEMS.map(({ to, label, icon: Icon }) => {
        const active =
          location.pathname === to ||
          (to === '/seller/dashboard' && location.pathname.startsWith('/seller/products'));
        return (
          <Link
            key={to}
            to={to}
            onClick={onNavigate}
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
      {/* Mobile Topbar */}
      <div className="md:hidden bg-white border-b border-gray-100 px-4 py-3 flex items-center justify-between sticky top-0 z-30">
        <Link to="/seller/dashboard" className="flex items-center gap-2">
          <img src="/logo.svg" alt="AzCloth" className="h-6" />
          <span className="text-xs font-bold text-gray-400 uppercase">Satıcı</span>
        </Link>
        <button
          type="button"
          onClick={() => setDrawerOpen(!drawerOpen)}
          aria-label="Satıcı menyusunu aç"
          className="p-2 rounded-lg text-gray-700 hover:bg-gray-100"
        >
          {drawerOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div className="md:hidden fixed inset-0 top-[53px] bg-white z-30 p-6 flex flex-col border-t border-gray-100">
          {renderLinks(() => setDrawerOpen(false))}
          <div className="mt-auto border-t pt-4">
            <p className="text-sm font-bold text-gray-900 mb-3">{user?.username}</p>
            <button
              type="button"
              onClick={handleLogout}
              className="w-full bg-gray-100 text-gray-600 font-bold py-3 rounded-xl hover:bg-gray-200 transition flex items-center justify-center gap-2"
            >
              <LogOut size={18} /> Çıxış Et
            </button>
          </div>
        </div>
      )}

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
