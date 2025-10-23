from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.html import strip_tags
import uuid

class User(AbstractUser):
    USER_TYPE_CHOICES = (
        ('business', 'Business Owner'),
        ('staff', 'Business Staff'),
        ('customer', 'Customer'),
    )
    
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='customer', db_index=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    email_verified = models.BooleanField(default=False)
    verification_token = models.CharField(max_length=100, blank=True, null=True)
    notification_preferences = models.JSONField(default=dict)
    last_seen = models.DateTimeField(blank=True, null=True, help_text="Last time the user was active.")
    last_login_ip = models.CharField(max_length=45, blank=True, null=True, help_text="Last login IP address.")
    
    region = models.CharField(max_length=100, blank=True, null=True)
    wallet_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    kyc_verified = models.BooleanField(default=False)
    kyc_verified_at = models.DateTimeField(blank=True, null=True)
    training_points = models.IntegerField(default=0)
    
    def __str__(self):
        return getattr(self, 'username', super().__str__())

    def get_notification_preferences(self):
        """Get notification preferences with defaults if not set"""
        if not self.notification_preferences:
            # Set default preferences if none exist
            default_preferences = {
                'email': True,
                'sms': False,
                'product': True,
                'message': True,
                'review': True,
                'business': True
            }
            self.notification_preferences = default_preferences
            self.save(update_fields=['notification_preferences'])
        return self.notification_preferences
    
    def save(self, *args, **kwargs):
        # Set default notification preferences if none exist
        if not self.notification_preferences:
            self.notification_preferences = {
                'email': True,
                'sms': False,
                'product': True,
                'message': True,
                'review': True,
                'business': True
            }
        super().save(*args, **kwargs)

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True, null=True)
    icon = models.CharField(max_length=50, blank=True, null=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, blank=True, null=True, related_name='children')
    color = models.CharField(max_length=7, blank=True, null=True, help_text="Hex color for UI.")
    featured = models.BooleanField(help_text="Is this a featured category?", blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name

class Tag(models.Model):
    name = models.CharField(max_length=50)
    slug = models.SlugField(unique=True)
    color = models.CharField(max_length=7, blank=True, null=True, help_text="Hex color for UI.")
    featured = models.BooleanField(help_text="Is this a featured tag?", blank=True, null=True)
    
    def __str__(self):
        return self.name

class Business(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('pending', 'Pending Verification'),
    )
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_businesses')
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True, null=True, help_text="SEO-friendly URL.")
    description = models.TextField()
    logo = models.ImageField(upload_to='business_logos/', blank=True, null=True)
    cover_image = models.ImageField(upload_to='business_covers/', blank=True, null=True)
    categories = models.ManyToManyField(Category, related_name='businesses', blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name='businesses')
    established_date = models.DateField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(db_index=True, blank=True, null=True)
    views = models.PositiveIntegerField(default=0)
    likes = models.PositiveIntegerField(default=0)
    is_verified = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    # location = models.PointField(blank=True, null=True)  # Uncomment if using GeoDjango
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Businesses"
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

class BusinessLocation(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='locations')
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, blank=True, null=True)
    is_primary = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{getattr(self.business, 'name', str(self.business))} - {getattr(self, 'city', '')}, {getattr(self, 'country', '')}"

class BusinessHours(models.Model):
    DAY_CHOICES = (
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    )
    
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='business_hours')
    day = models.IntegerField(choices=DAY_CHOICES)
    opening_time = models.TimeField()
    closing_time = models.TimeField()
    is_closed = models.BooleanField(default=False)
    
    class Meta:
        unique_together = ('business', 'day')
        ordering = ['day']
    
    def __str__(self):
        return f"{getattr(self.business, 'name', str(self.business))} - {self.get_day_display()}"  # type: ignore

