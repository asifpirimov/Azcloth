import type { FC } from 'react';
import { Link } from 'react-router-dom';

interface AccountTypeSwitchProps {
  active: 'buyer' | 'seller';
}

const OPTIONS = [
  { key: 'buyer', label: 'Alıcı', to: '/register' },
  { key: 'seller', label: 'Mağaza sahibi', to: '/store-register' },
] as const;

/** Two-option switch between the shopper sign-up and the store application form. */
export const AccountTypeSwitch: FC<AccountTypeSwitchProps> = ({ active }) => (
  <nav aria-label="Hesab növü" className="grid grid-cols-2 gap-1 p-1 mb-6 bg-gray-100 rounded-xl">
    {OPTIONS.map((opt) => {
      const isActive = opt.key === active;
      return (
        <Link
          key={opt.key}
          to={opt.to}
          aria-current={isActive ? 'page' : undefined}
          className={`min-h-11 flex items-center justify-center rounded-lg text-sm font-bold transition ${
            isActive ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-900'
          }`}
        >
          {opt.label}
        </Link>
      );
    })}
  </nav>
);
