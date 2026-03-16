import os
import io
import hashlib
import time
import tempfile
import base64
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings
from PIL import Image
import numpy as np

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

try:
    import img2pdf
    IMG2PDF_AVAILABLE = True
except ImportError:
    IMG2PDF_AVAILABLE = False

from accounts.models import AuditLog
from accounts.views import get_client_ip
from .models import Case, Evidence


def check_google_oauth(user):
    from allauth.socialaccount.models import SocialAccount
    return SocialAccount.objects.filter(user=user, provider='google').exists()


@login_required
def document_scanner(request, case_number=None):
    case = None
    if case_number:
        case = get_object_or_404(Case, case_number=case_number)
        if not (request.user.is_admin or case.claimant == request.user):
            messages.error(request, _('You do not have permission to add documents to this case.'))
            return redirect('case_list')
    
    is_google_user = check_google_oauth(request.user)
    
    scanned_images = request.session.get('scanned_images', [])
    
    return render(request, 'cases/document_scanner.html', {
        'case': case,
        'is_google_user': is_google_user,
        'scanned_images': scanned_images,
        'ocr_available': OCR_AVAILABLE,
        'cv2_available': CV2_AVAILABLE
    })


@login_required
@require_POST
def capture_image(request):
    try:
        image_data = request.POST.get('image_data')
        if not image_data:
            return JsonResponse({'success': False, 'error': _('No image data received')})
        
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        
        image_bytes = base64.b64decode(image_data)
        
        image = Image.open(io.BytesIO(image_bytes))
        if image.mode == 'RGBA':
            image = image.convert('RGB')
        
        if CV2_AVAILABLE:
            image = process_image(image)
        
        buffer = io.BytesIO()
        image.save(buffer, format='JPEG', quality=90)
        processed_data = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        scanned_images = request.session.get('scanned_images', [])
        image_id = hashlib.md5(str(time.time()).encode()).hexdigest()[:8]
        scanned_images.append({
            'id': image_id,
            'data': processed_data,
            'timestamp': time.time()
        })
        request.session['scanned_images'] = scanned_images
        request.session.modified = True
        
        return JsonResponse({
            'success': True,
            'image_id': image_id,
            'image_count': len(scanned_images)
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


def process_image(pil_image):
    img_array = np.array(pil_image)
    
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array
    
    denoised = cv2.GaussianBlur(gray, (5, 5), 0)
    
    enhanced = cv2.convertScaleAbs(denoised, alpha=1.2, beta=10)
    
    coords = np.column_stack(np.where(enhanced < 250))
    if len(coords) > 100:
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        
        if abs(angle) > 0.5 and abs(angle) < 15:
            (h, w) = enhanced.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            enhanced = cv2.warpAffine(enhanced, M, (w, h), 
                                      flags=cv2.INTER_CUBIC,
                                      borderMode=cv2.BORDER_REPLICATE)
    
    result = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2RGB)
    return Image.fromarray(result)


@login_required
@require_POST
def remove_scanned_image(request):
    image_id = request.POST.get('image_id')
    scanned_images = request.session.get('scanned_images', [])
    scanned_images = [img for img in scanned_images if img['id'] != image_id]
    request.session['scanned_images'] = scanned_images
    request.session.modified = True
    return JsonResponse({'success': True, 'image_count': len(scanned_images)})


@login_required
@require_POST
def clear_scanned_images(request):
    request.session['scanned_images'] = []
    request.session.modified = True
    return JsonResponse({'success': True})


@login_required
@require_POST
def merge_to_pdf(request, case_number=None):
    scanned_images = request.session.get('scanned_images', [])
    
    if not scanned_images:
        return JsonResponse({'success': False, 'error': _('No images to merge')})
    
    if not IMG2PDF_AVAILABLE:
        return JsonResponse({'success': False, 'error': _('PDF creation is not available')})
    
    case = None
    if case_number:
        case = get_object_or_404(Case, case_number=case_number)
        if not (request.user.is_admin or case.claimant == request.user):
            return JsonResponse({'success': False, 'error': _('Permission denied')})
    
    try:
        start_time = time.time()
        
        image_files = []
        extracted_text = ""
        
        for img_data in scanned_images:
            img_bytes = base64.b64decode(img_data['data'])
            image = Image.open(io.BytesIO(img_bytes))
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            temp_buffer = io.BytesIO()
            image.save(temp_buffer, format='JPEG', quality=90)
            temp_buffer.seek(0)
            image_files.append(temp_buffer.getvalue())
            
            if OCR_AVAILABLE:
                try:
                    text = pytesseract.image_to_string(image, lang='eng+ara')
                    if text.strip():
                        extracted_text += text + "\n\n"
                except Exception:
                    pass
        
        pdf_bytes = img2pdf.convert(image_files)
        
        from cases.file_security import FileSecurityScanner
        scan_results = FileSecurityScanner.scan_file(pdf_bytes, 'scanned_document.pdf', 'application/pdf')
        if not scan_results['safe']:
            AuditLog.objects.create(
                user=request.user,
                action='file_upload_blocked',
                target_model='Evidence',
                target_id=0,
                details={
                    'filename': 'scanned_document.pdf',
                    'case': case_number or 'standalone',
                    'threats': scan_results['threats'],
                    'source': 'scanner',
                },
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            return JsonResponse({'success': False, 'error': str(_('File rejected: security threats detected.'))})
        
        if case:
            from django.core.files.base import ContentFile
            
            filename = f"scanned_document_{int(time.time())}.pdf"
            checksum = scan_results['scan_details']['sha256']
            
            evidence = Evidence.objects.create(
                case=case,
                original_filename=filename,
                file_type='pdf',
                file_size=len(pdf_bytes),
                mime_type='application/pdf',
                checksum=checksum,
                uploaded_by=request.user,
                extracted_text=extracted_text,
                upload_time_ms=int((time.time() - start_time) * 1000)
            )
            evidence.file.save(filename, ContentFile(pdf_bytes))
            
            AuditLog.objects.create(
                user=request.user,
                action='document_upload',
                target_model='Evidence',
                target_id=evidence.id,
                details={'filename': filename, 'case': case.case_number, 'source': 'scanner'},
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            request.session['scanned_images'] = []
            request.session.modified = True
            
            return JsonResponse({
                'success': True,
                'evidence_id': evidence.id,
                'redirect': f'/cases/{case.case_number}/'
            })
        else:
            encoded_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
            
            request.session['scanned_images'] = []
            request.session.modified = True
            
            return JsonResponse({
                'success': True,
                'pdf_data': encoded_pdf,
                'filename': f'scanned_document_{int(time.time())}.pdf'
            })
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_POST  
def perform_ocr(request):
    if not OCR_AVAILABLE:
        return JsonResponse({
            'success': False, 
            'error': _('OCR is not available. Please upload a text file instead.')
        })
    
    image_id = request.POST.get('image_id')
    scanned_images = request.session.get('scanned_images', [])
    
    target_image = None
    for img in scanned_images:
        if img['id'] == image_id:
            target_image = img
            break
    
    if not target_image:
        return JsonResponse({'success': False, 'error': _('Image not found')})
    
    try:
        img_bytes = base64.b64decode(target_image['data'])
        image = Image.open(io.BytesIO(img_bytes))
        
        text = pytesseract.image_to_string(image, lang='eng+ara')
        
        return JsonResponse({
            'success': True,
            'text': text.strip() if text.strip() else _('No text detected in image.')
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})