class Staff(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_profile')
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='staff_members')
    position = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    joined_date = models.DateField(default=timezone.now)
    permissions = models.JSONField(default=dict)  # Store staff permissions
    
    class Meta:
        verbose_name_plural = "Staff"
        ordering = ['-joined_date']
    
    def __str__(self):
        return f"{getattr(self.user, 'get_full_name', lambda: str(self.user))()} - {getattr(self.business, 'name', str(self.business))}"  # type: ignore

class BusinessMedia(models.Model):
    MEDIA_TYPE_CHOICES = (
        ('image', 'Image'),
        ('video', 'Video'),
    )
    
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='media')
    media_type = models.CharField(max_length=5, choices=MEDIA_TYPE_CHOICES)
    file = models.FileField(upload_to='business_media/')
    caption = models.CharField(max_length=255, blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-is_featured', '-created_at']
    
    def __str__(self):
        return f"{getattr(self.business, 'name', str(self.business))} - {getattr(self, 'media_type', '')}"

class BusinessRating(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_ratings')
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    review = models.TextField(blank=True, null=True)
    reply = models.TextField(blank=True, null=True, help_text="Business owner's reply to the review.")
    helpful_count = models.PositiveIntegerField(help_text="Number of users who found this review helpful.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('business', 'user')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{getattr(self.user, 'username', str(self.user))} rated {getattr(self.business, 'name', str(self.business))} {getattr(self, 'rating', '')} stars"

class StaffRating(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name='ratings')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_staff_ratings')
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    review = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('staff', 'user')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{getattr(self.user, 'username', str(self.user))} rated {getattr(getattr(self.staff, 'user', None), 'username', str(self.staff))} {getattr(self, 'rating', '')} stars"

class TicketType(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='ticket_types')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity_available = models.PositiveIntegerField()
    start_sale_date = models.DateTimeField()
    end_sale_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{getattr(self, 'name', '')} - {getattr(self.business, 'name', str(self.business))}"

class Ticket(models.Model):
    ticket_type = models.ForeignKey(TicketType, on_delete=models.CASCADE, related_name='tickets')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='purchased_tickets')
    staff = models.ForeignKey(Staff, on_delete=models.SET_NULL, blank=True, null=True, related_name='assigned_tickets')
    purchase_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='valid', choices=(
        ('valid', 'Valid'),
        ('used', 'Used'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ))
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    qr_code = models.ImageField(upload_to='ticket_qrcodes/', blank=True, null=True)
    used_at = models.DateTimeField(blank=True, null=True, help_text="When the ticket was used.")
    barcode = models.CharField(max_length=100, blank=True, null=True, help_text="Barcode for physical scanning.")
    
    def __str__(self):
        return f"Ticket #{getattr(self, 'id', '')} - {getattr(getattr(self, 'ticket_type', None), 'name', str(getattr(self, 'ticket_type', '')))}"

class MessageThread(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    subject = models.CharField(max_length=200, blank=True, null=True)
    
    def __str__(self):
        return self.subject or f"Thread {getattr(self, 'id', '')}"

class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='messages', blank=True, null=True)
    subject = models.CharField(max_length=200)
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    attachment = models.FileField(upload_to='message_attachments/', blank=True, null=True)
    thread = models.ForeignKey(MessageThread, on_delete=models.SET_NULL, blank=True, null=True, related_name='messages')
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Message from {getattr(self.sender, 'username', str(self.sender))} to {getattr(self.recipient, 'username', str(self.recipient))}"

class FavoriteBusiness(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favorite_businesses')
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'business')
    
    def __str__(self):
        return f"{getattr(self.user, 'username', str(self.user))} likes {getattr(self.business, 'name', str(self.business))}"

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('new_listing', 'New Listing'),
        ('message', 'Message'),
        ('rating', 'Rating'),
        ('ticket', 'Ticket Update'),
        ('system', 'System Notification'),
    )
    
    users = models.ManyToManyField(User, related_name='notifications')
    is_active = models.BooleanField(default=True)
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    related_id = models.PositiveIntegerField(blank=True, null=True)  # ID of related object
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(auto_now_add=True, help_text="When the notification was sent.")
    read_at = models.DateTimeField(blank=True, null=True, help_text="When the notification was read.")
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{getattr(self.notification_type, '__str__', lambda: str(self.notification_type))()} notification for {getattr(self.user, 'username', str(self.user))}"

class Subscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='subscribers', blank=True, null=True)
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='subscribers', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'category', 'business')
    
    def __str__(self):
        if self.category:
            return f"{getattr(self.user, 'username', str(self.user))} subscribed to {getattr(self.category, 'name', str(self.category))}"
        elif self.business:
            return f"{getattr(self.user, 'username', str(self.user))} subscribed to {getattr(self.business, 'name', str(self.business))}"
        else:
            return f"{getattr(self.user, 'username', str(self.user))} subscription"

