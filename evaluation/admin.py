from django.contrib import admin
from .models import SUSResponse, PerformanceMetric


@admin.register(SUSResponse)
class SUSResponseAdmin(admin.ModelAdmin):
    list_display = ('participant_id', 'get_score', 'created_at')
    readonly_fields = ('created_at',)
    
    def get_score(self, obj):
        return obj.calculate_score()
    get_score.short_description = 'SUS Score'


@admin.register(PerformanceMetric)
class PerformanceMetricAdmin(admin.ModelAdmin):
    list_display = ('metric_type', 'duration_ms', 'user', 'created_at')
    list_filter = ('metric_type', 'created_at')
    readonly_fields = ('created_at',)
