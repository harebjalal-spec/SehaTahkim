from django.utils import translation


class AuditLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            lang = request.user.preferred_language
            if lang:
                translation.activate(lang)
                request.LANGUAGE_CODE = lang
        else:
            lang_cookie = request.COOKIES.get('django_language', 'en')
            translation.activate(lang_cookie)
            request.LANGUAGE_CODE = lang_cookie
        
        response = self.get_response(request)
        return response
