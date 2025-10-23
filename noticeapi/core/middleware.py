import json
from django.utils.deprecation import MiddlewareMixin
from .models import AuditLog
from django.contrib.auth.models import AnonymousUser

class AuditLogMiddleware(MiddlewareMixin):
    """Middleware to automatically log audit events"""
    
    def process_request(self, request):
        # Store request info for later use
        request.audit_info = {
            'ip_address': self.get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'method': request.method,
            'path': request.path,
        }
    
    def process_response(self, request, response):
        # Only log for authenticated users and specific actions
        if hasattr(request, 'user') and not isinstance(request.user, AnonymousUser):
            if request.method in ['POST', 'PUT', 'PATCH', 'DELETE']:
                self.log_audit_event(request, response)
        return response
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def log_audit_event(self, request, response):
        """Log the audit event"""
        try:
            # Determine action type based on HTTP method
            action_type = {
                'POST': 'create',
                'PUT': 'update',
                'PATCH': 'update',
                'DELETE': 'delete'
            }.get(request.method, 'other')
            
            # Extract model name from URL path
            path_parts = request.path.strip('/').split('/')
            model_name = None
            object_id = None
            
            # Look for API patterns like /api/businesses/123/
            if len(path_parts) >= 3 and path_parts[0] == 'api':
                model_name = path_parts[1].replace('-', '_').title()
                if len(path_parts) > 2 and path_parts[2].isdigit():
                    object_id = path_parts[2]
            
            # Prepare details
            details = {
                'method': request.method,
                'path': request.path,
                'status_code': response.status_code,
            }
            
            # Add request body for POST/PUT/PATCH (excluding sensitive data)
            if request.method in ['POST', 'PUT', 'PATCH'] and hasattr(request, 'body'):
                try:
                    body_data = json.loads(request.body.decode('utf-8'))
                    # Remove sensitive fields
                    sensitive_fields = ['password', 'token', 'secret', 'key']
                    for field in sensitive_fields:
                        if field in body_data:
                            body_data[field] = '***REDACTED***'
                    details['request_data'] = body_data
                except (json.JSONDecodeError, UnicodeDecodeError):
                    details['request_data'] = 'Non-JSON data'
            
            # Create audit log entry
            AuditLog.objects.create(
                user=request.user,
                action_type=action_type,
                model_name=model_name or 'Unknown',
                object_id=object_id or 'N/A',
                details=details,
                ip_address=request.audit_info['ip_address'],
                user_agent=request.audit_info['user_agent']
            )
            
        except Exception as e:
            # Log error but don't break the request
            print(f"Audit logging error: {e}") 