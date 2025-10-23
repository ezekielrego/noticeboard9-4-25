from django.db import models
from django.utils import timezone


class NoticeUser(models.Model):
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255, null=True, blank=True)  # Allow null for Google users
    display_name = models.CharField(max_length=120)
    photo_url = models.URLField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Google OAuth fields
    google_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    auth_provider = models.CharField(max_length=20, default='email', choices=[
        ('email', 'Email'),
        ('google', 'Google'),
    ])
    google_verified = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)

    def __str__(self) -> str:
        # Prefer display_name then email for admin-friendly labels
        try:
            name = (self.display_name or '').strip()
        except Exception:
            name = ''
        if name:
            return f"{name} <{self.email}>"
        return f"{self.email}"

    class Meta:
        db_table = 'notice_users'
        indexes = [
            models.Index(fields=['google_id']),
            models.Index(fields=['email']),
            models.Index(fields=['auth_provider']),
        ]


class EmailVerification(models.Model):
    PURPOSE_VERIFY = 'verify'
    PURPOSE_RESET = 'reset'
    PURPOSE_CHOICES = [
        (PURPOSE_VERIFY, 'verify'),
        (PURPOSE_RESET, 'reset'),
    ]

    email = models.EmailField()
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=10, choices=PURPOSE_CHOICES)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'email_verifications'
        indexes = [
            models.Index(fields=['email', 'purpose']),
        ]


class PremiumListing(models.Model):
    wp_listing_id = models.PositiveBigIntegerField(unique=True, null=True, blank=True)
    title = models.CharField(max_length=255)
    priority = models.IntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'premium_listings'
        indexes = [
            models.Index(fields=['priority', 'created_at'])
        ]


class Listing(models.Model):
    wp_listing_id = models.PositiveBigIntegerField(unique=True)
    last_seen_at = models.DateTimeField(default=timezone.now)
    manual_likes = models.IntegerField(default=0)
    # New enriched fields
    title = models.CharField(max_length=255, blank=True, default='')
    post_type = models.CharField(max_length=64, blank=True, default='')
    location = models.CharField(max_length=255, blank=True, default='')
    tagline = models.CharField(max_length=255, blank=True, default='')
    description_html = models.TextField(blank=True, default='')
    description_text = models.TextField(blank=True, default='')
    phone = models.CharField(max_length=64, blank=True, default='')
    website = models.URLField(blank=True, default='')
    socials_json = models.JSONField(default=dict, blank=True)
    gallery_json = models.JSONField(default=list, blank=True)
    last_detail_refreshed = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'listings'

    def __str__(self) -> str:
        try:
            title = (self.title or '').strip()
        except Exception:
            title = ''
        ident = f"{self.wp_listing_id}" if self.wp_listing_id is not None else 'unknown'
        if title:
            return f"{title} ({ident})"
        return f"Listing {ident}"


