from rest_framework import serializers
from .models import (
    User, Category, Tag, Business, BusinessLocation, BusinessHours, Staff, BusinessMedia, BusinessRating, StaffRating, TicketType, Ticket, MessageThread, Message, FavoriteBusiness, Notification, Subscription, Ad, Product, ProductNegotiation, ChatRoom, ChatMessage, AuditLog, ProductLike, ProductReview, ProductReviewReply, BusinessFollow
)
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)
    name = serializers.CharField(source='first_name', required=True)
    role = serializers.CharField(source='user_type', required=True)

    class Meta:
        model = User
        fields = ('id', 'name', 'email', 'password', 'role')

    def create(self, validated_data):
        import random
        from django.core.mail import send_mail
        from django.conf import settings
        try:
            validated_data['first_name'] = validated_data.pop('first_name', '')
            validated_data['user_type'] = validated_data.pop('user_type', 'customer')
            verification_code = str(random.randint(100000, 999999))
            user = User(
                email=validated_data['email'],
                username=validated_data['email'],
                first_name=validated_data['first_name'],
                user_type=validated_data['user_type'],
                email_verified=False,
                verification_token=verification_code
            )
            user.set_password(validated_data['password'])
            user.save()
            
            # Send verification email using Django's email backend
            subject = 'Your Verification Code'
            message = f'Your verification code is: {verification_code}'
            
            try:
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception as e:
                raise serializers.ValidationError({'detail': f'Failed to send verification email: {e}'})
            
            return user
        except Exception as e:
            raise serializers.ValidationError({'detail': f'Failed to register user: {e}'})

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = '__all__'
    
    def to_representation(self, instance):
        """Custom representation to handle notification preferences with defaults"""
        data = super().to_representation(instance)
        
        # Handle notification preferences with defaults
        if not data.get('notification_preferences'):
            data['notification_preferences'] = {
                'email': True,
                'sms': False,
                'product': True,
                'message': True,
                'review': True,
                'business': True
            }
        
        return data
    
    def update(self, instance, validated_data):
        """Custom update method to handle notification preferences"""
        # Handle notification preferences specifically
        if 'notification_preferences' in validated_data:
            instance.notification_preferences = validated_data['notification_preferences']
        
        # Update other fields
        for attr, value in validated_data.items():
            if attr != 'notification_preferences':
                setattr(instance, attr, value)
        
        instance.save()
        return instance

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = '__all__'

class BusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = '__all__'
        read_only_fields = ('owner', 'slug', 'views', 'likes', 'is_verified', 'status', 'created_at', 'updated_at')
    


class BusinessLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessLocation
        fields = '__all__'

class BusinessHoursSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessHours
        fields = '__all__'

class StaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = Staff
        fields = '__all__'

class BusinessMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessMedia
        fields = '__all__'

class BusinessRatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessRating
        fields = '__all__'

class StaffRatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffRating
        fields = '__all__'

class TicketTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketType
        fields = '__all__'

class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = '__all__'

class MessageThreadSerializer(serializers.ModelSerializer):
    class Meta:
        model = MessageThread
        fields = '__all__'

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = '__all__'

class FavoriteBusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = FavoriteBusiness
        fields = '__all__'

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ('created_at', 'sent_at', 'read_at')

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Add user-specific data
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            data['is_read_by_user'] = instance.users.filter(id=request.user.id).exists() and instance.is_read
        return data

class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = '__all__'

class AdSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ad
        fields = '__all__'

class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    business_name = serializers.CharField(source='business.name', read_only=True)
    # Allow writing business via primary key while keeping nested business read-only in responses
    business_id = serializers.PrimaryKeyRelatedField(source='business', queryset=Business.objects.all(), write_only=True)
    business = BusinessSerializer(read_only=True)
    total_likes = serializers.IntegerField(read_only=True)
    manual_likes_count = serializers.IntegerField(read_only=True)
    primary_location = serializers.CharField(read_only=True)
    views = serializers.IntegerField(read_only=True)
    is_liked_by_user = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = '__all__'

    def get_is_liked_by_user(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        elif request:
            # Check for guest like
            guest_id = request.session.get('guest_id')
            ip_address = self.get_client_ip(request)
            if guest_id:
                return obj.likes.filter(guest_id=guest_id).exists()
            elif ip_address:
                return obj.likes.filter(ip_address=ip_address).exists()
        return False

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class ProductLikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductLike
        fields = '__all__'
        read_only_fields = ('created_at',)

class ProductReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_avatar = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductReview
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'user')
    
    def get_user_avatar(self, obj):
        # Return user avatar if available, otherwise return default
        if hasattr(obj.user, 'avatar') and obj.user.avatar:
            return obj.user.avatar.url if hasattr(obj.user.avatar, 'url') else obj.user.avatar
        return None
    
    def get_replies(self, obj):
        # Get replies for this review
        replies = obj.replies.all()
        return ProductReviewReplySerializer(replies, many=True, context=self.context).data


class ProductReviewReplySerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_avatar = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductReviewReply
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'user')
    
    def get_user_avatar(self, obj):
        # Return user avatar if available, otherwise return default
        if hasattr(obj.user, 'avatar') and obj.user.avatar:
            return obj.user.avatar.url if hasattr(obj.user.avatar, 'url') else obj.user.avatar
        return None

class BusinessFollowSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source='business.name', read_only=True)
    user_name = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = BusinessFollow
        fields = '__all__'
        read_only_fields = ('created_at', 'user')

class ProductNegotiationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductNegotiation
        fields = '__all__'

class ChatRoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatRoom
        fields = '__all__'

class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = '__all__'

class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = '__all__'
        read_only_fields = ('id', 'timestamp', 'ip_address', 'user_agent')

class CustomTokenObtainPairSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        user = authenticate(request=self.context.get('request'), username=email, password=password)
        if not user:
            raise serializers.ValidationError('Invalid email or password.')
        if not user.email_verified:
            raise serializers.ValidationError('Email not verified.')
        refresh = RefreshToken.for_user(user)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        } 