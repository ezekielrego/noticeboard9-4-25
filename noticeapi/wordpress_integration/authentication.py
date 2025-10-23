from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.contrib.auth.models import AnonymousUser
from noticeapp.models import NoticeUser
import jwt
from django.conf import settings
from datetime import datetime, timezone as dt_timezone


class NoticeAppJWTAuthentication(BaseAuthentication):
    """
    Custom authentication class for NoticeApp JWT tokens
    """
    
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        
        if not auth_header:
            return None
            
        try:
            # Extract token from "Bearer <token>" format
            token = auth_header.split(' ')[1] if auth_header.startswith('Bearer ') else auth_header
            
            # Decode JWT token
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            
            # Get user_id from payload
            user_id = payload.get('user_id')
            email = payload.get('email')
            
            if not user_id:
                raise AuthenticationFailed('Invalid token: missing user_id')
            
            # Get NoticeUser from database
            try:
                notice_user = NoticeUser.objects.get(id=user_id, email=email)
            except NoticeUser.DoesNotExist:
                raise AuthenticationFailed('User not found')
            
            # Check if token is expired
            exp = payload.get('exp')
            if exp and datetime.fromtimestamp(exp, tz=dt_timezone.utc) < datetime.now(dt_timezone.utc):
                raise AuthenticationFailed('Token expired')
            
            # Create a simple user object that Django REST Framework can work with
            class AuthenticatedNoticeUser:
                def __init__(self, notice_user):
                    self.notice_user = notice_user
                    self.id = notice_user.id
                    self.email = notice_user.email
                    self.display_name = notice_user.display_name
                    self.is_authenticated = True
                    self.is_anonymous = False
                
                def __str__(self):
                    return self.email
                
                def __repr__(self):
                    return f"<AuthenticatedNoticeUser: {self.email}>"
            
            authenticated_user = AuthenticatedNoticeUser(notice_user)
            
            return (authenticated_user, token)
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token expired')
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Invalid token')
        except Exception as e:
            raise AuthenticationFailed(f'Authentication failed: {str(e)}')
    
    def authenticate_header(self, request):
        return 'Bearer'
