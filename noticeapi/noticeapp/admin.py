from django.contrib import admin
from django import forms

from .models import (
    NoticeUser,
    EmailVerification,
    Listing,
    Like,
    Comment,
    Device,
    Notification,
    AppConfig,
    PremiumListing,
    Ad,
    AdConfig,
    AppUpdate,
    PackagePlan,
    TesterFeedback,
    UserListing,
    UserListingMedia,
    UserCategory,
    ListingOwner,
    ListingPackage,
    ListingPayment,
)


@admin.register(NoticeUser)
class NoticeUserAdmin(admin.ModelAdmin):
    list_display = ('id', 'email', 'display_name', 'photo_url', 'created_at')
    search_fields = ('email', 'display_name')
    list_filter = ('created_at',)
    ordering = ('-id',)


@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'email', 'purpose', 'code', 'expires_at', 'used_at', 'created_at')
    search_fields = ('email', 'code')
    list_filter = ('purpose', 'created_at')
    ordering = ('-id',)


@admin.register(PremiumListing)
class PremiumListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'wp_listing_id', 'priority', 'active', 'created_at')
    list_filter = ('active',)
    search_fields = ('title',)

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('wp_listing_id', 'title', 'post_type', 'location', 'last_seen_at')
    search_fields = ('wp_listing_id', 'title', 'location')

@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ('listing', 'user', 'created_at')
    search_fields = ('listing__wp_listing_id', 'user__email')

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('listing', 'user', 'created_at')
    search_fields = ('listing__wp_listing_id', 'user__email', 'text')


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'platform', 'token', 'created_at')
    search_fields = ('user__email', 'token')
    list_filter = ('platform', 'created_at')
    ordering = ('-id',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'type', 'created_at', 'read_at')
    search_fields = ('user__email', 'type')


@admin.register(AppConfig)
class AppConfigAdmin(admin.ModelAdmin):
    list_display = ('firebase_api_key', 'google_auth_client_id', 'google_maps_api_key', 'updated_at')


@admin.register(Ad)
class AdAdmin(admin.ModelAdmin):
    list_display = ('title', 'media_type', 'active', 'starts_at', 'ends_at', 'created_at')
    list_filter = ('active', 'media_type')
    search_fields = ('title',)


@admin.register(AdConfig)
class AdConfigAdmin(admin.ModelAdmin):
    list_display = ('enabled', 'switch_seconds', 'exit_delay_seconds', 'cta_default_text', 'updated_at')


