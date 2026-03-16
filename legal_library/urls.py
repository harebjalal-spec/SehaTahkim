from django.urls import path
from . import views

urlpatterns = [
    path('helpful-links/', views.helpful_links_view, name='helpful_links'),
    path('documents/', views.legal_document_list, name='legal_document_list'),
    path('documents/create/', views.legal_document_create, name='legal_document_create'),
    path('documents/<int:doc_id>/edit/', views.legal_document_edit, name='legal_document_edit'),
    path('documents/<int:doc_id>/toggle/', views.legal_document_toggle, name='legal_document_toggle'),
    path('chunks/search/', views.legal_chunk_search, name='legal_chunk_search'),
    path('links/manage/', views.helpful_link_manage, name='helpful_link_manage'),
    path('links/create/', views.helpful_link_create, name='helpful_link_create'),
    path('links/<int:link_id>/edit/', views.helpful_link_edit, name='helpful_link_edit'),
    path('links/<int:link_id>/delete/', views.helpful_link_delete, name='helpful_link_delete'),
]
