from django.contrib import admin
from .models import AIAnalysis, AIConfiguration


@admin.register(AIAnalysis)
class AIAnalysisAdmin(admin.ModelAdmin):
    list_display = ('case', 'created_by', 'total_time_ms', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('case__case_number',)
    readonly_fields = ('created_at',)


@admin.register(AIConfiguration)
class AIConfigurationAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'updated_at')
    search_fields = ('key', 'description')
