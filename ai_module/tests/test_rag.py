import os
import json
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from django.test import TestCase, override_settings
from django.conf import settings

from accounts.models import User
from legal_library.models import (
    LegalDocument, LegalDocumentVersion, LegalChunk, Law, LawArticle,
)
from ai_module.retrieval import LegalIndexBuilder, LegalRetriever
from ai_module.services import AIService


def _reset_retriever_cache():
    LegalRetriever._index = None
    LegalRetriever._metadata = None
    LegalRetriever._vectorizer = None


class RAGTestDataMixin:
    @classmethod
    def _create_user(cls):
        return User.objects.create_user(
            email='ragtest@sehatakim.local',
            password='Test@12345',
            role='admin',
        )

    @classmethod
    def _create_chunk(cls, user, content='Medical malpractice liability rules',
                      content_ar='قواعد المسؤولية عن الأخطاء الطبية',
                      category='law', title='Health Professions Law'):
        doc = LegalDocument.objects.create(
            title=title,
            title_ar='نظام مزاولة المهن الصحية',
            category=category,
            is_enabled=True,
            current_version=1,
            created_by=user,
        )
        version = LegalDocumentVersion.objects.create(
            document=doc,
            version_number=1,
            content=content,
            content_ar=content_ar,
        )
        chunk = LegalChunk.objects.create(
            document_version=version,
            chunk_id=f'test-{doc.pk}-v1-c0',
            content=content,
            content_ar=content_ar,
            chunk_index=0,
            metadata={},
        )
        return chunk

    @classmethod
    def _create_law_article(cls, text_en='Patient has the right to compensation',
                            text_ar='للمريض الحق في التعويض',
                            article_number='42',
                            title_en='Saudi Health Law',
                            category='medical_liability'):
        law = Law.objects.create(
            title_ar='نظام المسؤولية الطبية',
            title_en=title_en,
            category=category,
            year=2023,
        )
        article = LawArticle.objects.create(
            law=law,
            article_number=article_number,
            text_ar=text_ar,
            text_en=text_en,
        )
        return article


TEMP_INDEX_DIR = tempfile.mkdtemp(prefix='rag_test_')


