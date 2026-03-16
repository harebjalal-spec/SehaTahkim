from django.urls import path
from . import views

urlpatterns = [
    path('contact/submit/', views.contact_submit, name='contact_submit'),
    path('join-us/', views.join_us_page, name='join_us'),
    path('join-us/apply/<str:role>/', views.join_us_apply, name='join_us_apply'),
]