class Ad(models.Model):
    AD_TYPE_CHOICES = (
        ('image', 'Image'),
        ('video', 'Video'),
    )
    type = models.CharField(max_length=10, choices=AD_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    button = models.CharField(max_length=100, blank=True, null=True)
    media = models.URLField()
    link = models.URLField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

# class Product(models.Model):
#     category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products', blank=True, null=True)
#     business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='products')
#     name = models.CharField(max_length=200)
#     description = models.TextField(blank=True, null=True)
#     price = models.DecimalField(max_digits=12, decimal_places=2)
#     quantity = models.PositiveIntegerField()
#     unit = models.CharField(max_length=50)
#     harvest_date = models.DateField(blank=True, null=True)
#     status = models.CharField(max_length=50, blank=True, null=True)
#     is_organic = models.BooleanField(default=False)
#     is_featured = models.BooleanField(default=False)
#     is_verified = models.BooleanField(default=False)
#     type = models.CharField(max_length=50, blank=True, null=True)
#     image = models.ImageField(upload_to='product_images/', blank=True, null=True)
#     video = models.FileField(upload_to='product_videos/', blank=True, null=True)
#     location = models.CharField(max_length=200, blank=True, null=True)
#     social_media_link = models.URLField(blank=True, null=True, help_text="Social media link for the product")
#     is_opportunity = models.BooleanField(default=False)
#     sold_count = models.PositiveIntegerField(default=0)
#     manual_likes_count = models.PositiveIntegerField(default=0, help_text="Manual likes count that admins can edit")
#     views = models.PositiveIntegerField(default=0, help_text="Number of times this product has been viewed")
#     # New optional fields for events/details
#     duration = models.CharField(max_length=100, blank=True, null=True)
#     capacity = models.IntegerField(blank=True, null=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

#     def __str__(self):
#         return self.name

#     @property
#     def total_likes(self):
#         """Get total number of likes for this product (manual + user likes)"""
#         return self.manual_likes_count + self.likes.count()

#     @property
#     def primary_location(self):
#         """Get primary location from business locations or fallback to product location"""
#         if self.business and hasattr(self.business, 'locations'):
#             primary_location = self.business.locations.filter(is_primary=True).first()
#             if primary_location:
#                 return f"{primary_location.city}, {primary_location.country}"
#         return self.location or "Location not specified"
    
#     def increment_views(self):
#         """Increment the view count for this product"""
#         self.views += 1
#         self.save(update_fields=['views'])
# In your core/models.py file, update the Product model

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products', blank=True, null=True)
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='products')  # Add this line
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField()
    unit = models.CharField(max_length=50)
    harvest_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=50, blank=True, null=True)
    is_organic = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    type = models.CharField(max_length=50, blank=True, null=True)
    image = models.ImageField(upload_to='product_images/', blank=True, null=True)
    video = models.FileField(upload_to='product_videos/', blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True)
    social_media_link = models.URLField(blank=True, null=True, help_text="Social media link for the product")
    is_opportunity = models.BooleanField(default=False)
    sold_count = models.PositiveIntegerField(default=0)
    manual_likes_count = models.PositiveIntegerField(default=0, help_text="Manual likes count that admins can edit")
    views = models.PositiveIntegerField(default=0, help_text="Number of times this product has been viewed")
    # New optional fields for events/details
    duration = models.CharField(max_length=100, blank=True, null=True)
    capacity = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def total_likes(self):
        """Get total number of likes for this product (manual + user likes)"""
        return self.manual_likes_count + self.likes.count()

    @property
    def primary_location(self):
        """Get primary location from business locations or fallback to product location"""
        if self.business and hasattr(self.business, 'locations'):
            primary_location = self.business.locations.filter(is_primary=True).first()
            if primary_location:
                return f"{primary_location.city}, {primary_location.country}"
        return self.location or "Location not specified"
    
    def increment_views(self):
        """Increment the view count for this product"""
        self.views += 1
        self.save(update_fields=['views'])

