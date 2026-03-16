import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse
from django.db.models import Q
from accounts.decorators import admin_required
from accounts.models import AuditLog
from accounts.views import get_client_ip
from .models import LegalDocument, LegalDocumentVersion, LegalChunk, HelpfulLink
from .forms import LegalDocumentForm, LegalDocumentVersionForm, HelpfulLinkForm


def helpful_links_view(request):
    from django.utils.translation import get_language
    links = HelpfulLink.objects.filter(is_active=True)
    categories = {}
    for link in links:
        cat = link.get_category_display()
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(link)
    is_rtl = get_language() == 'ar'
    return render(request, 'legal_library/helpful_links.html', {'categories': categories, 'is_rtl': is_rtl})


@login_required
def legal_document_list(request):
    if request.user.role not in ('admin', 'system_admin', 'lawyer', 'arbitrator'):
        messages.error(request, _('You do not have permission to access this page.'))
        return redirect('dashboard')
    documents = LegalDocument.objects.all()
    search = request.GET.get('search', '')
    if search:
        documents = documents.filter(
            Q(title__icontains=search) |
            Q(title_ar__icontains=search) |
            Q(description__icontains=search)
        )
    return render(request, 'legal_library/document_list.html', {'documents': documents, 'search': search})


@admin_required
def legal_document_create(request):
    if request.method == 'POST':
        form = LegalDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.created_by = request.user
            doc.save()
            
            content = form.cleaned_data.get('content', '')
            uploaded_file = request.FILES.get('file')
            if uploaded_file:
                import magic as magic_lib
                from cases.file_security import FileSecurityScanner, sanitize_filename
                file_content = uploaded_file.read()
                mime = magic_lib.Magic(mime=True)
                file_type = mime.from_buffer(file_content)
                uploaded_file.seek(0)
                scan_results = FileSecurityScanner.scan_file(file_content, uploaded_file.name, file_type)
                if not scan_results['safe']:
                    messages.error(request, _('File rejected: security threats detected.'))
                    return render(request, 'legal_library/document_form.html', {'form': form, 'is_create': True})
                uploaded_file.name = sanitize_filename(uploaded_file.name)
            version = LegalDocumentVersion.objects.create(
                document=doc,
                version_number=1,
                content=content,
                content_ar=form.cleaned_data.get('content_ar', ''),
                file=uploaded_file,
                created_by=request.user
            )
            
            create_chunks(version, content)
            
            AuditLog.objects.create(
                user=request.user,
                action='legal_doc_create',
                target_model='LegalDocument',
                target_id=doc.id,
                details={'title': doc.title},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            messages.success(request, _('Legal document created successfully.'))
            return redirect('legal_document_list')
    else:
        form = LegalDocumentForm()
    
    return render(request, 'legal_library/document_form.html', {'form': form, 'is_create': True})


@admin_required
def legal_document_edit(request, doc_id):
    doc = get_object_or_404(LegalDocument, id=doc_id)
    latest_version = doc.versions.first()
    
    if request.method == 'POST':
        form = LegalDocumentForm(request.POST, request.FILES, instance=doc)
        if form.is_valid():
            doc = form.save()
            
            content = form.cleaned_data.get('content', '')
            change_reason = request.POST.get('change_reason', '')
            
            if latest_version and content != latest_version.content:
                doc.current_version += 1
                doc.save()
                
                uploaded_file = request.FILES.get('file')
                if uploaded_file:
                    import magic as magic_lib
                    from cases.file_security import FileSecurityScanner, sanitize_filename
                    file_content = uploaded_file.read()
                    mime = magic_lib.Magic(mime=True)
                    file_type = mime.from_buffer(file_content)
                    uploaded_file.seek(0)
                    scan_results = FileSecurityScanner.scan_file(file_content, uploaded_file.name, file_type)
                    if not scan_results['safe']:
                        messages.error(request, _('File rejected: security threats detected.'))
                        return render(request, 'legal_library/document_form.html', {'form': form, 'document': doc})
                    uploaded_file.name = sanitize_filename(uploaded_file.name)
                new_version = LegalDocumentVersion.objects.create(
                    document=doc,
                    version_number=doc.current_version,
                    content=content,
                    content_ar=form.cleaned_data.get('content_ar', ''),
                    file=uploaded_file,
                    change_reason=change_reason,
                    created_by=request.user
                )
                
                create_chunks(new_version, content)
                
                AuditLog.objects.create(
                    user=request.user,
                    action='legal_doc_version',
                    target_model='LegalDocument',
                    target_id=doc.id,
                    details={'title': doc.title, 'version': doc.current_version},
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            else:
                AuditLog.objects.create(
                    user=request.user,
                    action='legal_doc_edit',
                    target_model='LegalDocument',
                    target_id=doc.id,
                    details={'title': doc.title},
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')
                )
            
            messages.success(request, _('Legal document updated successfully.'))
            return redirect('legal_document_list')
    else:
        initial = {}
        if latest_version:
            initial = {'content': latest_version.content, 'content_ar': latest_version.content_ar}
        form = LegalDocumentForm(instance=doc, initial=initial)
    
    return render(request, 'legal_library/document_form.html', {
        'form': form,
        'document': doc,
        'is_create': False,
        'versions': doc.versions.all()
    })


@admin_required
def legal_document_toggle(request, doc_id):
    doc = get_object_or_404(LegalDocument, id=doc_id)
    doc.is_enabled = not doc.is_enabled
    doc.save()
    messages.success(request, _('Document status updated.'))
    return redirect('legal_document_list')


@admin_required
def legal_chunk_search(request):
    query = request.GET.get('q', '')
    chunks = []
    if query:
        chunks = LegalChunk.objects.filter(
            Q(content__icontains=query) | Q(content_ar__icontains=query),
            document_version__document__is_enabled=True
        ).select_related('document_version__document')[:50]
    
    return render(request, 'legal_library/chunk_search.html', {'chunks': chunks, 'query': query})


@admin_required
def helpful_link_manage(request):
    links = HelpfulLink.objects.all()
    return render(request, 'legal_library/helpful_link_manage.html', {'links': links})


@admin_required
def helpful_link_create(request):
    if request.method == 'POST':
        form = HelpfulLinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)
            link.created_by = request.user
            link.save()
            messages.success(request, _('Helpful link created successfully.'))
            return redirect('helpful_link_manage')
    else:
        form = HelpfulLinkForm()
    
    return render(request, 'legal_library/helpful_link_form.html', {'form': form})


@admin_required
def helpful_link_edit(request, link_id):
    link = get_object_or_404(HelpfulLink, id=link_id)
    
    if request.method == 'POST':
        form = HelpfulLinkForm(request.POST, instance=link)
        if form.is_valid():
            form.save()
            messages.success(request, _('Helpful link updated successfully.'))
            return redirect('helpful_link_manage')
    else:
        form = HelpfulLinkForm(instance=link)
    
    return render(request, 'legal_library/helpful_link_form.html', {'form': form, 'link': link})


@admin_required
def helpful_link_delete(request, link_id):
    link = get_object_or_404(HelpfulLink, id=link_id)
    link.delete()
    messages.success(request, _('Helpful link deleted.'))
    return redirect('helpful_link_manage')


def create_chunks(version, content, chunk_size=500):
    LegalChunk.objects.filter(document_version=version).delete()
    
    paragraphs = content.split('\n\n')
    chunks = []
    current_chunk = ""
    chunk_index = 0
    
    for para in paragraphs:
        if len(current_chunk) + len(para) < chunk_size:
            current_chunk += para + "\n\n"
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = para + "\n\n"
    
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    for i, chunk_text in enumerate(chunks):
        LegalChunk.objects.create(
            document_version=version,
            content=chunk_text,
            chunk_index=i,
            metadata={'source': version.document.title}
        )
