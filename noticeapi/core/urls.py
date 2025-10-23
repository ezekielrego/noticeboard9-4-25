from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, CategoryViewSet, TagViewSet, BusinessViewSet, BusinessLocationViewSet, BusinessHoursViewSet, StaffViewSet, BusinessMediaViewSet, BusinessRatingViewSet, StaffRatingViewSet, TicketTypeViewSet, TicketViewSet, MessageThreadViewSet, MessageViewSet, FavoriteBusinessViewSet, NotificationViewSet, SubscriptionViewSet, NotificationPullView, NotificationPushView, AdViewSet,
    UserRegistrationView, SuperuserOnlyTokenObtainPairView, SuperuserOnlyObtainAuthToken, GenerateAPITokenView,
    ProductViewSet, PublicProductViewSet, ProductNegotiationViewSet, ChatRoomViewSet, ChatMessageViewSet, AuditLogViewSet, HomeTokenView, VerifyEmailView, CustomLoginView, CurrentUserProfile, ChangePasswordView, ProductLikeViewSet, ProductReviewViewSet, ProductReviewReplyViewSet, BusinessFollowViewSet, PayNowPaymentView, PayNowResultView, PayNowReturnView, UserTicketsView, TicketVerificationView
)
from rest_framework_simplejwt.views import TokenRefreshView, TokenObtainPairView

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'categories', CategoryViewSet)
router.register(r'tags', TagViewSet)
router.register(r'businesses', BusinessViewSet)
router.register(r'locations', BusinessLocationViewSet)
router.register(r'business-hours', BusinessHoursViewSet)
router.register(r'staff', StaffViewSet)
router.register(r'media', BusinessMediaViewSet)
router.register(r'business-ratings', BusinessRatingViewSet)
router.register(r'staff-ratings', StaffRatingViewSet)
router.register(r'ticket-types', TicketTypeViewSet)
router.register(r'tickets', TicketViewSet)
router.register(r'message-threads', MessageThreadViewSet)
router.register(r'messages', MessageViewSet)
router.register(r'favorites', FavoriteBusinessViewSet)
router.register(r'notifications', NotificationViewSet)
router.register(r'subscriptions', SubscriptionViewSet)
router.register(r'ads', AdViewSet, basename='ad')
router.register(r'products', ProductViewSet, basename='product')
router.register(r'public-products', PublicProductViewSet, basename='public-product')
router.register(r'negotiations', ProductNegotiationViewSet, basename='negotiation')
router.register(r'product-likes', ProductLikeViewSet, basename='product-like')
router.register(r'product-reviews', ProductReviewViewSet, basename='product-review')
router.register(r'product-review-replies', ProductReviewReplyViewSet, basename='product-review-reply')
router.register(r'business-follows', BusinessFollowViewSet, basename='business-follow')
router.register(r'chatrooms', ChatRoomViewSet, basename='chatroom')
router.register(r'messages', ChatMessageViewSet, basename='chatmessage')
router.register(r'audit-logs', AuditLogViewSet, basename='auditlog')

urlpatterns = [
    path('api/', include(router.urls)),
    path('api/register/', UserRegistrationView.as_view(), name='register'),
    path('api/login/', CustomLoginView.as_view(), name='login'),
    path('api/token/', SuperuserOnlyTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/api-token-auth/', SuperuserOnlyObtainAuthToken.as_view(), name='api_token_auth'),
    path('api/verify-email/', VerifyEmailView.as_view(), name='verify_email'),
    path('api/change-password/', ChangePasswordView.as_view(), name='change_password'),
    path('api/users/me/', CurrentUserProfile.as_view(), name='current_user_profile'),
]

urlpatterns += [
    path('generate-api', GenerateAPITokenView.as_view(), name='generate_api'),
    path('notifications/pull/', NotificationPullView.as_view(), name='notifications-pull'),
    path('notifications/push/', NotificationPushView.as_view(), name='notifications-push'),
    path('home/', HomeTokenView.as_view(), name='home-token'),
    path('', HomeTokenView.as_view(), name='home-token'),
    
    # PayNow Payment URLs
    path('api/paynow/payment/', PayNowPaymentView.as_view(), name='paynow-payment'),
    path('api/paynow/result/', PayNowResultView.as_view(), name='paynow-result'),
    path('api/paynow/return/', PayNowReturnView.as_view(), name='paynow-return'),
    path('api/tickets/user/', UserTicketsView.as_view(), name='user-tickets'),
    path('verify-ticket/<str:ticket_id>/', TicketVerificationView.as_view(), name='verify-ticket'),
] 