class Like(models.Model):
    listing = models.ForeignKey(Listing, to_field='wp_listing_id', db_column='listing_id', on_delete=models.CASCADE)
    user = models.ForeignKey(NoticeUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'likes'
        constraints = [
            models.UniqueConstraint(fields=['listing', 'user'], name='unique_listing_user_like'),
        ]


class Comment(models.Model):
    listing = models.ForeignKey(Listing, to_field='wp_listing_id', db_column='listing_id', on_delete=models.CASCADE)
    user = models.ForeignKey(NoticeUser, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'comments'
        indexes = [
            models.Index(fields=['listing', 'created_at']),
        ]


class Device(models.Model):
    PLATFORM_IOS = 'ios'
    PLATFORM_ANDROID = 'android'
    PLATFORM_CHOICES = [
        (PLATFORM_IOS, 'ios'),
        (PLATFORM_ANDROID, 'android'),
    ]

    user = models.ForeignKey(NoticeUser, on_delete=models.CASCADE)
    platform = models.CharField(max_length=10, choices=PLATFORM_CHOICES)
    token = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'devices'
        indexes = [
            models.Index(fields=['user']),
        ]


class Notification(models.Model):
    user = models.ForeignKey(NoticeUser, on_delete=models.CASCADE)
    type = models.CharField(max_length=50)
    payload_json = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'notifications'
        indexes = [
            models.Index(fields=['user', 'created_at']),
        ]


class AppConfig(models.Model):
    firebase_api_key = models.CharField(max_length=255, null=True, blank=True)
    google_auth_client_id = models.CharField(max_length=255, null=True, blank=True)
    google_maps_api_key = models.CharField(max_length=255, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'app_config'


class Rating(models.Model):
    listing = models.ForeignKey(Listing, to_field='wp_listing_id', db_column='listing_id', on_delete=models.CASCADE)
    user = models.ForeignKey(NoticeUser, on_delete=models.CASCADE)
    value = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ratings'
        constraints = [
            models.UniqueConstraint(fields=['listing', 'user'], name='unique_listing_user_rating'),
        ]


class AdConfig(models.Model):
    enabled = models.BooleanField(default=False)
    switch_seconds = models.PositiveIntegerField(default=8)
    exit_delay_seconds = models.PositiveIntegerField(default=3)
    cta_default_text = models.CharField(max_length=64, default='Learn more')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ad_config'


class Ad(models.Model):
    MEDIA_IMAGE = 'image'
    MEDIA_VIDEO = 'video'
    MEDIA_CHOICES = [
        (MEDIA_IMAGE, 'image'),
        (MEDIA_VIDEO, 'video'),
    ]

    title = models.CharField(max_length=255)
    media_type = models.CharField(max_length=8, choices=MEDIA_CHOICES, default=MEDIA_IMAGE)
    media_url = models.URLField()
    cta_text = models.CharField(max_length=64, blank=True, default='')
    cta_url = models.URLField(blank=True, default='')
    active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ads'
        indexes = [
            models.Index(fields=['active', 'created_at'])
        ]


class TrendingListing(models.Model):
    KIND_COMMENTS = 'comments'
    KIND_LIKES = 'likes'
    KIND_CHOICES = [
        (KIND_COMMENTS, 'comments'),
        (KIND_LIKES, 'likes'),
    ]

    listing = models.ForeignKey(Listing, to_field='wp_listing_id', db_column='listing_id', on_delete=models.CASCADE)
    kind = models.CharField(max_length=16, choices=KIND_CHOICES)
    score = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'trending_listings'
        unique_together = ('listing', 'kind')
        indexes = [
            models.Index(fields=['kind', '-score', '-updated_at'])
        ]


class AppUpdate(models.Model):
    version = models.CharField(max_length=20)
    version_code = models.PositiveIntegerField()
    is_required = models.BooleanField(default=False)
    title = models.CharField(max_length=255)
    message = models.TextField()
    download_url = models.URLField(blank=True, default='')
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'app_updates'
        indexes = [
            models.Index(fields=['active', '-version_code'])
        ]


class PackagePlan(models.Model):
    PLAN_TYPE_PREMIUM = 'premium'
    PLAN_TYPE_FREE = 'free'
    PLAN_TYPE_CHOICES = [
        (PLAN_TYPE_PREMIUM, 'Premium'),
        (PLAN_TYPE_FREE, 'Free'),
    ]

    plan_type = models.CharField(max_length=10, choices=PLAN_TYPE_CHOICES, unique=True)
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True, default='')
    price_text = models.CharField(max_length=100, blank=True, default='')
    description = models.TextField(blank=True, default='')
    features = models.JSONField(default=list, help_text="List of features as strings")
    contact_info = models.JSONField(default=dict, help_text="Contact information (whatsapp, email, phone)")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'package_plans'
        indexes = [
            models.Index(fields=['plan_type', 'active'])
        ]

    def __str__(self):
        return f"{self.get_plan_type_display()} - {self.title}"


class PrivacyComplaint(models.Model):
    COMPLAINT_TYPE_CHOICES = (
        ('data_deletion', 'Data Deletion Request'),
        ('privacy_violation', 'Privacy Violation'),
        ('data_access', 'Data Access Request'),
        ('data_correction', 'Data Correction Request'),
        ('general', 'General Privacy Concern'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('in_review', 'In Review'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    )
    
    user = models.ForeignKey(NoticeUser, on_delete=models.CASCADE, related_name='privacy_complaints', null=True, blank=True)
    email = models.EmailField(help_text="Email address for contact")
    complaint_type = models.CharField(max_length=20, choices=COMPLAINT_TYPE_CHOICES)
    subject = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'privacy_complaints'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Complaint {self.id} - {self.complaint_type} - {self.status}"


class TesterFeedback(models.Model):
    """Model to store feedback from Google Play Store testers"""
    
    FEEDBACK_TYPE_CHOICES = (
        ('bug_report', 'Bug Report'),
        ('feature_request', 'Feature Request'),
        ('ui_ux_feedback', 'UI/UX Feedback'),
        ('performance_issue', 'Performance Issue'),
        ('general_feedback', 'General Feedback'),
        ('app_store_review', 'App Store Review'),
    )
    
    RATING_CHOICES = (
        (1, '1 Star - Poor'),
        (2, '2 Stars - Fair'),
        (3, '3 Stars - Good'),
        (4, '4 Stars - Very Good'),
        (5, '5 Stars - Excellent'),
    )
    
    STATUS_CHOICES = (
        ('new', 'New'),
        ('acknowledged', 'Acknowledged'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    )
    
    # Tester information
    tester_name = models.CharField(max_length=120, blank=True, help_text="Tester's display name")
    tester_email = models.EmailField(blank=True, help_text="Tester's email address")
    device_info = models.CharField(max_length=255, blank=True, help_text="Device model and OS version")
    app_version = models.CharField(max_length=20, blank=True, help_text="App version being tested")
    
    # Feedback content
    feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPE_CHOICES, blank=True)
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES, null=True, blank=True)
    subject = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    steps_to_reproduce = models.TextField(blank=True, help_text="Steps to reproduce the issue (for bug reports)")
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    admin_notes = models.TextField(blank=True, null=True)
    admin_response = models.TextField(blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(blank=True, null=True)
    
    # Email tracking
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'tester_feedback'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['feedback_type', '-created_at']),
        ]
    
    def __str__(self):
        return f"Feedback {self.id} - {self.feedback_type} - {self.tester_name}"



# --- User-generated Listings (local) ---
class UserListing(models.Model):
    """Locally created listing that can optionally reference an existing WordPress listing by wp_listing_id.

    We keep `Listing.wp_listing_id` unique for the synced WP catalog, while this model allows multiple
    local entries tied to the same `wp_listing_id` without uniqueness.
    """

    created_by = models.ForeignKey(NoticeUser, on_delete=models.SET_NULL, null=True, blank=True)
    wp_listing_id = models.PositiveBigIntegerField(null=True, blank=True)
    title = models.CharField(max_length=255)
    tagline = models.CharField(max_length=255, blank=True, default='')
    location = models.CharField(max_length=255, blank=True, default='')
    phone = models.CharField(max_length=64, blank=True, default='')
    website = models.URLField(blank=True, default='')
    socials_json = models.JSONField(default=dict, blank=True)
    description_html = models.TextField(blank=True, default='')
    description_text = models.TextField(blank=True, default='')
    # Optional hero/logo URLs derived from uploads; set by save hooks or views
    cover_image_url = models.URLField(blank=True, default='')
    logo_url = models.URLField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_listings'
        indexes = [
            models.Index(fields=['wp_listing_id', '-created_at']),
            models.Index(fields=['created_by', '-created_at']),
        ]

    def __str__(self) -> str:
        return f"{self.title} (local)"


def user_listing_media_upload_to(instance, filename: str) -> str:
    """Compute upload path for user listing media."""
    import os
    base, ext = os.path.splitext(filename)
    # Guard against empty base
    base = base or 'media'
    # Folder by listing id and media type
    sub = 'images' if instance.media_type == 'image' else 'videos'
    return f'user_listings/{instance.listing_id}/{sub}/{base}{ext}'


class UserListingMedia(models.Model):
    MEDIA_IMAGE = 'image'
    MEDIA_VIDEO = 'video'
    MEDIA_CHOICES = (
        (MEDIA_IMAGE, 'image'),
        (MEDIA_VIDEO, 'video'),
    )

    ROLE_COVER = 'cover'
    ROLE_LOGO = 'logo'
    ROLE_GALLERY = 'gallery'
    ROLE_CHOICES = (
        (ROLE_COVER, 'cover'),
        (ROLE_LOGO, 'logo'),
        (ROLE_GALLERY, 'gallery'),
    )

    listing = models.ForeignKey(UserListing, on_delete=models.CASCADE, related_name='media_items')
    media_type = models.CharField(max_length=8, choices=MEDIA_CHOICES, default=MEDIA_IMAGE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_GALLERY)
    file = models.FileField(upload_to=user_listing_media_upload_to)
    caption = models.CharField(max_length=255, blank=True, default='')
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_listing_media'
        indexes = [
            models.Index(fields=['listing', 'media_type', 'role', 'sort_order']),
        ]

    def __str__(self) -> str:
        return f"{self.media_type}:{self.role} for {self.listing_id}"


class UserCategory(models.Model):
    """Local categories for user listings."""
    slug = models.SlugField(max_length=80, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_categories'
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['name']),
        ]

    def __str__(self) -> str:
        return self.name


# Add M2M on UserListing after UserCategory is defined
UserListing.add_to_class('categories', models.ManyToManyField('UserCategory', related_name='listings', blank=True))


# --- Paynow / Listing payments models ---
class ListingOwner(models.Model):
    """Map a WordPress listing id to a NoticeUser owner (settable by admins)."""
    listing = models.OneToOneField(Listing, to_field='wp_listing_id', db_column='listing_id', on_delete=models.CASCADE)
    owner = models.ForeignKey('NoticeUser', on_delete=models.SET_NULL, null=True, blank=True)
    contact_json = models.JSONField(default=dict, blank=True, help_text='Optional owner contact (phone, email, whatsapp)')

    class Meta:
        db_table = 'listing_owners'

    def __str__(self) -> str:
        return f"Owner for {self.listing.wp_listing_id} -> {self.owner.email if self.owner else 'Unassigned'}"


class ListingPackage(models.Model):
    """A package offered for a listing (e.g., ticket, reservation, featured slot)."""
    listing = models.ForeignKey(Listing, to_field='wp_listing_id', db_column='listing_id', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default='')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=8, default='USD')
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'listing_packages'

    def __str__(self) -> str:
        return f"{self.title} ({self.price} {self.currency})"


class ListingPayment(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'pending'),
        (STATUS_PROCESSING, 'processing'),
        (STATUS_COMPLETED, 'completed'),
        (STATUS_FAILED, 'failed'),
    ]

    purchaser = models.ForeignKey('NoticeUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='purchases')
    owner = models.ForeignKey('NoticeUser', on_delete=models.SET_NULL, null=True, blank=True, related_name='received_payments')
    listing = models.ForeignKey(Listing, to_field='wp_listing_id', db_column='listing_id', on_delete=models.CASCADE)
    package = models.ForeignKey(ListingPackage, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=8, default='USD')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    transaction_id = models.CharField(max_length=128, unique=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Paynow-related fields
    paynow_poll_url = models.URLField(max_length=500, blank=True, null=True)
    paynow_reference = models.CharField(max_length=100, blank=True, null=True)
    paynow_payment_method = models.CharField(max_length=50, blank=True, null=True)
    paynow_phone_number = models.CharField(max_length=50, blank=True, null=True)
    paynow_status_response = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'listing_payments'

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            # generate a readable transaction id
            self.transaction_id = f"LP-{int(time.time())}-{secrets.token_hex(4)}"
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Payment {self.id} {self.transaction_id} {self.status}"

