import uuid
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.db.models import Avg, Count
from accounts.decorators import admin_required
from .models import SUSResponse, PerformanceMetric
from .forms import SUSForm


def sus_survey(request):
    if request.method == 'POST':
        form = SUSForm(request.POST)
        if form.is_valid():
            response = form.save(commit=False)
            response.participant_id = str(uuid.uuid4())[:8]
            response.save()
            messages.success(request, _('Thank you for completing the survey!'))
            return render(request, 'evaluation/sus_complete.html', {
                'score': response.calculate_score(),
                'participant_id': response.participant_id
            })
    else:
        form = SUSForm()
    
    return render(request, 'evaluation/sus_survey.html', {'form': form})


@admin_required
def sus_report(request):
    responses = SUSResponse.objects.all()
    
    if responses.exists():
        scores = [r.calculate_score() for r in responses]
        avg_score = sum(scores) / len(scores)
        min_score = min(scores)
        max_score = max(scores)
        
        distribution = {
            'excellent': len([s for s in scores if s >= 85]),
            'good': len([s for s in scores if 70 <= s < 85]),
            'acceptable': len([s for s in scores if 50 <= s < 70]),
            'poor': len([s for s in scores if s < 50]),
        }
    else:
        avg_score = 0
        min_score = 0
        max_score = 0
        distribution = {'excellent': 0, 'good': 0, 'acceptable': 0, 'poor': 0}
    
    return render(request, 'evaluation/sus_report.html', {
        'responses': responses,
        'avg_score': avg_score,
        'min_score': min_score,
        'max_score': max_score,
        'distribution': distribution,
        'total_responses': responses.count()
    })


@admin_required
def performance_metrics(request):
    metrics = PerformanceMetric.objects.all()
    
    upload_metrics = metrics.filter(metric_type='upload')
    retrieval_metrics = metrics.filter(metric_type='retrieval')
    analysis_metrics = metrics.filter(metric_type='ai_analysis')
    
    stats = {
        'upload': {
            'count': upload_metrics.count(),
            'avg': upload_metrics.aggregate(Avg('duration_ms'))['duration_ms__avg'] or 0,
        },
        'retrieval': {
            'count': retrieval_metrics.count(),
            'avg': retrieval_metrics.aggregate(Avg('duration_ms'))['duration_ms__avg'] or 0,
        },
        'ai_analysis': {
            'count': analysis_metrics.count(),
            'avg': analysis_metrics.aggregate(Avg('duration_ms'))['duration_ms__avg'] or 0,
        }
    }
    
    recent_metrics = metrics.order_by('-created_at')[:50]
    
    return render(request, 'evaluation/performance_metrics.html', {
        'stats': stats,
        'recent_metrics': recent_metrics
    })