@override_settings(RAG_INDEX_DIR=Path(TEMP_INDEX_DIR))
class TestLegalIndexBuilder(RAGTestDataMixin, TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.index_dir = Path(TEMP_INDEX_DIR)

    def setUp(self):
        _reset_retriever_cache()
        if self.index_dir.exists():
            shutil.rmtree(self.index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.user = self._create_user()

    def tearDown(self):
        _reset_retriever_cache()
        if self.index_dir.exists():
            shutil.rmtree(self.index_dir)

    def _patch_paths(self):
        return patch.multiple(
            'ai_module.retrieval',
            INDEX_DIR=self.index_dir,
            INDEX_PATH=self.index_dir / 'legal.faiss',
            META_PATH=self.index_dir / 'legal_meta.json',
            VECTORIZER_PATH=self.index_dir / 'tfidf_vectorizer.pkl',
        )

    def test_build_index_creates_files(self):
        self._create_chunk(self.user)
        self._create_law_article()

        with self._patch_paths():
            builder = LegalIndexBuilder()
            builder.build_index()

            self.assertTrue((self.index_dir / 'legal.faiss').exists())
            self.assertTrue((self.index_dir / 'legal_meta.json').exists())
            self.assertTrue((self.index_dir / 'tfidf_vectorizer.pkl').exists())

    def test_build_index_empty_data(self):
        with self._patch_paths():
            builder = LegalIndexBuilder()
            with self.assertLogs('ai_module.retrieval', level='WARNING') as cm:
                builder.build_index()
            self.assertTrue(
                any('No texts found' in msg for msg in cm.output)
            )

    def test_index_stats_returns_counts(self):
        self._create_chunk(self.user)
        self._create_law_article()

        with self._patch_paths():
            builder = LegalIndexBuilder()
            builder.build_index()
            stats = builder.get_index_stats()

            self.assertEqual(stats['indexed_items'], 2)
            self.assertGreater(stats['index_file_size'], 0)
            self.assertGreater(stats['meta_file_size'], 0)
            self.assertGreater(stats['vectorizer_file_size'], 0)

    def test_index_is_idempotent(self):
        self._create_chunk(self.user)
        self._create_law_article()

        with self._patch_paths():
            builder = LegalIndexBuilder()
            builder.build_index()
            first_meta_size = (self.index_dir / 'legal_meta.json').stat().st_size

            builder.build_index()
            second_meta_size = (self.index_dir / 'legal_meta.json').stat().st_size

            self.assertEqual(first_meta_size, second_meta_size)


TEMP_INDEX_DIR_2 = tempfile.mkdtemp(prefix='rag_test_retriever_')


@override_settings(RAG_INDEX_DIR=Path(TEMP_INDEX_DIR_2))
class TestLegalRetriever(RAGTestDataMixin, TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.index_dir = Path(TEMP_INDEX_DIR_2)

    def setUp(self):
        _reset_retriever_cache()
        if self.index_dir.exists():
            shutil.rmtree(self.index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.user = self._create_user()

    def tearDown(self):
        _reset_retriever_cache()
        if self.index_dir.exists():
            shutil.rmtree(self.index_dir)

    def _patch_paths(self):
        return patch.multiple(
            'ai_module.retrieval',
            INDEX_DIR=self.index_dir,
            INDEX_PATH=self.index_dir / 'legal.faiss',
            META_PATH=self.index_dir / 'legal_meta.json',
            VECTORIZER_PATH=self.index_dir / 'tfidf_vectorizer.pkl',
        )

    def _build_index(self):
        builder = LegalIndexBuilder()
        builder.build_index()

    def test_search_returns_results(self):
        self._create_chunk(self.user, content='Medical malpractice liability')
        self._create_law_article(text_en='Compensation for medical errors')

        with self._patch_paths():
            self._build_index()
            _reset_retriever_cache()
            retriever = LegalRetriever()
            results = retriever.search('medical malpractice compensation')

            self.assertGreater(len(results), 0)

    def test_search_english_query(self):
        self._create_law_article(
            text_en='The physician shall exercise due care in treatment',
            text_ar='',
            article_number='10',
        )

        with self._patch_paths():
            self._build_index()
            _reset_retriever_cache()
            retriever = LegalRetriever()
            results = retriever.search('physician due care treatment')

            self.assertGreater(len(results), 0)
            found = any('physician' in r.get('content_preview', '').lower() for r in results)
            self.assertTrue(found)

    def test_search_arabic_query(self):
        self._create_law_article(
            text_en='',
            text_ar='يلتزم الطبيب بالعناية اللازمة عند العلاج',
            article_number='11',
        )

        with self._patch_paths():
            self._build_index()
            _reset_retriever_cache()
            retriever = LegalRetriever()
            results = retriever.search('الطبيب العناية العلاج')

            self.assertGreater(len(results), 0)

    def test_search_empty_index(self):
        with self._patch_paths():
            _reset_retriever_cache()
            retriever = LegalRetriever()
            results = retriever.search('medical malpractice')

            self.assertEqual(results, [])

    def test_search_result_format(self):
        self._create_chunk(self.user)
        self._create_law_article()

        expected_keys = {'ref_id', 'chunk_id', 'title', 'source', 'score', 'type', 'content_preview'}

        with self._patch_paths():
            self._build_index()
            _reset_retriever_cache()
            retriever = LegalRetriever()
            results = retriever.search('medical liability')

            self.assertGreater(len(results), 0)
            for result in results:
                self.assertTrue(
                    expected_keys.issubset(set(result.keys())),
                    f"Missing keys: {expected_keys - set(result.keys())}",
                )
                self.assertIsInstance(result['score'], float)


class TestCitationFormat(RAGTestDataMixin, TestCase):

    def setUp(self):
        _reset_retriever_cache()
        self.user = self._create_user()

    def tearDown(self):
        _reset_retriever_cache()

    def test_format_citations_structure(self):
        retriever = LegalRetriever()
        sample_results = [
            {
                'ref_id': 1,
                'chunk_id': 'test-1-v1-c0',
                'title': 'Health Law',
                'source': 'law',
                'score': 0.85,
                'type': 'chunk',
                'content_preview': 'Some legal text',
            },
            {
                'ref_id': 2,
                'chunk_id': '42',
                'title': 'Saudi Health Law',
                'source': 'medical_liability',
                'score': 0.72,
                'type': 'article',
                'content_preview': 'Article text',
            },
        ]

        citations = retriever.format_citations(sample_results)

        self.assertEqual(len(citations), 2)
        expected_keys = {'ref_id', 'chunk_id', 'title', 'source'}
        for citation in citations:
            self.assertTrue(
                expected_keys.issubset(set(citation.keys())),
                f"Missing keys: {expected_keys - set(citation.keys())}",
            )
            self.assertNotIn('score', citation)
            self.assertNotIn('content_preview', citation)

    def test_format_citations_empty(self):
        retriever = LegalRetriever()
        citations = retriever.format_citations([])
        self.assertEqual(citations, [])

    def test_citations_attached_to_analysis(self):
        mock_case = MagicMock()
        mock_case.case_number = 'TEST-001'
        mock_case.full_name = 'Test Patient'
        mock_case.claimant_role = 'patient'
        mock_case.healthcare_provider = 'Test Hospital'
        mock_case.incident_date = '2024-01-01'
        mock_case.harm_type = 'misdiagnosis'
        mock_case.get_harm_type_display.return_value = 'Misdiagnosis'
        mock_case.narrative = 'Patient was misdiagnosed with condition X'
        mock_case.chronology_summary = 'Events timeline'
        mock_case.requested_outcome = 'Compensation for damages'
        mock_case.city = 'Riyadh'
        mock_case.evidence = MagicMock()
        mock_case.evidence.count.return_value = 0
        mock_case.evidence.exists.return_value = False
        mock_case.evidence.all.return_value = []

        mock_chunks = [
            {
                'ref_id': 1,
                'chunk_id': 'c-1',
                'title': 'Health Law',
                'source': 'law',
                'score': 0.9,
                'type': 'chunk',
                'content_preview': 'Legal text about malpractice',
            },
        ]

        service = AIService()
        result = service.generate_analysis(mock_case, mock_chunks)

        self.assertIn('citations', result)
        self.assertIsInstance(result['citations'], list)
        self.assertGreater(len(result['citations']), 0)

    def test_citation_warning_when_no_sources(self):
        mock_case = MagicMock()
        mock_case.case_number = 'TEST-002'
        mock_case.full_name = 'Test Patient'
        mock_case.claimant_role = 'patient'
        mock_case.healthcare_provider = 'Test Hospital'
        mock_case.incident_date = '2024-01-01'
        mock_case.harm_type = 'surgical_error'
        mock_case.get_harm_type_display.return_value = 'Surgical Error'
        mock_case.narrative = 'Surgical complication during procedure'
        mock_case.chronology_summary = ''
        mock_case.requested_outcome = 'Compensation'
        mock_case.city = 'Jeddah'
        mock_case.evidence = MagicMock()
        mock_case.evidence.count.return_value = 0
        mock_case.evidence.exists.return_value = False
        mock_case.evidence.all.return_value = []

        service = AIService()
        result = service.generate_analysis(mock_case, [])

        self.assertIn('citation_warning', result)
        self.assertIn('citations', result)
        self.assertEqual(result['citations'], [])
