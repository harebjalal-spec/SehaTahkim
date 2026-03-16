from django.urls import path
from . import views

urlpatterns = [
    path('analysis/<str:case_number>/', views.ai_analysis_view, name='ai_analysis'),
    path('analysis/<str:case_number>/generate/', views.generate_analysis, name='generate_analysis'),
    path('configuration/', views.ai_configuration, name='ai_configuration'),
]