class ProductLike(models.Model):
    """Model to track product likes for both authenticated users and guests"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='product_likes')
    guest_id = models.CharField(max_length=100, null=True, blank=True, help_text="Unique identifier for guest users")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = [
            ('product', 'user'),  # One like per user per product
            ('product', 'guest_id'),  # One like per guest per product
            ('product', 'ip_address'),  # One like per IP per product (fallback)
        ]
        indexes = [
            models.Index(fields=['product', 'user']),
            models.Index(fields=['product', 'guest_id']),
            models.Index(fields=['product', 'ip_address']),
        ]
    
    def __str__(self):
        if self.user:
            return f"{self.user.email} likes {self.product.name}"
        elif self.guest_id:
            return f"Guest {self.guest_id} likes {self.product.name}"
        else:
            return f"IP {self.ip_address} likes {self.product.name}"

class ProductReview(models.Model):
    """Model to track product reviews/comments"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='product_reviews')
    content = models.TextField()
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [('product', 'user')]  # One review per user per product
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Review by {self.user.email} for {self.product.name}"


class ProductReviewReply(models.Model):
    """Model to track replies to product reviews"""
    review = models.ForeignKey(ProductReview, on_delete=models.CASCADE, related_name='replies')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='review_replies')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']  # Oldest first for chat-like display
    
    def __str__(self):
        return f"Reply by {self.user.email} to review {self.review.id}"

class BusinessFollow(models.Model):
    """Model to track business follows for notifications"""
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='followers')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followed_businesses')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = [('business', 'user')]  # One follow per user per business
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} follows {self.business.name}"

class ProductNegotiation(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
    )
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='negotiations')
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='negotiations')
    proposed_price = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Negotiation for {self.product.name} by {self.buyer.email}"

