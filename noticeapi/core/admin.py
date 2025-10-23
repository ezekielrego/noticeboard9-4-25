from django.contrib import admin
from .models import (
    User, Category, Tag, Business, BusinessLocation, BusinessHours, Staff, BusinessMedia, BusinessRating, StaffRating, TicketType, Ticket, MessageThread, Message, FavoriteBusiness, Notification, Subscription, Product, ProductNegotiation, ChatRoom, ChatMessage, AuditLog, ProductReview, ProductReviewReply, Commission
)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'business', 'category', 'price', 'quantity', 'unit', 'views', 'manual_likes_count', 'total_likes', 'is_featured', 'is_verified', 'created_at']
    list_filter = ['category', 'is_featured', 'is_verified', 'is_organic', 'type', 'created_at']
    search_fields = ['name', 'description', 'business__name']
    readonly_fields = ['total_likes', 'created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'category', 'business', 'price', 'quantity', 'unit')
        }),
        ('Product Details', {
            'fields': ('harvest_date', 'status', 'is_organic', 'is_featured', 'is_verified', 'type', 'image', 'video')
        }),
        ('Location & Social', {
            'fields': ('location', 'social_media_link', 'is_opportunity')
        }),
        ('Statistics', {
            'fields': ('views', 'sold_count', 'manual_likes_count', 'total_likes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'rate', 'fixed_amount', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name',)
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'rate', 'fixed_amount', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

admin.site.register(User)
admin.site.register(Category)
admin.site.register(Tag)
admin.site.register(Business)
admin.site.register(BusinessLocation)
admin.site.register(BusinessHours)
admin.site.register(Staff)
admin.site.register(BusinessMedia)
admin.site.register(BusinessRating)
admin.site.register(StaffRating)
admin.site.register(TicketType)
admin.site.register(Ticket)
admin.site.register(MessageThread)
admin.site.register(Message)
admin.site.register(FavoriteBusiness)
admin.site.register(Notification)
admin.site.register(Subscription)
admin.site.register(ProductNegotiation)
admin.site.register(ChatRoom)
admin.site.register(ChatMessage)
admin.site.register(AuditLog)
admin.site.register(ProductReview)
admin.site.register(ProductReviewReply)
