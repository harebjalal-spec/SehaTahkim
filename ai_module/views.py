import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import HttpResponseForbidden, JsonResponse
from django.db.models import Q
from accounts.decorators import admin_required
from accounts.models import AuditLog
from accounts.views import get_client_ip
from cases.models import Case
from legal_library.models import LegalChunk, LegalDocument
from evaluation.models import PerformanceMetric
from .models import AIAnalysis, AIConfiguration
from .services import AIService


@login_required
def ai_analysis_view(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    user = request.user
    
    if not (user.is_admin or case.claimant == user or case.arbitrator == user):
        return HttpResponseForbidden()
    
    analyses = case.ai_analyses.all()
    latest_analysis = analyses.first() if analyses.exists() else None
    
    # Allow claimant (case owner), arbitrator, and admin to generate analysis
    can_generate = user.is_arbitrator or user.is_admin or case.claimant == user
    
    return render(request, 'ai_module/analysis.html', {
        'case': case,
        'latest_analysis': latest_analysis,
        'analyses': analyses,
        'can_generate': can_generate
    })


@login_required
def generate_analysis(request, case_number):
    case = get_object_or_404(Case, case_number=case_number)
    user = request.user
    
    # Allow claimant (case owner), arbitrator, and admin to generate analysis
    if not (user.is_admin or user.is_arbitrator or case.claimant == user):
        return HttpResponseForbidden()
    
    if request.method == 'POST':
        start_time = time.time()
        
        service = AIService()
        
        retrieval_start = time.time()
        relevant_chunks = service.retrieve_relevant_chunks(case)
        retrieval_time = int((time.time() - retrieval_start) * 1000)
        
        analysis_start = time.time()
        analysis_result = service.generate_analysis(case, relevant_chunks)
        analysis_time = int((time.time() - analysis_start) * 1000)
        
        total_time = int((time.time() - start_time) * 1000)
        
        ai_analysis = AIAnalysis.objects.create(
            case=case,
            dispute_summary=analysis_result.get('dispute_summary', ''),
            key_facts=analysis_result.get('key_facts', []),
            evidence_checklist=analysis_result.get('evidence_checklist', []),
            clarifying_questions=analysis_result.get('clarifying_questions', []),
            issue_classification=analysis_result.get('issue_classification', []),
            legal_excerpts=analysis_result.get('legal_excerpts', []),
            retrieval_time_ms=retrieval_time,
            analysis_time_ms=analysis_time,
            total_time_ms=total_time,
            created_by=user
        )
        
        for chunk in relevant_chunks:
            ai_analysis.chunks_used.add(chunk)
        
        PerformanceMetric.objects.create(
            metric_type='ai_analysis',
            duration_ms=total_time,
            details={'case': case_number, 'chunks_used': len(relevant_chunks)},
            user=user
        )
        
        AuditLog.objects.create(
            user=user,
            action='ai_analysis',
            target_model='AIAnalysis',
            target_id=ai_analysis.id,
            details={'case': case_number},
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        messages.success(request, _('AI analysis generated successfully.'))
    
    return redirect('ai_analysis', case_number=case_number)


@admin_required
def ai_configuration(request):
    configs = AIConfiguration.objects.all()
    
    if request.method == 'POST':
        key = request.POST.get('key')
        value = request.POST.get('value')
        description = request.POST.get('description', '')
        
        if key and value:
            AIConfiguration.objects.update_or_create(
                key=key,
                defaults={'value': value, 'description': description}
            )
            messages.success(request, _('Configuration saved.'))
            return redirect('ai_configuration')
    
    return render(request, 'ai_module/configuration.html', {'configs': configs})