class ChatRoom(models.Model):
    name = models.CharField(max_length=200)
    users = models.ManyToManyField(User, related_name='chatrooms')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class ChatMessage(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chat_messages')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Message in {self.room.name} by {self.sender.email}"

# Signals
@receiver(post_save, sender=Business)
def notify_subscribers(sender, instance, created, **kwargs):
    if created:
        # Get all users subscribed to the business's categories
        subscriptions = Subscription.objects.filter(category__in=instance.categories.all())
        
        for subscription in subscriptions:
            # Create notification
            notification = Notification.objects.create(
                notification_type='new_listing',
                title=f"New Business Listing: {instance.name}",
                message=f"A new business {instance.name} has been listed in {(subscription.category.name if subscription.category else 'a category')} category.",
                related_id=instance.id
            )
            notification.users.add(subscription.user)
            
            # Send email if user has email notifications enabled
            prefs = subscription.user.get_notification_preferences()
            if prefs.get('email', True):  # Default to True if not set
                category_name = subscription.category.name if subscription.category else "a category"
                subject = f"New Business Listing in {category_name}"
                html_message = render_to_string('emails/new_listing.html', {
                    'business': instance,
                    'category': subscription.category,
                    'user': subscription.user
                })
                plain_message = strip_tags(html_message)
                send_mail(
                    subject,
                    plain_message,
                    settings.DEFAULT_FROM_EMAIL,
                    [subscription.user.email],
                    html_message=html_message,
                    fail_silently=True
                )

@receiver(post_save, sender=Message)
def notify_message_recipient(sender, instance, created, **kwargs):
    if created:
        # Create notification for message recipient
        notification = Notification.objects.create(
            notification_type='message',
            title=f"New Message from {instance.sender.first_name or instance.sender.username}",
            message=f"You have a new message: {instance.subject}",
            related_id=instance.id
        )
        notification.users.add(instance.recipient)
        
        # Send email if recipient has email notifications enabled
        prefs = instance.recipient.get_notification_preferences()
        if prefs.get('email', True) and prefs.get('message', True):  # Check both email and message preferences
            subject = f"New Message: {instance.subject}"
            html_message = render_to_string('emails/new_message.html', {
                'message': instance,
                'user': instance.recipient
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [instance.recipient.email],
                html_message=html_message,
                fail_silently=True
            )

@receiver(post_save, sender=BusinessRating)
def notify_business_rating(sender, instance, created, **kwargs):
    if created:
        # Create notification for business owner
        notification = Notification.objects.create(
            notification_type='rating',
            title=f"New Review for {instance.business.name}",
            message=f"{instance.user.first_name or instance.user.username} left a {instance.rating}-star review for your business.",
            related_id=instance.id
        )
        notification.users.add(instance.business.owner)
        
        # Send email if business owner has email notifications enabled
        prefs = instance.business.owner.get_notification_preferences()
        if prefs.get('email', True) and prefs.get('review', True):  # Check both email and review preferences
            subject = f"New Review for {instance.business.name}"
            html_message = render_to_string('emails/new_review.html', {
                'rating': instance,
                'user': instance.business.owner
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [instance.business.owner.email],
                html_message=html_message,
                fail_silently=True
            )

@receiver(post_save, sender=ProductNegotiation)
def notify_product_negotiation(sender, instance, created, **kwargs):
    if created:
        # Create notification for product owner
        notification = Notification.objects.create(
            notification_type='order',
            title=f"New Negotiation for {instance.product.name}",
            message=f"{instance.buyer.first_name or instance.buyer.username} proposed ${instance.proposed_price} for {instance.product.name}",
            related_id=instance.id
        )
        notification.users.add(instance.product.business.owner)
        
        # Send email if product owner has email notifications enabled
        prefs = instance.product.business.owner.get_notification_preferences()
        if prefs.get('email', True) and prefs.get('product', True):  # Check both email and product preferences
            subject = f"New Negotiation for {instance.product.name}"
            html_message = render_to_string('emails/new_negotiation.html', {
                'negotiation': instance,
                'user': instance.product.business.owner
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [instance.product.business.owner.email],
                html_message=html_message,
                fail_silently=True
            )

@receiver(post_save, sender=Product)
def notify_product_created(sender, instance, created, **kwargs):
    if created:
        # Create notification for business owner about new product
        notification = Notification.objects.create(
            notification_type='business',
            title=f"Product Created: {instance.name}",
            message=f"Your product '{instance.name}' has been successfully created and is now live.",
            related_id=instance.id
        )
        notification.users.add(instance.business.owner)
        
        # Send email if business owner has email notifications enabled
        prefs = instance.business.owner.get_notification_preferences()
        if prefs.get('email', True) and prefs.get('business', True):  # Check both email and business preferences
            subject = f"Product Created: {instance.name}"
            html_message = render_to_string('emails/product_created.html', {
                'product': instance,
                'user': instance.business.owner
            })
            plain_message = strip_tags(html_message)
            send_mail(
                subject,
                plain_message,
                settings.DEFAULT_FROM_EMAIL,
                [instance.business.owner.email],
                    html_message=html_message,
                    fail_silently=True
                )

class AuditLog(models.Model):
    """System audit log for tracking user actions"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    action_type = models.CharField(max_length=50, help_text="Type of action performed (create, update, delete, etc.)")
    model_name = models.CharField(max_length=100, help_text="Name of the model affected")
    object_id = models.CharField(max_length=100, help_text="ID of the object affected")
    details = models.JSONField(default=dict, help_text="JSON details of the action")
    ip_address = models.GenericIPAddressField(help_text="IP address of the user")
    timestamp = models.DateTimeField(auto_now_add=True, help_text="When the action occurred")
    user_agent = models.TextField(blank=True, null=True, help_text="User agent string")
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
    
    def __str__(self):
        return f"{self.action_type} on {self.model_name} by {self.user or 'Anonymous'} at {self.timestamp}"

class PayNowPayment(models.Model):
    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
        ('failed', 'Failed'),
        ('expired', 'Expired'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='paynow_payments')
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='paynow_payments')
    quantity = models.PositiveIntegerField(default=1, help_text="Number of tickets purchased")
    base_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Base ticket price per unit")
    commission_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Commission amount added")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Total amount including commission")
    # Keep old amount field for backward compatibility
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    reference = models.CharField(max_length=100, unique=True, help_text="Merchant reference")
    paynow_reference = models.CharField(max_length=100, blank=True, null=True, help_text="PayNow reference")
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    poll_url = models.URLField(blank=True, null=True)
    hash = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment {self.reference} - {self.status}"
    
    def save(self, *args, **kwargs):
        # Calculate total amount if not set
        if not self.total_amount:
            if self.base_amount and self.commission_amount:
                self.total_amount = (self.base_amount * self.quantity) + self.commission_amount
            elif self.amount:
                # Fallback to old amount field
                self.total_amount = self.amount
        super().save(*args, **kwargs)

class TicketPurchase(models.Model):
    TICKET_STATUS_CHOICES = (
        ('pending', 'Pending Payment'),
        ('active', 'Active'),
        ('used', 'Used'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ticket_purchases')
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='ticket_purchases')
    payment = models.ForeignKey(PayNowPayment, on_delete=models.CASCADE, related_name='ticket_purchases')
    quantity = models.PositiveIntegerField(default=1, help_text="Number of tickets purchased")
    ticket_id = models.CharField(max_length=100, unique=True, help_text="Unique ticket identifier")
    qr_code = models.ImageField(upload_to='ticket_qrcodes/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=TICKET_STATUS_CHOICES, default='pending')
    purchase_date = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(blank=True, null=True)
    business_name = models.CharField(max_length=200, help_text="Business name at time of purchase")
    product_name = models.CharField(max_length=200, help_text="Product name at time of purchase")
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        ordering = ['-purchase_date']
    
    def __str__(self):
        return f"Ticket {self.ticket_id} - {self.product_name} (x{self.quantity})"
    
    def save(self, *args, **kwargs):
        if not self.ticket_id:
            # Generate unique ticket ID
            import uuid
            self.ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"
        
        if not self.business_name and self.product.business:
            self.business_name = self.product.business.name
        
        if not self.product_name:
            self.product_name = self.product.name
            
        super().save(*args, **kwargs)

class Commission(models.Model):
    """Admin-controlled commission model for ticket pricing"""
    name = models.CharField(max_length=100, help_text="Commission name/description")
    rate = models.DecimalField(max_digits=5, decimal_places=2, help_text="Commission rate as percentage")
    fixed_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Fixed commission amount")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.rate}% + ${self.fixed_amount}"
    
    def calculate_commission(self, base_amount):
        """Calculate commission amount for a given base amount"""
        percentage_amount = (base_amount * self.rate) / 100
        return percentage_amount + self.fixed_amount