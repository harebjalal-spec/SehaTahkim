from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.conf import settings
from django.contrib.auth import login
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from .models import User, AuditLog
import logging

logger = logging.getLogger(__name__)


class GoogleAuthView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        if not settings.GOOGLE_CLIENT_ID:
            logger.error("Google authentication attempted but GOOGLE_CLIENT_ID is not configured")
            return Response(
                {'error': 'Google authentication is not configured', 'error_ar': 'مصادقة Google غير مُعدّة'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        token = request.data.get('id_token')
        
        if not token:
            return Response(
                {'error': 'id_token is required', 'error_ar': 'رمز التعريف مطلوب'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            idinfo = id_token.verify_oauth2_token(
                token,
                google_requests.Request(),
                settings.GOOGLE_CLIENT_ID
            )
            
            email = idinfo.get('email')
            if not email:
                return Response(
                    {'error': 'Email not provided by Google', 'error_ar': 'لم يتم توفير البريد الإلكتروني من Google'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not idinfo.get('email_verified', False):
                return Response(
                    {'error': 'Email not verified by Google', 'error_ar': 'البريد الإلكتروني غير مُحقق من Google'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            name = idinfo.get('name', '')
            google_sub = idinfo.get('sub', '')
            
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'full_name': name,
                    'is_active': True,
                    'role': 'client',
                }
            )
            
            if not created and name and not user.full_name:
                user.full_name = name
                user.save(update_fields=['full_name'])
            
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            
            refresh = RefreshToken.for_user(user)
            
            AuditLog.objects.create(
                user=user,
                action='google_login',
                details={
                    'method': 'google_identity_services',
                    'google_sub': google_sub[:10] + '...' if google_sub else None,
                    'created_new_user': created,
                },
                ip_address=self.get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
            )
            
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'role': user.role,
                'email': user.email,
                'name': user.full_name,
            })
            
        except ValueError as e:
            logger.warning(f"Invalid Google token: {type(e).__name__}")
            return Response(
                {'error': 'Invalid token', 'error_ar': 'رمز غير صالح'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        except Exception as e:
            logger.error(f"Google auth error: {type(e).__name__}")
            return Response(
                {'error': 'Authentication failed', 'error_ar': 'فشل في المصادقة'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')
