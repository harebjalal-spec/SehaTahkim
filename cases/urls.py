from django.urls import path
from . import views
from . import scanning

urlpatterns = [
    path('', views.case_list_view, name='case_list'),
    path('create/step1/', views.case_create_step1, name='case_create_step1'),
    path('create/step2/', views.case_create_step2, name='case_create_step2'),
    path('create/step3/', views.case_create_step3, name='case_create_step3'),
    path('create/step4/', views.case_create_step4, name='case_create_step4'),
    path('success/<str:case_number>/', views.case_submission_success, name='case_submission_success'),
    path('sla-dashboard/', views.sla_dashboard, name='sla_dashboard'),
    path('admin/workflow/', views.workflow_management, name='workflow_management'),
    path('<str:case_number>/', views.case_detail_view, name='case_detail'),
    path('<str:case_number>/upload/', views.case_upload_evidence, name='case_upload_evidence'),
    path('<str:case_number>/note/', views.case_add_note, name='case_add_note'),
    path('<str:case_number>/status/', views.case_change_status, name='case_change_status'),
    path('<str:case_number>/assign/', views.case_assign, name='case_assign'),
    path('<str:case_number>/recommendation/', views.case_draft_recommendation, name='case_draft_recommendation'),
    path('<str:case_number>/scan/', scanning.document_scanner, name='document_scanner'),
    path('<str:case_number>/merge-pdf/', scanning.merge_to_pdf, name='merge_to_pdf'),
    path('<str:case_number>/sla/pause/', views.sla_pause, name='sla_pause'),
    path('<str:case_number>/sla/resume/', views.sla_resume, name='sla_resume'),
    path('<str:case_number>/sla/override/', views.sla_override, name='sla_override'),
    path('scanner/', scanning.document_scanner, name='document_scanner_standalone'),
    path('scanner/capture/', scanning.capture_image, name='capture_image'),
    path('scanner/remove/', scanning.remove_scanned_image, name='remove_scanned_image'),
    path('scanner/clear/', scanning.clear_scanned_images, name='clear_scanned_images'),
    path('scanner/merge-pdf/', scanning.merge_to_pdf, name='merge_to_pdf_no_case'),
    path('scanner/ocr/', scanning.perform_ocr, name='perform_ocr'),
]
