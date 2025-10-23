from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.utils.translation import gettext_lazy as _
from .models import (
    User, Category, Tag, Business, BusinessLocation, BusinessHours, Staff, BusinessMedia, BusinessRating, StaffRating, TicketType, Ticket, MessageThread, Message, FavoriteBusiness, Notification, Subscription, Ad, AuditLog
)
from .serializers import (
    UserSerializer, CategorySerializer, TagSerializer, BusinessSerializer, BusinessLocationSerializer, BusinessHoursSerializer, StaffSerializer, BusinessMediaSerializer, BusinessRatingSerializer, StaffRatingSerializer, TicketTypeSerializer, TicketSerializer, MessageThreadSerializer, MessageSerializer, FavoriteBusinessSerializer, NotificationSerializer, SubscriptionSerializer, AdSerializer, AuditLogSerializer
)
from django.views.generic import TemplateView
from rest_framework import generics
from .serializers import UserRegistrationSerializer
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from rest_framework import mixins
from .serializers import ProductSerializer, ProductNegotiationSerializer, ChatRoomSerializer, ChatMessageSerializer
from .models import Product, ProductNegotiation, ChatRoom, ChatMessage
from rest_framework.decorators import action
from rest_framework.authtoken.models import Token
from django.contrib.auth.decorators import user_passes_test
from django.utils.decorators import method_decorator
from django.shortcuts import redirect
from .serializers import CustomTokenObtainPairSerializer
from rest_framework.exceptions import PermissionDenied
from django.utils import timezone
from .models import ProductLike
from .serializers import ProductLikeSerializer, ProductReviewSerializer, ProductReviewReplySerializer, BusinessFollowSerializer
from .models import ProductReview, ProductReviewReply, BusinessFollow

