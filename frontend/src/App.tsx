import type { ReactNode } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Navbar } from './components/Navbar';
import { Footer } from './components/Footer';
import { ScrollToTop } from './components/ScrollToTop';
import { Home } from './pages/Home';
import { CategoryPage } from './pages/CategoryPage';
import { ProductDetail } from './pages/ProductDetail';
import { StoreFront } from './pages/StoreFront';
import { Stores } from './pages/Stores';
import { Cart } from './pages/Cart';
import { Login } from './pages/auth/Login';
import { Register } from './pages/auth/Register';
import { ForgotPassword } from './pages/auth/ForgotPassword';
import { Dashboard } from './pages/seller/Dashboard';
import { Settings } from './pages/seller/Settings';
import { NotFound } from './pages/NotFound';
import { Statistics } from './pages/seller/Statistics';
import { NewProduct } from './pages/seller/NewProduct';
import { EditProduct } from './pages/seller/EditProduct';
import { Profile } from './pages/Profile';
import { AdminApplications } from './pages/admin/Applications';
import { AdminApplicationDetail } from './pages/admin/ApplicationDetail';
import { AdminReports } from './pages/admin/Reports';
import { AdminDashboard } from './pages/admin/Dashboard';
import { StoreRegister } from './pages/auth/StoreRegister';
import { Terms } from './pages/legal/Terms';
import { Privacy } from './pages/legal/Privacy';
import { About } from './pages/legal/About';
import { Contact } from './pages/legal/Contact';
import { SellerTerms } from './pages/legal/SellerTerms';
import { CartProvider } from './context/CartContext';
import { AuthProvider } from './context/AuthContext';
import { GoogleOAuthProvider } from '@react-oauth/google';

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';

const GoogleAuthWrapper = ({ children }: { children: ReactNode }) => {
  if (!GOOGLE_CLIENT_ID) {
    return <>{children}</>;
  }
  return <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>{children}</GoogleOAuthProvider>;
};

const App = () => {
  return (
    <GoogleAuthWrapper>
      <AuthProvider>
        <CartProvider>
          <BrowserRouter>
            <ScrollToTop />
            <div className="flex flex-col min-h-screen bg-[#fcfbf8] font-sans">
              <Navbar />
              <Routes>
                <Route path="/" element={<Home />} />
                <Route path="/category/:slug" element={<CategoryPage />} />
                <Route path="/product/:slug" element={<ProductDetail />} />
                <Route path="/store/:slug" element={<StoreFront />} />
                <Route path="/stores" element={<Stores />} />
                <Route path="/cart" element={<Cart />} />
                <Route path="/login" element={<Login />} />
                <Route path="/register" element={<Register />} />
                <Route path="/forgot-password" element={<ForgotPassword />} />
                <Route path="/store-register" element={<StoreRegister />} />
                <Route path="/terms" element={<Terms />} />
                <Route path="/privacy" element={<Privacy />} />
                <Route path="/about" element={<About />} />
                <Route path="/contact" element={<Contact />} />
                <Route path="/seller-terms" element={<SellerTerms />} />
                <Route path="/seller/dashboard" element={<Dashboard />} />
                <Route path="/seller/settings" element={<Settings />} />
                <Route path="/seller/statistics" element={<Statistics />} />
                <Route path="/seller/products/new" element={<NewProduct />} />
                <Route path="/seller/products/:id/edit" element={<EditProduct />} />
                <Route path="/admin" element={<AdminDashboard />} />
                <Route path="/admin/applications" element={<AdminApplications />} />
                <Route path="/admin/applications/:storeId" element={<AdminApplicationDetail />} />
                <Route path="/admin/reports" element={<AdminReports />} />
                <Route path="/profile" element={<Profile />} />
                <Route path="*" element={<NotFound />} />
              </Routes>
              <Footer />
            </div>
          </BrowserRouter>
        </CartProvider>
      </AuthProvider>
    </GoogleAuthWrapper>
  );
};

export default App;