@admin.register(AppUpdate)
class AppUpdateAdmin(admin.ModelAdmin):
    list_display = (
        'version', 
        'version_code', 
        'title', 
        'is_required', 
        'active', 
        'created_at',
        'download_url_preview'
    )
    list_filter = ('active', 'is_required', 'created_at')
    search_fields = ('version', 'title', 'message')
    ordering = ('-version_code',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('version', 'version_code', 'title', 'message')
        }),
        ('Update Settings', {
            'fields': ('is_required', 'active')
        }),
        ('Download Information', {
            'fields': ('download_url',),
            'description': 'URL where users can download the update (e.g., Play Store link)'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')
    
    def download_url_preview(self, obj):
        """Show a preview of the download URL"""
        if obj.download_url:
            if len(obj.download_url) > 50:
                return f"{obj.download_url[:47]}..."
            return obj.download_url
        return "No URL"
    download_url_preview.short_description = "Download URL"
    
    def get_queryset(self, request):
        """Order by version code descending"""
        return super().get_queryset(request).order_by('-version_code')
    
    def save_model(self, request, obj, form, change):
        """Custom save logic"""
        super().save_model(request, obj, form, change)
        
        # If this update is set as active and required, deactivate other required updates
        if obj.active and obj.is_required:
            AppUpdate.objects.filter(
                is_required=True,
                active=True
            ).exclude(id=obj.id).update(active=False)


@admin.register(PackagePlan)
class PackagePlanAdmin(admin.ModelAdmin):
    list_display = (
        'plan_type',
        'title',
        'subtitle',
        'price_text',
        'active',
        'created_at',
    )
    list_filter = ('active', 'plan_type', 'created_at')
    search_fields = ('title', 'subtitle', 'description')
    ordering = ('plan_type',)

    fieldsets = (
        ('Basic Information', {
            'fields': ('plan_type', 'title', 'subtitle', 'price_text')
        }),
        ('Content', {
            'fields': ('description', 'features')
        }),
        ('Contact Information', {
            'fields': ('contact_info',),
            'description': 'JSON format: {"whatsapp": "phone_number", "email": "email_address", "phone": "phone_number"}'
        }),
        ('Settings', {
            'fields': ('active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ('created_at', 'updated_at')

    def get_queryset(self, request):
        """Order by plan type"""
        return super().get_queryset(request).order_by('plan_type')


@admin.register(TesterFeedback)
class TesterFeedbackAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'tester_name',
        'tester_email',
        'feedback_type',
        'rating',
        'status',
        'email_sent',
        'created_at',
    )
    list_filter = (
        'feedback_type',
        'status',
        'rating',
        'email_sent',
        'created_at',
    )
    search_fields = (
        'tester_name',
        'tester_email',
        'subject',
        'description',
    )
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Tester Information', {
            'fields': ('tester_name', 'tester_email', 'device_info', 'app_version')
        }),
        ('Feedback Details', {
            'fields': ('feedback_type', 'rating', 'subject', 'description', 'steps_to_reproduce')
        }),
        ('Status & Management', {
            'fields': ('status', 'admin_notes', 'admin_response')
        }),
        ('Email Tracking', {
            'fields': ('email_sent', 'email_sent_at'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'resolved_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at', 'email_sent_at')
    
    def get_queryset(self, request):
        """Order by creation date descending"""
        return super().get_queryset(request).order_by('-created_at')
    
    def save_model(self, request, obj, form, change):
        """Custom save logic"""
        super().save_model(request, obj, form, change)
        
        # If status is changed to resolved, set resolved_at
        if obj.status == 'resolved' and not obj.resolved_at:
            from django.utils import timezone
            obj.resolved_at = timezone.now()
            obj.save(update_fields=['resolved_at'])


@admin.register(UserListing)
class UserListingAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'wp_listing_id',
        'created_by',
        'location',
        'created_at',
        'updated_at',
    )
    search_fields = ('title', 'location', 'wp_listing_id', 'created_by__email')
    list_filter = ('created_at', 'updated_at')
    ordering = ('-id',)


@admin.register(UserListingMedia)
class UserListingMediaAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'listing',
        'media_type',
        'role',
        'file',
        'sort_order',
        'created_at',
    )
    list_filter = ('media_type', 'role', 'created_at')
    search_fields = ('listing__title', 'listing__id')
    ordering = ('listing', 'role', 'sort_order')


@admin.register(UserCategory)
class UserCategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'slug', 'created_at')
    search_fields = ('name', 'slug')
    ordering = ('name',)



@admin.register(ListingOwner)
class ListingOwnerAdmin(admin.ModelAdmin):
    list_display = ('listing', 'owner')
    search_fields = ('listing__wp_listing_id', 'owner__email')
    raw_id_fields = ('listing',)
    autocomplete_fields = ('owner',)


class ListingPackageAdminForm(forms.ModelForm):
    wp_listing_id = forms.IntegerField(required=False, label='WP Listing ID', help_text='Optional: enter the WordPress listing id to link')

    class Meta:
        model = ListingPackage
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If editing an existing package, populate wp_listing_id from the related listing
        if self.instance and getattr(self.instance, 'listing', None):
            try:
                self.fields['wp_listing_id'].initial = getattr(self.instance.listing, 'wp_listing_id', None)
            except Exception:
                pass


@admin.register(ListingPackage)
class ListingPackageAdmin(admin.ModelAdmin):
    form = ListingPackageAdminForm
    list_display = ('id', 'title', 'listing', 'price', 'currency', 'active', 'created_at')
    list_filter = ('active', 'currency')
    search_fields = ('title', 'listing__wp_listing_id')
    raw_id_fields = ('listing',)

    def save_model(self, request, obj, form, change):
        # If admin provided a wp_listing_id manually, resolve/create Listing and assign
        wp_id = form.cleaned_data.get('wp_listing_id') if form.is_valid() else None
        if wp_id:
            try:
                listing_obj, _ = Listing.objects.get_or_create(wp_listing_id=int(wp_id))
                obj.listing = listing_obj
            except Exception:
                pass
        super().save_model(request, obj, form, change)


@admin.register(ListingPayment)
class ListingPaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'transaction_id', 'listing', 'package', 'purchaser', 'owner', 'amount', 'currency', 'status', 'created_at')
    list_filter = ('status', 'currency', 'created_at')
    search_fields = ('transaction_id', 'purchaser__email', 'owner__email', 'listing__wp_listing_id')