# Create your views here.

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter queryset to only show current user"""
        if self.action in ['update', 'partial_update', 'retrieve']:
            return User.objects.filter(id=self.request.user.id)
        return User.objects.all()

    def update(self, request, *args, **kwargs):
        """Handle PUT requests"""
        instance = self.get_object()
        if instance.id != request.user.id:
            return Response({'detail': 'You can only update your own profile.'}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        """Handle PATCH requests"""
        instance = self.get_object()
        if instance.id != request.user.id:
            return Response({'detail': 'You can only update your own profile.'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAuthenticated()]

class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer

class BusinessViewSet(viewsets.ModelViewSet):
    queryset = Business.objects.all()
    serializer_class = BusinessSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        owner_param = self.request.query_params.get('owner')
        if owner_param == 'me' or (owner_param and owner_param == str(self.request.user.id)):
            queryset = queryset.filter(owner=self.request.user)
        return queryset

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.owner != request.user:
            return Response({'detail': 'You do not have permission to edit this listing.'}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.owner != request.user:
            return Response({'detail': 'You do not have permission to edit this listing.'}, status=status.HTTP_403_FORBIDDEN)
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.owner != request.user:
            return Response({'detail': 'You do not have permission to delete this listing.'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)

class BusinessLocationViewSet(viewsets.ModelViewSet):
    queryset = BusinessLocation.objects.all()
    serializer_class = BusinessLocationSerializer

class BusinessHoursViewSet(viewsets.ModelViewSet):
    queryset = BusinessHours.objects.all()
    serializer_class = BusinessHoursSerializer

class StaffViewSet(viewsets.ModelViewSet):
    queryset = Staff.objects.all()
    serializer_class = StaffSerializer

class BusinessMediaViewSet(viewsets.ModelViewSet):
    queryset = BusinessMedia.objects.all()
    serializer_class = BusinessMediaSerializer

class BusinessRatingViewSet(viewsets.ModelViewSet):
    queryset = BusinessRating.objects.all()
    serializer_class = BusinessRatingSerializer

class StaffRatingViewSet(viewsets.ModelViewSet):
    queryset = StaffRating.objects.all()
    serializer_class = StaffRatingSerializer

class TicketTypeViewSet(viewsets.ModelViewSet):
    queryset = TicketType.objects.all()
    serializer_class = TicketTypeSerializer

class TicketViewSet(viewsets.ModelViewSet):
    queryset = Ticket.objects.all()
    serializer_class = TicketSerializer

class MessageThreadViewSet(viewsets.ModelViewSet):
    queryset = MessageThread.objects.all()
    serializer_class = MessageThreadSerializer

class MessageViewSet(viewsets.ModelViewSet):
    queryset = Message.objects.all()
    serializer_class = MessageSerializer

class FavoriteBusinessViewSet(viewsets.ModelViewSet):
    queryset = FavoriteBusiness.objects.all()
    serializer_class = FavoriteBusinessSerializer

class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        # Filter notifications for the current user
        if self.action in ['list', 'retrieve']:
            queryset = queryset.filter(users=user)
        
        return queryset

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            # Only allow users to update their own notifications
            return [IsAuthenticated()]
        return [IsAuthenticated()]

    def perform_update(self, serializer):
        # Ensure user can only update notifications they have access to
        notification = self.get_object()
        if self.request.user not in notification.users.all():
            raise PermissionDenied("You don't have permission to update this notification.")
        serializer.save()

    def perform_destroy(self, instance):
        # Ensure user can only delete notifications they have access to
        if self.request.user not in instance.users.all():
            raise PermissionDenied("You don't have permission to delete this notification.")
        instance.delete()

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if request.user not in notification.users.all():
            raise PermissionDenied("You don't have permission to update this notification.")
        
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        
        return Response({'status': 'Notification marked as read'})

    @action(detail=True, methods=['post'])
    def mark_unread(self, request, pk=None):
        notification = self.get_object()
        if request.user not in notification.users.all():
            raise PermissionDenied("You don't have permission to update this notification.")
        
        notification.is_read = False
        notification.read_at = None
        notification.save()
        
        return Response({'status': 'Notification marked as unread'})

class NotificationPullView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        notifications = Notification.objects.filter(users=request.user, is_active=True)
        serializer = NotificationSerializer(notifications, many=True)
        return Response(serializer.data)

class NotificationPushView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        notification_id = request.data.get('notification_id')
        notification = get_object_or_404(Notification, id=notification_id)
        notification.users.add(request.user)
        return Response({'status': 'Notification pushed to user'})

class SubscriptionViewSet(viewsets.ModelViewSet):
    queryset = Subscription.objects.all()
    serializer_class = SubscriptionSerializer

class GenerateAPITokenView(TemplateView):
    template_name = 'generate_api.html'

SUPERUSER_ERROR_MESSAGE = {
    'detail': 'Token generation is restricted. Only admin (superuser) accounts can generate API tokens. Please contact your administrator if you need access.'
}

class SuperuserOnlyObtainAuthToken(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        if not user.is_superuser:
            return Response(SUPERUSER_ERROR_MESSAGE, status=status.HTTP_403_FORBIDDEN)
        return super().post(request, *args, **kwargs)

class SuperuserOnlyTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
            user = serializer.user
        except Exception:
            user = None
        if response.status_code == 200 and user and not user.is_superuser:
            return Response(SUPERUSER_ERROR_MESSAGE, status=status.HTTP_403_FORBIDDEN)
        return response

class UserRegistrationView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        email = request.data.get('email')
        if not email:
            return Response({'detail': 'Email is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(email=email)
            if user.email_verified:
                return Response({'detail': 'Email already registered.'}, status=status.HTTP_400_BAD_REQUEST)
            # Resend code
            import random
            from django.core.mail import send_mail
            from django.conf import settings
            verification_code = str(random.randint(100000, 999999))
            user.verification_token = verification_code
            user.save()
            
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
                return Response({'detail': f'Failed to resend verification email: {e}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            return Response({'detail': 'Verification code resent to your email.'}, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return super().create(request, *args, **kwargs)

class AdViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Ad.objects.filter(is_active=True)
    serializer_class = AdSerializer
    permission_classes = []

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        business_id = self.request.query_params.get('business')
        if business_id:
            queryset = queryset.filter(business_id=business_id)
        return queryset

    def perform_create(self, serializer):
        try:
            business = serializer.validated_data.get('business')
            user = self.request.user
            
            if not business:
                raise PermissionDenied('Business is required to create a product.')
            
            # User must be owner or staff of the business
            is_owner = business.owner == user
            is_staff = business.staff_members.filter(user=user, is_active=True).exists()
            
            if not (is_owner or is_staff):
                raise PermissionDenied('You do not have permission to add products to this business.')
            
            # Log the data being saved for debugging
            print(f"Saving product with data: {serializer.validated_data}")
            
            serializer.save()
        except Exception as e:
            print(f"Error in perform_create: {e}")
            raise

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        user = request.user
        business = instance.business
        is_owner = business.owner == user
        is_staff = business.staff_members.filter(user=user, is_active=True).exists()
        if not (is_owner or is_staff):
            return Response({'detail': 'You do not have permission to edit products for this business.'}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        user = request.user
        business = instance.business
        is_owner = business.owner == user
        is_staff = business.staff_members.filter(user=user, is_active=True).exists()
        if not (is_owner or is_staff):
            return Response({'detail': 'You do not have permission to edit products for this business.'}, status=status.HTTP_403_FORBIDDEN)
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        user = request.user
        business = instance.business
        is_owner = business.owner == user
        is_staff = business.staff_members.filter(user=user, is_active=True).exists()
        if not (is_owner or is_staff):
            return Response({'detail': 'You do not have permission to delete products for this business.'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'], permission_classes=[])
    def increment_views(self, request, pk=None):
        """Increment view count for a product (no authentication required)"""
        try:
            product = self.get_object()
            product.increment_views()
            return Response({
                'success': True,
                'message': 'View count incremented',
                'views': product.views
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def comments(self, request, pk=None):
        """Add a comment/review to a product"""
        try:
            product = self.get_object()
            content = request.data.get('content')
            rating = request.data.get('rating')
            
            if not content:
                return Response({'detail': 'Content is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            if not rating or not (1 <= int(rating) <= 5):
                return Response({'detail': 'Rating must be between 1 and 5'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if user already reviewed this product
            existing_review = ProductReview.objects.filter(
                product=product, 
                user=request.user
            ).first()
            
            if existing_review:
                return Response({'detail': 'You have already reviewed this product'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Create the review
            review = ProductReview.objects.create(
                product=product,
                user=request.user,
                content=content,
                rating=int(rating)
            )
            
            serializer = ProductReviewSerializer(review)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'detail': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class PublicProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Public endpoint for listing all products without authentication"""
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = []  # No authentication required
    
    def get_queryset(self):
        queryset = super().get_queryset()
        # Include business details
        queryset = queryset.select_related('business', 'category')
        # Filter by verified products if needed
        verified_only = self.request.query_params.get('verified', 'false').lower() == 'true'
        if verified_only:
            queryset = queryset.filter(is_verified=True)
        return queryset

    @action(detail=True, methods=['post'], permission_classes=[])
    def increment_views(self, request, pk=None):
        """Increment view count for a product (no authentication required)"""
        try:
            product = self.get_object()
            product.increment_views()
            return Response({
                'success': True,
                'message': 'View count incremented',
                'views': product.views
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

class ProductNegotiationViewSet(viewsets.ModelViewSet):
    queryset = ProductNegotiation.objects.all()
    serializer_class = ProductNegotiationSerializer

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        negotiation = self.get_object()
        negotiation.status = 'accepted'
        negotiation.save()
        return Response({'status': 'Negotiation accepted'})

    @action(detail=True, methods=['post'])
    def decline(self, request, pk=None):
        negotiation = self.get_object()
        negotiation.status = 'declined'
        negotiation.save()
        return Response({'status': 'Negotiation declined'})

class ChatRoomViewSet(viewsets.ModelViewSet):
    queryset = ChatRoom.objects.all()
    serializer_class = ChatRoomSerializer

class ChatMessageViewSet(viewsets.ModelViewSet):
    queryset = ChatMessage.objects.all()
    serializer_class = ChatMessageSerializer

class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only viewset for audit logs (admin only)"""
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        """Allow filtering by user, action_type, and model_name"""
        queryset = AuditLog.objects.all()
        user_id = self.request.query_params.get('user', None)
        action_type = self.request.query_params.get('action_type', None)
        model_name = self.request.query_params.get('model_name', None)
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if action_type:
            queryset = queryset.filter(action_type=action_type)
        if model_name:
            queryset = queryset.filter(model_name=model_name)
            
        return queryset

class CustomLoginView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = CustomTokenObtainPairSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            return Response(serializer.validated_data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@method_decorator(user_passes_test(lambda u: u.is_superuser), name='dispatch')
class HomeTokenView(TemplateView):
    template_name = 'home_token.html'

    def get(self, request, *args, **kwargs):
        token, created = Token.objects.get_or_create(user=request.user)
        return render(request, self.template_name, {'token': token.key, 'user': request.user})

class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        email = request.data.get('email')
        code = request.data.get('code')
        if not email or not code:
            return Response({'detail': 'Email and code are required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        if user.email_verified:
            return Response({'detail': 'Email already verified.'}, status=status.HTTP_400_BAD_REQUEST)
        if user.verification_token == code:
            user.email_verified = True
            user.verification_token = ''
            user.save()
            return Response({'detail': 'Email verified successfully.'})
        return Response({'detail': 'Invalid verification code.'}, status=status.HTTP_400_BAD_REQUEST)

class CurrentUserProfile(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        current_password = request.data.get('current_password')
        new_password = request.data.get('new_password')
        
        if not current_password or not new_password:
            return Response({'detail': 'Current password and new password are required.'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if current password is correct
        if not request.user.check_password(current_password):
            return Response({'detail': 'Current password is incorrect.'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Set new password
        request.user.set_password(new_password)
        request.user.save()
        
        return Response({'detail': 'Password changed successfully.'})

class ProductLikeViewSet(viewsets.ModelViewSet):
    """ViewSet for managing product likes - allows both authenticated users and guests"""
    queryset = ProductLike.objects.all()
    serializer_class = ProductLikeSerializer
    
    def get_permissions(self):
        """Allow all actions for both authenticated and guest users"""
        return [AllowAny()]
    
    def create(self, request, *args, **kwargs):
        product_id = request.data.get('product')
        if not product_id:
            return Response({'detail': 'Product ID is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({'detail': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if already liked
        existing_like = None
        if request.user.is_authenticated:
            existing_like = ProductLike.objects.filter(product=product, user=request.user).first()
        else:
            # For guests, check by guest_id from request data or session
            guest_id = request.data.get('guest_id') or request.session.get('guest_id')
            ip_address = self.get_client_ip(request)
            
            if guest_id:
                existing_like = ProductLike.objects.filter(product=product, guest_id=guest_id).first()
            elif ip_address:
                existing_like = ProductLike.objects.filter(product=product, ip_address=ip_address).first()
        
        if existing_like:
            return Response({'detail': 'Product already liked'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Create new like
        like_data = {
            'product': product,
            'user': request.user if request.user.is_authenticated else None,
            'guest_id': request.data.get('guest_id') if not request.user.is_authenticated else None,
            'ip_address': self.get_client_ip(request) if not request.user.is_authenticated else None,
            'user_agent': request.META.get('HTTP_USER_AGENT', '')
        }
        
        # Generate guest_id if not exists
        if not request.user.is_authenticated and not like_data['guest_id']:
            import uuid
            guest_id = str(uuid.uuid4())
            request.session['guest_id'] = guest_id
            like_data['guest_id'] = guest_id
        
        ProductLike.objects.create(**like_data)
        
        return Response({
            'detail': 'Product liked successfully',
            'total_likes': product.total_likes + 1
        }, status=status.HTTP_201_CREATED)
    
    def destroy(self, request, *args, **kwargs):
        product_id = request.data.get('product')
        if not product_id:
            return Response({'detail': 'Product ID is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({'detail': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
        
        # Find and delete the like
        like_to_delete = None
        if request.user.is_authenticated:
            like_to_delete = ProductLike.objects.filter(product=product, user=request.user).first()
        else:
            guest_id = request.data.get('guest_id') or request.session.get('guest_id')
            ip_address = self.get_client_ip(request)
            
            if guest_id:
                like_to_delete = ProductLike.objects.filter(product=product, guest_id=guest_id).first()
            elif ip_address:
                like_to_delete = ProductLike.objects.filter(product=product, ip_address=ip_address).first()
        
        if like_to_delete:
            like_to_delete.delete()
            return Response({
                'detail': 'Product unliked successfully',
                'total_likes': product.total_likes - 1
            })
        else:
            return Response({'detail': 'Product not liked'}, status=status.HTTP_404_NOT_FOUND)
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    @action(detail=True, methods=['get'], url_path='check')
    def check_like_status(self, request, pk=None):
        """Check if a product is liked by the current user/guest"""
        try:
            product = Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return Response({'detail': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
        
        is_liked = False
        if request.user.is_authenticated:
            is_liked = ProductLike.objects.filter(product=product, user=request.user).exists()
        else:
            guest_id = request.session.get('guest_id')
            ip_address = self.get_client_ip(request)
            
            if guest_id:
                is_liked = ProductLike.objects.filter(product=product, guest_id=guest_id).exists()
            elif ip_address:
                is_liked = ProductLike.objects.filter(product=product, ip_address=ip_address).exists()
        
        return Response({
            'liked': is_liked,
            'product_id': pk
        })
    
    @action(detail=False, methods=['get'], url_path='count/(?P<product_id>[^/.]+)')
    def get_like_count(self, request, product_id=None):
        """Get the total like count for a product"""
        try:
            product = Product.objects.get(id=product_id)
            count = ProductLike.objects.filter(product=product).count()
            return Response({
                'product_id': product_id,
                'count': count
            })
        except Product.DoesNotExist:
            return Response({'detail': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['get'], url_path='user-likes')
    def get_user_likes(self, request):
        """Get all products liked by the current user"""
        if not request.user.is_authenticated:
            return Response({'detail': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)
        
        user_likes = ProductLike.objects.filter(user=request.user).values_list('product_id', flat=True)
        return Response({
            'liked_products': list(user_likes)
        })

class ProductReviewViewSet(viewsets.ModelViewSet):
    """ViewSet for managing product reviews"""
    queryset = ProductReview.objects.all()
    serializer_class = ProductReviewSerializer
    
    def get_permissions(self):
        """Allow read access without authentication, require auth for create/update/delete"""
        if self.action in ['list', 'retrieve']:
            permission_classes = []
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filter reviews by product if product_id is provided"""
        queryset = ProductReview.objects.all()
        product_id = self.request.query_params.get('product_id', None)
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset.select_related('user', 'product')
    
    def perform_create(self, serializer):
        """Set the user when creating a review"""
        serializer.save(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Create a review with validation"""
        product_id = request.data.get('product')
        if not product_id:
            return Response({'detail': 'Product ID is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if user already reviewed this product
        existing_review = ProductReview.objects.filter(
            product_id=product_id, 
            user=request.user
        ).first()
        
        if existing_review:
            return Response({'detail': 'You have already reviewed this product'}, status=status.HTTP_400_BAD_REQUEST)
        
        return super().create(request, *args, **kwargs)
    
    def update(self, request, *args, **kwargs):
        """Only allow users to update their own reviews"""
        instance = self.get_object()
        if instance.user != request.user:
            return Response({'detail': 'You can only update your own reviews'}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        """Only allow users to delete their own reviews"""
        instance = self.get_object()
        if instance.user != request.user:
            return Response({'detail': 'You can only delete your own reviews'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)


class ProductReviewReplyViewSet(viewsets.ModelViewSet):
    """ViewSet for managing replies to product reviews"""
    queryset = ProductReviewReply.objects.all()
    serializer_class = ProductReviewReplySerializer
    
    def get_permissions(self):
        """Allow read access without authentication, require auth for create/update/delete"""
        if self.action in ['list', 'retrieve']:
            permission_classes = []
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        """Filter replies by review if review_id is provided"""
        queryset = ProductReviewReply.objects.all()
        review_id = self.request.query_params.get('review_id', None)
        if review_id:
            queryset = queryset.filter(review_id=review_id)
        return queryset.select_related('user', 'review')
    
    def perform_create(self, serializer):
        """Set the user when creating a reply"""
        serializer.save(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Create a reply with validation"""
        review_id = request.data.get('review')
        if not review_id:
            return Response({'detail': 'Review ID is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if review exists
        try:
            review = ProductReview.objects.get(id=review_id)
        except ProductReview.DoesNotExist:
            return Response({'detail': 'Review not found'}, status=status.HTTP_404_NOT_FOUND)
        
        return super().create(request, *args, **kwargs)
    
    def update(self, request, *args, **kwargs):
        """Only allow users to update their own replies"""
        instance = self.get_object()
        if instance.user != request.user:
            return Response({'detail': 'You can only update your own replies'}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        """Only allow users to delete their own replies"""
        instance = self.get_object()
        if instance.user != request.user:
            return Response({'detail': 'You can only delete your own replies'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)

class BusinessFollowViewSet(viewsets.ModelViewSet):
    """ViewSet for managing business follows"""
    queryset = BusinessFollow.objects.all()
    serializer_class = BusinessFollowSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter follows by user or business"""
        queryset = BusinessFollow.objects.all()
        user_id = self.request.query_params.get('user_id', None)
        business_id = self.request.query_params.get('business_id', None)
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if business_id:
            queryset = queryset.filter(business_id=business_id)
            
        return queryset.select_related('user', 'business')
    
    def perform_create(self, serializer):
        """Set the user when creating a follow"""
        serializer.save(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Create a follow with validation"""
        business_id = request.data.get('business')
        if not business_id:
            return Response({'detail': 'Business ID is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if user already follows this business
        existing_follow = BusinessFollow.objects.filter(
            business_id=business_id, 
            user=request.user
        ).first()
        
        if existing_follow:
            return Response({'detail': 'You are already following this business'}, status=status.HTTP_400_BAD_REQUEST)
        
        return super().create(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        """Allow users to unfollow by business ID"""
        business_id = request.data.get('business')
        if business_id:
            follow = BusinessFollow.objects.filter(
                business_id=business_id, 
                user=request.user
            ).first()
            if follow:
                follow.delete()
                return Response({'detail': 'Successfully unfollowed business'})
            else:
                return Response({'detail': 'You are not following this business'}, status=status.HTTP_404_NOT_FOUND)
        
        # Fallback to normal delete
        instance = self.get_object()
        if instance.user != request.user:
            return Response({'detail': 'You can only unfollow your own follows'}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)
    
    @action(detail=False, methods=['get'], url_path='check/(?P<business_id>[^/.]+)')
    def check_follow_status(self, request, business_id=None):
        """Check if a user is following a business"""
        try:
            business = Business.objects.get(id=business_id)
        except Business.DoesNotExist:
            return Response({'detail': 'Business not found'}, status=status.HTTP_404_NOT_FOUND)
        
        is_following = BusinessFollow.objects.filter(
            business=business, 
            user=request.user
        ).exists()
        
        return Response({
            'following': is_following,
            'business_id': business_id
        })

# PayNow Payment Views
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
# Fallback for decouple if not installed
try:
	from decouple import config
except Exception:
	import os
	def config(key, default=''):
		return os.environ.get(key, default)
# Fallback for paynow if not installed
try:
	from paynow import Paynow
except Exception:
	Paynow = None
import hashlib
try:
	import qrcode
except Exception:
	qrcode = None
from io import BytesIO
from django.core.files.base import ContentFile
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
import uuid

# Initialize PayNow with fallback values
try:
	if Paynow is None:
		raise ImportError('paynow package not installed')
	paynow = Paynow(
		config('PAYNOW_ID', default=''),
		config('PAYNOW_KEY', default=''),
		config('PAYNOW_RETURN_URL', default='https://noticeboard.co.zw/api/paynow/return/'),
		config('PAYNOW_RESULT_URL', default='https://noticeboard.co.zw/api/paynow/result/')
	)
except Exception as e:
	print(f"PayNow initialization error: {e}")
	# Create a dummy paynow object for development
	paynow = None

class PayNowPaymentView(View):
    """Initiate PayNow payment for ticket purchase"""
    
    def get(self, request):
        """Handle GET requests with payment details in URL parameters"""
        try:
            # Get data from URL parameters
            product_id = request.GET.get('product_id')
            quantity = int(request.GET.get('quantity', 1))
            user_email = request.GET.get('user_email')
            user_name = request.GET.get('user_name')
            base_amount = float(request.GET.get('base_amount', 0))
            commission_amount = float(request.GET.get('commission_amount', 0))
            total_amount = float(request.GET.get('total_amount', 0))
            product_name = request.GET.get('product_name')
            return_url = request.GET.get('return_url')
            
            print(f"Payment request - Product: {product_id}, Quantity: {quantity}, Amount: {total_amount}")
            
            if not product_id:
                return JsonResponse({'error': 'Product ID is required'}, status=400)
            
            # Resolve user from email (required for creating payment)
            if not user_email:
                return JsonResponse({'error': 'User email is required'}, status=400)
            from .models import User
            user = User.objects.filter(email__iexact=user_email).first()
            if not user:
                return JsonResponse({'error': 'User not found'}, status=404)
            
            # Get product
            from .models import Product
            try:
                product = Product.objects.get(id=product_id)
            except Product.DoesNotExist:
                return JsonResponse({'error': 'Product not found'}, status=404)
            
            # Generate unique reference
            import uuid
            reference = f"TKT-{uuid.uuid4().hex[:12].upper()}"
            
            # Create payment record
            from .models import PayNowPayment
            payment = PayNowPayment.objects.create(
                user=user,
                product=product,
                quantity=quantity,
                base_amount=base_amount,
                commission_amount=commission_amount,
                total_amount=total_amount,
                reference=reference
            )
            
            print(f"Payment record created - ID: {payment.id}, Reference: {reference}")
            
            # Create PayNow payment
            try:
                # Check PayNow configuration
                if not paynow:
                    if settings.DEBUG:
                        print("PayNow not initialized - using development mode (DEBUG)")
                        # For development, redirect to return URL with success
                        redirect_url = f"{return_url}?reference={reference}&status=success&amount={total_amount}"
                        return HttpResponse(f"""
                        <html>
                        <head><title>Payment Success</title></head>
                        <body>
                            <h1>Payment Successful!</h1>
                            <p>Reference: {reference}</p>
                            <p>Amount: ${total_amount}</p>
                            <p>Product: {product_name}</p>
                            <p>Quantity: {quantity}</p>
                            <script>
                                setTimeout(function() {{
                                    window.location.href = "{redirect_url}";
                                }}, 3000);
                            </script>
                            <p>Redirecting in 3 seconds...</p>
                        </body>
                        </html>
                        """)
                    else:
                        print("PayNow not initialized - failing in production")
                        payment.status = 'failed'
                        payment.save()
                        return JsonResponse({'error': 'Payment system not initialized'}, status=500)
                
                if not config('PAYNOW_ID', default='') or not config('PAYNOW_KEY', default=''):
                    print("PayNow configuration missing")
                    payment.status = 'failed'
                    payment.save()
                    return JsonResponse({'error': 'Payment system not configured'}, status=500)
                
                paynow_payment = paynow.create_payment(
                    f"Ticket for {product_name} (x{quantity})",
                    user_email or 'customer@noticeboard.co.zw'
                )
                paynow_payment.add(f"Ticket: {product_name} x{quantity}", total_amount)
                
                print("PayNow payment object created")
                
                # Send payment to PayNow
                response = paynow.send(paynow_payment)
                
                if response.success:
                    # Update payment record with poll URL
                    payment.poll_url = response.poll_url
                    payment.save()
                    
                    print(f"PayNow redirect URL: {response.redirect_url}")
                    
                    # Redirect to PayNow
                    return HttpResponse(f"""
                    <html>
                    <head><title>Redirecting to PayNow</title></head>
                    <body>
                        <h1>Redirecting to PayNow...</h1>
                        <p>Please wait while we redirect you to complete your payment.</p>
                        <script>
                            window.location.href = "{response.redirect_url}";
                        </script>
                    </body>
                    </html>
                    """)
                else:
                    payment.status = 'failed'
                    payment.save()
                    print(f"PayNow failed: {response.error}")
                    return JsonResponse({'error': f'Payment initiation failed: {response.error}'}, status=400)
                    
            except Exception as e:
                payment.status = 'failed'
                payment.save()
                print(f"PayNow error: {e}")
                return JsonResponse({'error': f'PayNow error: {str(e)}'}, status=500)
                
        except Exception as e:
            print(f"Payment view error: {e}")
            return JsonResponse({'error': str(e)}, status=500)
    
    def post(self, request):
        try:
            # Check if user is authenticated
            if not request.user.is_authenticated:
                return JsonResponse({'error': 'Authentication required'}, status=401)
            
            # Get data from POST request
            product_id = request.POST.get('product_id')
            quantity = int(request.POST.get('quantity', 1))
            
            print(f"Payment request - User: {request.user.email}, Product: {product_id}, Quantity: {quantity}")
            
            if not product_id:
                return JsonResponse({'error': 'Product ID is required'}, status=400)
            
            # Get product
            from .models import Product
            try:
                product = Product.objects.get(id=product_id)
            except Product.DoesNotExist:
                return JsonResponse({'error': 'Product not found'}, status=404)
            
            # Get active commission
            from .models import Commission
            commission = Commission.objects.filter(is_active=True).first()
            if not commission:
                return JsonResponse({'error': 'Commission not configured'}, status=500)
            
            # Calculate amounts
            base_amount = float(product.price or 0)
            if base_amount <= 0:
                return JsonResponse({'error': 'Product price not set'}, status=400)
            
            total_base = base_amount * quantity
            commission_amount = commission.calculate_commission(total_base)
            total_amount = total_base + commission_amount
            
            print(f"Amount calculation - Base: {total_base}, Commission: {commission_amount}, Total: {total_amount}")
            
            # Generate unique reference
            import uuid
            reference = f"TKT-{uuid.uuid4().hex[:12].upper()}"
            
            # Create payment record
            from .models import PayNowPayment
            payment = PayNowPayment.objects.create(
                user=request.user,
                product=product,
                quantity=quantity,
                base_amount=total_base,
                commission_amount=commission_amount,
                total_amount=total_amount,
                reference=reference
            )
            
            print(f"Payment record created - ID: {payment.id}, Reference: {reference}")
            
            # Send initial email to user
            try:
                self.send_ticket_purchase_email(request.user, product, quantity, total_amount, reference, commission)
                print("Initial email sent successfully")
            except Exception as e:
                print(f"Failed to send initial email: {e}")
            
            # Create PayNow payment
            try:
                # Check PayNow configuration
                if not paynow:
                    if settings.DEBUG:
                        print("PayNow not initialized - using development mode (DEBUG)")
                        # For development, return a mock response
                        return JsonResponse({
                            'success': True,
                            'redirect_url': f'https://noticeboard.co.zw/api/paynow/return/?reference={reference}',
                            'reference': reference,
                            'amount': total_amount,
                            'quantity': quantity
                        })
                    else:
                        print("PayNow not initialized - failing in production")
                        payment.status = 'failed'
                        payment.save()
                        return JsonResponse({'error': 'Payment system not initialized'}, status=500)
                
                if not config('PAYNOW_ID', default='') or not config('PAYNOW_KEY', default=''):
                    print("PayNow configuration missing")
                    payment.status = 'failed'
                    payment.save()
                    return JsonResponse({'error': 'Payment system not configured'}, status=500)
                
                paynow_payment = paynow.create_payment(
                    f"Ticket for {product.name} (x{quantity})",
                    request.user.email or 'customer@noticeboard.co.zw'
                )
                paynow_payment.add(f"Ticket: {product.name} x{quantity}", total_amount)
                
                print("PayNow payment object created")
                
                # Send payment to PayNow
                response = paynow.send(paynow_payment)
                
                if response.success:
                    # Update payment record with poll URL
                    payment.poll_url = response.poll_url
                    payment.save()
                    
                    print(f"PayNow redirect URL: {response.redirect_url}")
                    
                    return JsonResponse({
                        'success': True,
                        'redirect_url': response.redirect_url,
                        'reference': reference,
                        'amount': total_amount,
                        'quantity': quantity
                    })
                else:
                    payment.status = 'failed'
                    payment.save()
                    print(f"PayNow failed: {response.error}")
                    return JsonResponse({'error': f'Payment initiation failed: {response.error}'}, status=400)
                    
            except Exception as e:
                payment.status = 'failed'
                payment.save()
                print(f"PayNow error: {e}")
                return JsonResponse({'error': f'PayNow error: {str(e)}'}, status=500)
                
        except Exception as e:
            print(f"Payment view error: {e}")
            return JsonResponse({'error': str(e)}, status=500)
    
    def send_ticket_purchase_email(self, user, product, quantity, total_amount, reference, commission):
        """Send initial email to user about ticket purchase"""
        try:
            subject = f"Thank you for your ticket purchase - {product.name}"
            
            # Get commission details
            from .models import Commission
            commission = Commission.objects.filter(is_active=True).first()
            
            context = {
                'user': user,
                'product': product,
                'quantity': quantity,
                'total_amount': total_amount,
                'reference': reference,
                'commission': commission,
                'base_amount': float(product.price or 0) * quantity
            }
            
            html_message = render_to_string('emails/ticket_purchase.html', context)
            plain_message = render_to_string('emails/ticket_purchase.txt', context)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email='noreply@noticeboard.co.zw',
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=True
            )
        except Exception as e:
            print(f"Failed to send ticket purchase email: {e}")

@method_decorator(csrf_exempt, name='dispatch')
class PayNowResultView(View):
    """Handle PayNow payment result callback"""
    
    def post(self, request):
        try:
            # Extract PayNow data
            reference = request.POST.get('reference')
            amount = request.POST.get('amount')
            paynow_reference = request.POST.get('paynowreference')
            poll_url = request.POST.get('pollurl')
            status = request.POST.get('status')
            hash_value = request.POST.get('hash')
            
            # Verify hash (implement hash verification)
            if not self.verify_hash(request.POST):
                return HttpResponse('Hash verification failed', status=400)
            
            # Get payment record
            from .models import PayNowPayment
            payment = get_object_or_404(PayNowPayment, reference=reference)
            
            # Update payment status
            payment.paynow_reference = paynow_reference
            payment.poll_url = poll_url
            payment.hash = hash_value
            
            if status == 'Paid':
                payment.status = 'paid'
                payment.paid_at = timezone.now()
                payment.save()
                
                # Create ticket purchase
                from .models import TicketPurchase
                ticket_purchase = TicketPurchase.objects.create(
                    user=payment.user,
                    product=payment.product,
                    payment=payment,
                    quantity=payment.quantity,
                    amount_paid=payment.total_amount
                )
                
                # Generate QR code
                qr_code = self.generate_qr_code(ticket_purchase.ticket_id)
                ticket_purchase.qr_code.save(
                    f'qr_{ticket_purchase.ticket_id}.png',
                    ContentFile(qr_code),
                    save=True
                )
                
                # Send success emails
                self.send_success_emails(payment, ticket_purchase)
                
            elif status in ['Cancelled', 'Failed', 'Expired']:
                payment.status = status.lower()
                payment.save()
            
            return HttpResponse('OK')
            
        except Exception as e:
            return HttpResponse(f'Error: {str(e)}', status=500)
    
    def verify_hash(self, post_data):
        """Verify PayNow hash"""
        # Implement hash verification based on PayNow documentation
        # This is a simplified version - implement proper verification
        return True
    
    def generate_qr_code(self, ticket_id):
        """Generate QR code for ticket"""
        if qrcode is None:
            raise ImportError("qrcode package not installed. Please install it to generate QR codes.")
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(f"https://noticeboard.co.zw/verify-ticket/{ticket_id}/")
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        return buffer.getvalue()
    
    def send_success_emails(self, payment, ticket_purchase):
        """Send success emails to user and business owner"""
        try:
            # Send email to user
            self.send_user_success_email(payment, ticket_purchase)
            
            # Send email to business owner
            if payment.product.business and payment.product.business.owner:
                self.send_business_owner_email(payment, ticket_purchase)
                
        except Exception as e:
            print(f"Failed to send success emails: {e}")
    
    def send_user_success_email(self, payment, ticket_purchase):
        """Send success email to user"""
        try:
            subject = f"Payment Successful! Your ticket for {payment.product.name} is ready"
            
            context = {
                'user': payment.user,
                'ticket': ticket_purchase,
                'payment': payment,
                'product': payment.product
            }
            
            html_message = render_to_string('emails/payment_success.html', context)
            plain_message = render_to_string('emails/payment_success.txt', context)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email='noreply@noticeboard.co.zw',
                recipient_list=[payment.user.email],
                html_message=html_message,
                fail_silently=True
            )
        except Exception as e:
            print(f"Failed to send user success email: {e}")
    
    def send_business_owner_email(self, payment, ticket_purchase):
        """Send notification email to business owner"""
        try:
            business_owner = payment.product.business.owner
            subject = f"New ticket sold for {payment.product.name}"
            
            context = {
                'business_owner': business_owner,
                'ticket': ticket_purchase,
                'payment': payment,
                'product': payment.product,
                'user': payment.user
            }
            
            html_message = render_to_string('emails/business_notification.html', context)
            plain_message = render_to_string('emails/business_notification.txt', context)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email='noreply@noticeboard.co.zw',
                recipient_list=[business_owner.email],
                html_message=html_message,
                fail_silently=True
            )
        except Exception as e:
            print(f"Failed to send business owner email: {e}")

class PayNowReturnView(View):
    """Handle user return from PayNow"""
    
    def get(self, request):
        reference = request.GET.get('reference')
        status = request.GET.get('status')
        
        if reference:
            from .models import PayNowPayment
            try:
                payment = PayNowPayment.objects.get(reference=reference)
                if status == 'Paid':
                    return redirect(f'/user#tickets?success=true&ticket_id={payment.ticket_purchases.first().ticket_id if payment.ticket_purchases.exists() else ""}')
                else:
                    return redirect(f'/user#tickets?error=Payment failed')
            except PayNowPayment.DoesNotExist:
                return redirect('/user#tickets?error=Payment not found')
        
        return redirect('/user#tickets')

class TicketVerificationView(View):
    """Verify ticket QR code"""
    
    def get(self, request, ticket_id):
        from .models import TicketPurchase
        
        try:
            ticket = TicketPurchase.objects.get(ticket_id=ticket_id)
            
            context = {
                'ticket': ticket,
                'is_valid': ticket.status == 'active',
                'verification_date': timezone.now()
            }
            
            return render(request, 'ticket_verification.html', context)
            
        except TicketPurchase.DoesNotExist:
            return render(request, 'ticket_verification.html', {
                'error': 'Ticket not found',
                'is_valid': False
            })

class UserTicketsView(View):
    """Get user's tickets for the tickets tab"""
    
    def get(self, request):
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required'}, status=401)
        
        from .models import TicketPurchase
        tickets = TicketPurchase.objects.filter(
            user=request.user,
            status__in=['active', 'used']
        ).select_related('product', 'payment')
        
        ticket_data = []
        for ticket in tickets:
            ticket_data.append({
                'id': ticket.id,
                'ticket_id': ticket.ticket_id,
                'product_name': ticket.product_name,
                'business_name': ticket.business_name,
                'amount_paid': str(ticket.amount_paid),
                'purchase_date': ticket.purchase_date.isoformat(),
                'status': ticket.status,
                'qr_code_url': ticket.qr_code.url if ticket.qr_code else None,
                'used_at': ticket.used_at.isoformat() if ticket.used_at else None
            })
        
        return JsonResponse({'tickets': ticket_data})
