from django.urls import path
from . import views

urlpatterns = [
    path('sus-survey/', views.sus_survey, name='sus_survey'),
    path('sus-report/', views.sus_report, name='sus_report'),
    path('performance/', views.performance_metrics, name='performance_metrics'),
]
