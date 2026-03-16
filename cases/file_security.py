import hashlib
import io
import os
import re
import tempfile
import uuid
import logging
from django.conf import settings
from django.utils.translation import gettext_lazy as _

logger = logging.getLogger('file_security')

ALLOWED_EXTENSIONS = {
    'image': {'.jpg', '.jpeg', '.png', '.webp'},
    'document': {'.pdf', '.doc', '.docx'},
}
ALL_ALLOWED_EXTENSIONS = ALLOWED_EXTENSIONS['image'] | ALLOWED_EXTENSIONS['document']

BLOCKED_EXTENSIONS = {
    '.exe', '.dll', '.bat', '.cmd', '.sh', '.js', '.ps1', '.scr',
    '.vbs', '.jar', '.com', '.pif', '.wsh', '.wsf', '.msi',
    '.bash', '.php', '.asp', '.aspx', '.jsp', '.py', '.rb',
    '.pl', '.cgi', '.docm', '.xlsm', '.pptm', '.hta', '.cpl',
}

ALLOWED_MIME_TYPES = {
    'image/jpeg', 'image/png', 'image/webp',
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
}

MAGIC_SIGNATURES = {
    'image/jpeg': [(0, b'\xff\xd8\xff')],
    'image/png': [(0, b'\x89PNG\r\n\x1a\n')],
    'image/webp': [(0, b'RIFF'), (8, b'WEBP')],
    'application/pdf': [(0, b'%PDF')],
    'application/msword': [(0, b'\xd0\xcf\x11\xe0')],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': [(0, b'PK\x03\x04')],
}

DANGEROUS_PDF_KEYWORDS = [
    b'/JavaScript', b'/JS', b'/Launch', b'/SubmitForm',
    b'/ImportData', b'/RichMedia', b'/XFA', b'/AcroForm',
    b'/OpenAction', b'/AA', b'/EmbeddedFile', b'/GoToE',
]

EXECUTABLE_SIGNATURES = {
    b'MZ': 'Windows Executable (PE/EXE/DLL)',
    b'\x7fELF': 'Linux Executable (ELF)',
}

SUSPICIOUS_PATTERNS = [
    (re.compile(rb'<script', re.IGNORECASE), 'Embedded script tag'),
    (re.compile(rb'javascript:', re.IGNORECASE), 'JavaScript URI scheme'),
    (re.compile(rb'vbscript:', re.IGNORECASE), 'VBScript URI scheme'),
    (re.compile(rb'<iframe', re.IGNORECASE), 'Embedded iframe'),
    (re.compile(rb'<object', re.IGNORECASE), 'Embedded object tag'),
    (re.compile(rb'<embed', re.IGNORECASE), 'Embedded embed tag'),
    (re.compile(rb'eval\s*\(', re.IGNORECASE), 'eval() call'),
    (re.compile(rb'document\.write', re.IGNORECASE), 'document.write call'),
    (re.compile(rb'window\.location', re.IGNORECASE), 'window.location redirect'),
    (re.compile(rb'fromCharCode', re.IGNORECASE), 'String.fromCharCode obfuscation'),
]


