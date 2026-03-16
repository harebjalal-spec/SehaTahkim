from django.utils.translation import get_language
from django.conf import settings


def user_role(request):
    context = {
        'is_rtl': get_language() == 'ar',
        'current_language': get_language(),
        'google_client_id': getattr(settings, 'GOOGLE_CLIENT_ID', ''),
    }
    
    if request.user.is_authenticated:
        context['user_role'] = request.user.role
        context['is_admin_user'] = request.user.is_admin
        context['is_arbitrator_user'] = request.user.is_arbitrator
        context['is_regular_user'] = request.user.is_regular_user
    
    return context
