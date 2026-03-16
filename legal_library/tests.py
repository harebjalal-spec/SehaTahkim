from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from .models import LegalDocument, LegalDocumentVersion, LegalChunk, HelpfulLink


class LegalDocumentTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='TestPass123',
            role='admin',
            is_staff=True
        )

    def test_legal_document_creation(self):
        doc = LegalDocument.objects.create(
            title='Test Document',
            title_ar='مستند اختباري',
            category='guideline',
            description='Test description',
            is_enabled=True,
            created_by=self.admin
        )
        self.assertEqual(doc.title, 'Test Document')
        self.assertTrue(doc.is_enabled)


class LegalDocumentVersioningTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='TestPass123',
            role='admin',
            is_staff=True
        )
        self.doc = LegalDocument.objects.create(
            title='Versioned Document',
            category='regulation',
            is_enabled=True,
            created_by=self.admin
        )

    def test_first_version_creation(self):
        version = LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=1,
            content='Initial content',
            change_reason='Initial version',
            created_by=self.admin
        )
        self.assertEqual(version.version_number, 1)
        self.assertEqual(version.content, 'Initial content')

    def test_multiple_versions(self):
        LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=1,
            content='Version 1 content',
            created_by=self.admin
        )
        LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=2,
            content='Version 2 content',
            change_reason='Updated content',
            created_by=self.admin
        )
        
        versions = self.doc.versions.all()
        self.assertEqual(versions.count(), 2)

    def test_version_ordering(self):
        LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=1,
            content='Version 1',
            created_by=self.admin
        )
        LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=2,
            content='Version 2',
            created_by=self.admin
        )
        
        latest = self.doc.versions.first()
        self.assertEqual(latest.version_number, 2)

    def test_version_preserves_history(self):
        v1 = LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=1,
            content='Original content',
            created_by=self.admin
        )
        v2 = LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=2,
            content='Updated content',
            change_reason='Content update',
            created_by=self.admin
        )
        
        v1.refresh_from_db()
        self.assertEqual(v1.content, 'Original content')
        self.assertEqual(v2.content, 'Updated content')


class LegalChunkingTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='TestPass123',
            role='admin'
        )
        self.doc = LegalDocument.objects.create(
            title='Chunked Document',
            category='guideline',
            is_enabled=True,
            created_by=self.admin
        )
        self.version = LegalDocumentVersion.objects.create(
            document=self.doc,
            version_number=1,
            content='Long content for chunking',
            created_by=self.admin
        )

    def test_chunk_creation(self):
        chunk = LegalChunk.objects.create(
            document_version=self.version,
            chunk_id='CHUNK-001',
            content='This is chunk content',
            chunk_index=0
        )
        self.assertEqual(chunk.chunk_id, 'CHUNK-001')
        self.assertEqual(chunk.chunk_index, 0)

    def test_multiple_chunks(self):
        for i in range(5):
            LegalChunk.objects.create(
                document_version=self.version,
                chunk_id=f'CHUNK-{i:03d}',
                content=f'Content for chunk {i}',
                chunk_index=i
            )
        
        chunks = LegalChunk.objects.filter(document_version=self.version)
        self.assertEqual(chunks.count(), 5)


class HelpfulLinkTest(TestCase):
    def test_helpful_link_creation(self):
        link = HelpfulLink.objects.create(
            title='Ministry of Health',
            title_ar='وزارة الصحة',
            url='https://www.moh.gov.sa',
            description='Official MOH website',
            category='government',
            is_active=True
        )
        self.assertEqual(link.title, 'Ministry of Health')
        self.assertTrue(link.is_active)

    def test_inactive_link(self):
        link = HelpfulLink.objects.create(
            title='Old Resource',
            url='https://old.example.com',
            category='other',
            is_active=False
        )
        active_links = HelpfulLink.objects.filter(is_active=True)
        self.assertNotIn(link, active_links)


class LegalLibraryAccessControlTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='TestPass123',
            role='admin',
            is_staff=True
        )
        self.user = User.objects.create_user(
            email='user@test.com',
            password='TestPass123',
            role='user'
        )

    def test_admin_can_access_document_management(self):
        self.client.login(email='admin@test.com', password='TestPass123')
        response = self.client.get(reverse('legal_document_list'))
        self.assertEqual(response.status_code, 200)

    def test_user_can_view_helpful_links(self):
        self.client.login(email='user@test.com', password='TestPass123')
        response = self.client.get(reverse('helpful_links'))
        self.assertEqual(response.status_code, 200)