class FileSecurityScanner:

    @staticmethod
    def scan_file(file_content, filename, mime_type):
        results = {
            'safe': True,
            'threats': [],
            'warnings': [],
            'scan_details': {},
        }

        FileSecurityScanner._validate_extension(filename, results)
        FileSecurityScanner._validate_file_size(file_content, results)
        FileSecurityScanner._validate_mime_type(mime_type, results)
        FileSecurityScanner._validate_magic_signature(file_content, mime_type, results)

        if mime_type in ('image/jpeg', 'image/png', 'image/webp'):
            FileSecurityScanner._validate_image_integrity(file_content, mime_type, results)

        if mime_type == 'application/pdf':
            FileSecurityScanner._scan_pdf(file_content, results)

        FileSecurityScanner._check_executable_signature(file_content, results)
        FileSecurityScanner._check_double_extension(filename, results)
        FileSecurityScanner._check_null_bytes(filename, results)
        FileSecurityScanner._check_suspicious_patterns(file_content, results)
        FileSecurityScanner._check_polyglot(file_content, mime_type, results)

        FileSecurityScanner._scan_with_clamav(file_content, filename, results)

        results['scan_details']['file_size'] = len(file_content)
        results['scan_details']['sha256'] = hashlib.sha256(file_content).hexdigest()

        if results['threats']:
            results['safe'] = False
            logger.warning(
                'SECURITY: File upload BLOCKED for "%s" (mime=%s, size=%d): %s',
                filename, mime_type, len(file_content),
                '; '.join(results['threats'])
            )
        elif results['warnings']:
            logger.info(
                'SECURITY: File upload accepted with warnings for "%s": %s',
                filename, '; '.join(results['warnings'])
            )
        else:
            logger.info(
                'SECURITY: File upload passed all checks for "%s" (mime=%s, size=%d)',
                filename, mime_type, len(file_content)
            )

        return results

    @staticmethod
    def _validate_extension(filename, results):
        ext = os.path.splitext(filename.lower())[1]
        if not ext:
            results['threats'].append('File has no extension')
        elif ext in BLOCKED_EXTENSIONS:
            results['threats'].append(
                f'Blocked file extension: {ext}'
            )
        elif ext not in ALL_ALLOWED_EXTENSIONS:
            results['threats'].append(
                f'File extension not allowed: {ext}'
            )

    @staticmethod
    def _validate_file_size(content, results):
        max_size = getattr(settings, 'MAX_UPLOAD_SIZE', 10 * 1024 * 1024)
        if len(content) > max_size:
            results['threats'].append(
                f'File size {len(content)} bytes exceeds maximum {max_size} bytes'
            )

    @staticmethod
    def _validate_mime_type(mime_type, results):
        if mime_type not in ALLOWED_MIME_TYPES:
            results['threats'].append(
                f'MIME type not allowed: {mime_type}'
            )

    @staticmethod
    def _validate_magic_signature(content, mime_type, results):
        if mime_type in MAGIC_SIGNATURES:
            for offset, signature in MAGIC_SIGNATURES[mime_type]:
                end = offset + len(signature)
                if len(content) < end or content[offset:end] != signature:
                    results['threats'].append(
                        f'File header does not match declared MIME type {mime_type}'
                    )
                    return

    @staticmethod
    def _validate_image_integrity(content, mime_type, results):
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(content))
            img.verify()

            img2 = Image.open(io.BytesIO(content))
            img2.load()

            results['scan_details']['image_format'] = img.format
            results['scan_details']['image_size'] = f'{img.size[0]}x{img.size[1]}'
        except Exception as e:
            results['threats'].append(
                f'Image integrity check failed: file is not a valid image ({type(e).__name__})'
            )
            logger.warning('SECURITY: Image integrity check failed for mime=%s: %s', mime_type, e)

    @staticmethod
    def _check_executable_signature(content, results):
        for sig, desc in EXECUTABLE_SIGNATURES.items():
            if content[:len(sig)] == sig:
                results['threats'].append(
                    f'File contains executable signature: {desc}'
                )
                return

    @staticmethod
    def _check_double_extension(filename, results):
        parts = filename.lower().rsplit('.', 2)
        if len(parts) >= 3:
            hidden_ext = f'.{parts[-2]}'
            if hidden_ext in BLOCKED_EXTENSIONS:
                results['threats'].append(
                    f'Double extension attack detected: {filename}'
                )

    @staticmethod
    def _check_null_bytes(filename, results):
        if '\x00' in filename or '%00' in filename:
            results['threats'].append('Null byte injection in filename')

    @staticmethod
    def _scan_pdf(content, results):
        threat_count = 0
        found_keywords = []

        for keyword in DANGEROUS_PDF_KEYWORDS:
            count = content.count(keyword)
            if count > 0:
                kw_str = keyword.decode('ascii', errors='replace')
                found_keywords.append(kw_str)
                threat_count += count

        if found_keywords:
            results['threats'].append(
                f'PDF contains dangerous elements: {", ".join(found_keywords)}'
            )

        if b'%PDF' not in content[:1024]:
            results['threats'].append('File claims to be PDF but missing PDF header')

        stream_count = content.count(b'stream')
        if stream_count > 100:
            results['warnings'].append(
                f'PDF has unusually high number of streams ({stream_count})'
            )

        results['scan_details']['pdf_keywords_checked'] = len(DANGEROUS_PDF_KEYWORDS)
        results['scan_details']['pdf_threats_found'] = threat_count

    @staticmethod
    def _check_suspicious_patterns(content, results):
        sample = content[:65536]
        for pattern, description in SUSPICIOUS_PATTERNS:
            if pattern.search(sample):
                results['warnings'].append(f'Suspicious pattern detected: {description}')

    @staticmethod
    def _check_polyglot(content, mime_type, results):
        if mime_type == 'application/pdf':
            if content[:2] == b'MZ' or content[:4] == b'\x7fELF':
                results['threats'].append('Polyglot file: PDF combined with executable')
        if mime_type in ('image/jpeg', 'image/png', 'image/webp'):
            if b'%PDF' in content[:4096]:
                results['threats'].append('Polyglot file: Image combined with PDF')
            if content[:2] == b'MZ':
                results['threats'].append('Polyglot file: Image combined with executable')

    @staticmethod
    def _scan_with_clamav(file_content, filename, results):
        try:
            import clamd
        except ImportError:
            results['scan_details']['antivirus'] = 'clamd not installed'
            logger.debug('ClamAV Python client not installed, skipping virus scan')
            return

        scanner = None
        try:
            scanner = clamd.ClamdUnixSocket()
            scanner.ping()
        except Exception:
            try:
                scanner = clamd.ClamdNetworkSocket(host='127.0.0.1', port=3310)
                scanner.ping()
            except Exception:
                results['scan_details']['antivirus'] = 'ClamAV daemon not reachable'
                logger.info('ClamAV daemon not reachable, skipping virus scan')
                return

        try:
            scan_result = scanner.instream(io.BytesIO(file_content))
            status = scan_result.get('stream', ('OK', None))

            if status[0] == 'FOUND':
                malware_name = status[1]
                results['threats'].append(
                    f'Malware detected by ClamAV: {malware_name}'
                )
                results['scan_details']['antivirus'] = f'MALWARE: {malware_name}'
                logger.critical(
                    'SECURITY: MALWARE DETECTED in file "%s": %s',
                    filename, malware_name
                )
            elif status[0] == 'OK':
                results['scan_details']['antivirus'] = 'clean'
            else:
                results['scan_details']['antivirus'] = f'scan error: {status}'
                logger.warning('ClamAV returned unexpected status: %s', status)

        except Exception as e:
            results['scan_details']['antivirus'] = f'scan error: {str(e)}'
            logger.error('ClamAV scan error for "%s": %s', filename, e)

    @staticmethod
    def get_scan_summary(results):
        if not results['safe']:
            return _('File rejected: security threats detected.')
        if results['warnings']:
            return _('File accepted with warnings.')
        return _('File passed security scan.')


def generate_secure_filename(original_filename):
    ext = os.path.splitext(original_filename.lower())[1]
    if ext not in ALL_ALLOWED_EXTENSIONS:
        ext = ''
    return f'{uuid.uuid4().hex}{ext}'


def sanitize_filename(filename):
    filename = filename.replace('\x00', '').replace('%00', '')
    filename = re.sub(r'[^\w\s\-\.]', '_', filename)
    filename = re.sub(r'\.{2,}', '.', filename)
    filename = filename.lstrip('.')
    if os.sep in filename or '/' in filename or '\\' in filename:
        filename = os.path.basename(filename)
    if len(filename) > 200:
        name, ext = os.path.splitext(filename)
        filename = name[:195] + ext
    return filename


def secure_upload_path(instance, filename):
    secure_name = generate_secure_filename(filename)
    return f'documents/{instance.case.case_number}/{secure_name}'


def secure_thumbnail_path(instance, filename):
    secure_name = generate_secure_filename(filename)
    return f'thumbnails/{instance.case.case_number}/{secure_name}'
