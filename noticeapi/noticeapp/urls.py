from django.urls import path
from . import views


app_name = 'noticeapp'

urlpatterns = [
    path('health', views.health),
    path('auth/register', views.register),
    path('auth/verify', views.verify_email),
    path('auth/login', views.login_view),
    path('auth/request-reset', views.request_reset),
    path('auth/reset', views.reset_password),
    
    # Google OAuth Authentication
    path('auth/google', views.google_auth),
    path('auth/refresh', views.refresh_token),
    path('auth/profile', views.get_user_profile),

    path('me', views.me),
    path('push-token', views.save_push_token),

    path('listings/<int:listing_id>/like', views.like_listing),
    path('listings/<int:listing_id>/likes/count', views.likes_count),
    path('listings/<int:listing_id>/likes/me', views.likes_me),
    path('listings/<int:listing_id>/comments', views.comments_route),
    path('listings/<int:listing_id>/comments/count', views.comments_count),

    path('admin/sync', views.sync_listings),
    path('admin/listings/<int:listing_id>/likes/increment', views.admin_like_increment),
    path('admin/enrich', views.enrich_all_listings),
    path('admin/enrich/<int:listing_id>', views.enrich_listing_id),

    path('config', views.get_app_config),
    path('config/set', views.set_app_config),

    path('premium', views.premium_listings),

    path('listings/<int:listing_id>/rating', views.rating_route),

    # Ads
    path('ads/active', views.ads_active),

    # Notifications
    path('notifications', views.notifications_list),
    path('notifications/mark-viewed', views.notifications_mark_viewed),
    path('notifications/trending', views.notifications_trending),
    path('notifications/unread-count', views.notifications_unread_count),

    # App Updates
    path('app/check-update', views.check_app_update),
    path('admin/app-updates', views.manage_app_update),
    
    # Package Plans
    path('package-plans', views.get_package_plans),
    path('admin/package-plans', views.manage_package_plans),
    
    # Privacy Policy
    path('help-privacy', views.privacy_policy_view, name='privacy_policy'),
    path('privacy/delete-account', views.privacy_delete_account, name='privacy_delete_account'),
    path('privacy/lodge-complaint', views.privacy_lodge_complaint, name='privacy_lodge_complaint'),
    
    # Tester Feedback
    path('tester-feedback', views.tester_feedback_view, name='tester_feedback'),

    # User Listings (local)
    path('user/listings', views.user_listings_route),
    path('user/listings/<int:ul_id>', views.user_listing_detail),
    path('user/listings/<int:ul_id>/photos', views.user_listing_photos),
    path('user/listings/<int:ul_id>/videos', views.user_listing_videos),
    path('user/listings/<int:ul_id>/html', views.user_listing_html),

    # User Categories (local)
    path('user/categories', views.user_categories_route),
    path('user/listings/<int:ul_id>/categories', views.user_listing_set_categories),
    path('terms', views.terms_of_service),

    # Paynow express checkout flow
    path('payments/create-checkout', views.create_checkout, name='create_checkout'),
    path('payments/create-debug-checkout', views.create_debug_checkout, name='create_debug_checkout'),
    path('payments/checkout/<int:payment_id>/', views.checkout_page, name='checkout_page'),
    path('payments/checkout-submit/<int:payment_id>/', views.checkout_submit, name='checkout_submit'),
    path('payments/checkout-wait/<int:payment_id>/', views.checkout_wait, name='checkout_wait'),
    path('payments/checkout-status/<int:payment_id>/', views.checkout_status, name='checkout_status'),
]


