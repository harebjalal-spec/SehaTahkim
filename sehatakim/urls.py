from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from accounts.views import home_view, dashboard_view, set_language, feature_security_view, feature_ai_analysis_view, feature_bilingual_view, saudi_healthcare_view
from accounts.api_views import GoogleAuthView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('set-language/<str:lang>/', set_language, name='set_language'),
    path('i18n/', include('django.conf.urls.i18n')),
    path('api/auth/google/', GoogleAuthView.as_view(), name='google_auth_api'),
]

urlpatterns += [
    path('', home_view, name='home'),
    path('ar/', home_view, name='home_ar'),
    path('features/security/', feature_security_view, name='feature_security'),
    path('features/ai-analysis/', feature_ai_analysis_view, name='feature_ai_analysis'),
    path('features/bilingual/', feature_bilingual_view, name='feature_bilingual'),
    path('features/saudi-healthcare/', saudi_healthcare_view, name='saudi_healthcare'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('accounts/', include('accounts.urls')),
    path('cases/', include('cases.urls')),
    path('legal-library/', include('legal_library.urls')),
    path('messaging/', include('messaging.urls', namespace='messaging')),
    path('ai/', include('ai_module.urls')),
    path('evaluation/', include('evaluation.urls')),
    path('support/', include('support.urls')),
    path('allauth/', include('allauth.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
