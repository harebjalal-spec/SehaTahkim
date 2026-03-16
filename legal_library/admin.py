from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import LegalDocument, LegalDocumentVersion, LegalChunk, HelpfulLink


@admin.register(LegalDocument)
class LegalDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'current_version', 'is_enabled', 'created_at')
    list_filter = ('category', 'is_enabled')
    search_fields = ('title', 'title_ar', 'description')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(LegalDocumentVersion)
class LegalDocumentVersionAdmin(admin.ModelAdmin):
    list_display = ('document', 'version_number', 'created_by', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('document__title', 'change_reason')
    readonly_fields = ('created_at',)


@admin.register(LegalChunk)
class LegalChunkAdmin(admin.ModelAdmin):
    list_display = ('chunk_id', 'document_version', 'chunk_index')
    search_fields = ('chunk_id', 'content')
    readonly_fields = ('chunk_id',)


@admin.register(HelpfulLink)
class HelpfulLinkAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'is_active', 'order')
    list_filter = ('category', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('title', 'title_ar', 'description')
