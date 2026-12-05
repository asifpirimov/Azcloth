from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CategoryViewSet,
    HealthCheckView,
    ProductReportCreateAPIView,
    ProductReviewListCreateAPIView,
    ProductReviewRetrieveUpdateDestroyAPIView,
    ProductViewSet,
    SitemapDataView,
    StoreReportCreateAPIView,
    StoreViewSet,
)
from .auth_views import (
    CustomTokenObtainPairView,
    GoogleLoginView,
    LogoutView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ProfileView,
    RegisterView,
    ResendOTPView,
    StoreRegisterView,
    VerifyEmailView,
)
from .seller_views import SellerProductViewSet, SellerStatisticsView, SellerStoreResubmitView, SellerStoreView
from .admin_views import (
    AdminDashboardView,
    AdminProductReportActionView,
    AdminReportListView,
    AdminReviewActionView,
    AdminStoreReportActionView,
    AdminStoreStatusToggleView,
)
from .admin_application_views import (
    AdminApplicationDecisionView,
    AdminApplicationDetailView,
    AdminApplicationListView,
)

router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='product')
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'stores', StoreViewSet, basename='store')
router.register(r'seller/products', SellerProductViewSet, basename='seller-product')

urlpatterns = [
    path('health/', HealthCheckView.as_view(), name='api_health'),
    path('sitemap-data/', SitemapDataView.as_view(), name='api_sitemap_data'),

    path('seller/store/', SellerStoreView.as_view(), name='seller_store'),
    path('seller/store/resubmit/', SellerStoreResubmitView.as_view(), name='seller_store_resubmit'),
    path('seller/statistics/', SellerStatisticsView.as_view(), name='seller_statistics'),
    path('', include(router.urls)),
    path('products/<slug:slug>/reviews/', ProductReviewListCreateAPIView.as_view(), name='product_reviews'),
    path('reviews/<int:pk>/', ProductReviewRetrieveUpdateDestroyAPIView.as_view(), name='review_detail'),
    path('products/<slug:slug>/report/', ProductReportCreateAPIView.as_view(), name='product_report'),
    path('stores/<int:pk>/report/', StoreReportCreateAPIView.as_view(), name='store_report'),

    path('auth/register/', RegisterView.as_view(), name='auth_register'),
    path('auth/verify-email/', VerifyEmailView.as_view(), name='auth_verify_email'),
    path('auth/resend-otp/', ResendOTPView.as_view(), name='auth_resend_otp'),
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/logout/', LogoutView.as_view(), name='auth_logout'),
    path('auth/google/', GoogleLoginView.as_view(), name='auth_google'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/profile/', ProfileView.as_view(), name='auth_profile'),
    path('auth/password-reset/request/', PasswordResetRequestView.as_view(), name='auth_password_reset_request'),
    path('auth/password-reset/confirm/', PasswordResetConfirmView.as_view(), name='auth_password_reset_confirm'),
    path('auth/store-register/', StoreRegisterView.as_view(), name='store_register'),

    path('admin/applications/', AdminApplicationListView.as_view(), name='admin_applications'),
    path('admin/applications/<int:store_id>/', AdminApplicationDetailView.as_view(), name='admin_application_detail'),
    path('admin/applications/<int:store_id>/decision/', AdminApplicationDecisionView.as_view(), name='admin_application_decision'),
    path('admin/reports/', AdminReportListView.as_view(), name='admin_reports'),
    path('admin/reports/<int:pk>/action/', AdminStoreReportActionView.as_view(), name='admin_store_report_action'),
    path('admin/dashboard/', AdminDashboardView.as_view(), name='admin_dashboard'),
    path('admin/stores/<int:pk>/status/', AdminStoreStatusToggleView.as_view(), name='admin_store_status'),
    path('admin/reviews/<int:pk>/action/', AdminReviewActionView.as_view(), name='admin_review_action'),
    path('admin/product-reports/', AdminProductReportActionView.as_view(), name='admin_product_reports'),
    path('admin/product-reports/<int:pk>/action/', AdminProductReportActionView.as_view(), name='admin_product_report_action'),
]
