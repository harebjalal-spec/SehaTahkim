import os
import re
import logging
from django.conf import settings
from django.db.models import Q
from django.utils.translation import gettext as _
from legal_library.models import LegalChunk, LegalDocument

logger = logging.getLogger(__name__)

PROHIBITED_WORDS_AR = [
    'حكم', 'قرار ملزم', 'إدانة', 'نحكم', 'نقرر', 'ملزم', 'واجب النفاذ',
    'ندين', 'نلزم', 'حكمنا', 'قررنا', 'نأمر', 'أمرنا', 'فصلنا'
]

PROHIBITED_WORDS_EN = [
    'award', 'binding decision', 'convict', 'we rule', 'we decide', 
    'binding', 'enforceable', 'we order', 'hereby order', 'judgment',
    'verdict', 'we find liable', 'we condemn', 'mandatory'
]

MANDATORY_DISCLAIMER_AR = """
⚠️ إخلاء المسؤولية القانونية:
هذا تحليل قانوني استرشادي غير ملزم. لا يمثل حكماً تحكيمياً ولا رأياً قضائياً ولا يترتب عليه أثر ملزم.
القرار النهائي للمحامي أو المحكم المرخص.
"""

MANDATORY_DISCLAIMER_EN = """
⚠️ Legal Disclaimer:
This is advisory legal analysis only. It does not constitute an arbitration award, judicial opinion, or binding legal effect.
Final decisions rest with the licensed lawyer or arbitrator.
"""


class AIService:
    def __init__(self):
        self.openai_key = getattr(settings, 'OPENAI_API_KEY', '')
        self.use_llm = bool(self.openai_key)
        self.prohibited_words_ar = sorted(PROHIBITED_WORDS_AR, key=len, reverse=True)
        self.prohibited_words_en = sorted(PROHIBITED_WORDS_EN, key=len, reverse=True)
        self._retriever = None
    
    def _get_retriever(self):
        if self._retriever is None:
            try:
                from ai_module.retrieval import LegalRetriever
                self._retriever = LegalRetriever()
            except Exception as e:
                logger.warning("RAG retriever unavailable: %s", e)
        return self._retriever
    
    def filter_prohibited_words(self, text):
        if not text:
            return text, []
        
        found_prohibited = []
        filtered_text = text
        
        for word in self.prohibited_words_ar:
            if word in filtered_text:
                found_prohibited.append(word)
                filtered_text = filtered_text.replace(word, '[محذوف]')
        
        for word in self.prohibited_words_en:
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            if pattern.search(filtered_text):
                found_prohibited.append(word)
                filtered_text = pattern.sub('[REMOVED]', filtered_text)
        
        return filtered_text, found_prohibited
    
    def add_mandatory_disclaimer(self, text, language='both'):
        if language == 'ar':
            return MANDATORY_DISCLAIMER_AR + "\n\n" + text
        elif language == 'en':
            return MANDATORY_DISCLAIMER_EN + "\n\n" + text
        else:
            return MANDATORY_DISCLAIMER_AR + "\n" + MANDATORY_DISCLAIMER_EN + "\n\n" + text
    
    def validate_legal_reference(self, text, chunks_or_citations):
        has_reference = False
        if chunks_or_citations and len(chunks_or_citations) > 0:
            has_reference = True
        if 'المادة' in text or 'Article' in text.lower() or 'نظام' in text:
            has_reference = True
        return has_reference
    
    def _build_query_text(self, case):
        parts = []
        if case.harm_type:
            parts.append(case.get_harm_type_display())
        if case.narrative:
            parts.append(case.narrative[:500])
        if case.chronology_summary:
            parts.append(case.chronology_summary[:300])
        if case.healthcare_provider:
            parts.append(case.healthcare_provider)
        for evidence in case.evidence.all()[:3]:
            if evidence.extracted_text:
                parts.append(evidence.extracted_text[:300])
        return ' '.join(parts) if parts else 'medical malpractice healthcare'
    
    def retrieve_relevant_chunks(self, case, limit=10):
        retriever = self._get_retriever()
        if retriever and retriever._index is not None:
            query_text = self._build_query_text(case)
            rag_results = retriever.search(query_text, top_k=limit)
            if rag_results:
                return rag_results
        
        return self._retrieve_keyword_fallback(case, limit)
    
    def _retrieve_keyword_fallback(self, case, limit=10):
        search_terms = []
        if case.harm_type:
            search_terms.append(case.harm_type)
        if case.narrative:
            words = case.narrative.split()[:20]
            search_terms.extend(words)
        if case.chronology_summary:
            words = case.chronology_summary.split()[:10]
            search_terms.extend(words)
        
        query = Q()
        for term in set(search_terms):
            if len(term) > 3:
                query |= Q(content__icontains=term)
        
        if not query:
            query = Q(content__icontains='medical') | Q(content__icontains='malpractice')
        
        chunks = LegalChunk.objects.filter(
            query,
            document_version__document__is_enabled=True
        ).select_related('document_version__document')[:limit]
        
        results = []
        for chunk in chunks:
            doc = chunk.document_version.document
            results.append({
                'ref_id': chunk.pk,
                'chunk_id': chunk.chunk_id,
                'title': doc.title,
                'source': doc.category,
                'score': 0.0,
                'type': 'chunk',
                'content_preview': chunk.content[:300],
            })
        return results
    
    def generate_analysis(self, case, chunks_or_results):
        citations = self._build_citations(chunks_or_results)
        
        if self.use_llm:
            result = self._generate_with_llm(case, chunks_or_results)
        else:
            result = self._generate_rule_based(case, chunks_or_results)
        
        if 'dispute_summary' in result and result['dispute_summary']:
            filtered_summary, prohibited_found = self.filter_prohibited_words(result['dispute_summary'])
            result['dispute_summary'] = self.add_mandatory_disclaimer(filtered_summary)
            result['prohibited_words_filtered'] = prohibited_found
            result['has_legal_reference'] = self.validate_legal_reference(filtered_summary, citations)
        
        result['ai_disclaimer_applied'] = True
        result['analysis_type'] = 'legal_analysis_summary'
        result['citations'] = citations
        
        if not citations:
            result['citation_warning'] = _(
                'No verifiable legal sources were found for this analysis. '
                'Please consult a licensed legal professional.'
            )
        
        return result
    
    def _build_citations(self, chunks_or_results):
        if not chunks_or_results:
            return []
        
        first = chunks_or_results[0]
        if isinstance(first, dict):
            retriever = self._get_retriever()
            if retriever:
                return retriever.format_citations(chunks_or_results)
            return [
                {
                    'ref_id': r.get('ref_id', ''),
                    'chunk_id': r.get('chunk_id', ''),
                    'title': r.get('title', ''),
                    'source': r.get('source', ''),
                }
                for r in chunks_or_results
            ]
        
        citations = []
        for chunk in chunks_or_results:
            if hasattr(chunk, 'chunk_id'):
                doc = chunk.document_version.document
                citations.append({
                    'ref_id': chunk.pk,
                    'chunk_id': chunk.chunk_id,
                    'title': doc.title,
                    'source': doc.category,
                })
        return citations
    
    def _generate_rule_based(self, case, chunks_or_results):
        dispute_summary = self._create_dispute_summary(case)
        key_facts = self._extract_key_facts(case)
        evidence_checklist = self._create_evidence_checklist(case)
        clarifying_questions = self._generate_clarifying_questions(case)
        issue_classification = self._classify_issues(case)
        legal_excerpts = self._get_legal_excerpts(chunks_or_results)
        
        return {
            'dispute_summary': dispute_summary,
            'key_facts': key_facts,
            'evidence_checklist': evidence_checklist,
            'clarifying_questions': clarifying_questions,
            'issue_classification': issue_classification,
            'legal_excerpts': legal_excerpts
        }
    
    def _create_dispute_summary(self, case):
        return f"""Case {case.case_number}: {case.full_name} ({case.claimant_role}) has filed a claim against {case.healthcare_provider} regarding an incident dated {case.incident_date}. The alleged harm type is {case.get_harm_type_display()}. The claimant requests: {case.requested_outcome[:200]}..."""
    
    def _extract_key_facts(self, case):
        facts = [
            {'fact': f'Claimant: {case.full_name}', 'source': 'Case Form'},
            {'fact': f'Healthcare Provider: {case.healthcare_provider}', 'source': 'Case Form'},
            {'fact': f'Incident Date: {case.incident_date}', 'source': 'Case Form'},
            {'fact': f'Harm Type: {case.get_harm_type_display()}', 'source': 'Case Form'},
            {'fact': f'City: {case.city}', 'source': 'Case Form'},
        ]
        
        if case.chronology_summary:
            facts.append({'fact': f'Chronology: {case.chronology_summary[:200]}', 'source': 'Case Form'})
        
        return facts
    
    def _create_evidence_checklist(self, case):
        checklist = [
            {'item': 'Medical records', 'status': 'pending', 'required': True},
            {'item': 'Incident report', 'status': 'pending', 'required': True},
            {'item': 'Witness statements', 'status': 'pending', 'required': False},
            {'item': 'Expert medical opinion', 'status': 'pending', 'required': False},
            {'item': 'Financial loss documentation', 'status': 'pending', 'required': case.harm_type == 'financial'},
        ]
        
        evidence_count = case.evidence.count()
        if evidence_count > 0:
            checklist[0]['status'] = 'uploaded'
        
        return checklist
    
    def _generate_clarifying_questions(self, case):
        questions = []
        
        if not case.evidence.exists():
            questions.append('Please upload relevant medical records to support your claim.')
        
        if case.harm_type == 'misdiagnosis':
            questions.append('What was the original diagnosis and what was the correct diagnosis?')
            questions.append('How much time elapsed between the misdiagnosis and correct diagnosis?')
        
        if case.harm_type == 'surgical_error':
            questions.append('What type of surgery was performed?')
            questions.append('What was the specific surgical error?')
        
        if case.harm_type == 'medication_error':
            questions.append('What medication was prescribed vs. what should have been prescribed?')
            questions.append('What adverse effects resulted from the medication error?')
        
        questions.append('Are there any witnesses to the incident?')
        questions.append('Have you sought treatment elsewhere for the resulting harm?')
        
        return questions[:5]
    
    def _classify_issues(self, case):
        classifications = []
        
        classifications.append({
            'category': 'Procedural',
            'issue': 'Case Filing',
            'status': 'Complete'
        })
        
        if case.evidence.exists():
            classifications.append({
                'category': 'Procedural',
                'issue': 'Evidence Submission',
                'status': 'Partial'
            })
        else:
            classifications.append({
                'category': 'Procedural',
                'issue': 'Evidence Submission',
                'status': 'Pending'
            })
        
        classifications.append({
            'category': 'Substantive',
            'issue': f'Medical Malpractice - {case.get_harm_type_display()}',
            'status': 'Under Review'
        })
        
        return classifications
    
    def _get_legal_excerpts(self, chunks_or_results):
        excerpts = []
        
        if not chunks_or_results:
            return excerpts
        
        items = chunks_or_results[:5]
        first = items[0]
        
        if isinstance(first, dict):
            for r in items:
                preview = r.get('content_preview', '')
                excerpts.append({
                    'title': r.get('title', ''),
                    'chunk_id': r.get('chunk_id', ''),
                    'excerpt': preview[:300] + '...' if len(preview) > 300 else preview,
                    'source': r.get('source', ''),
                    'score': r.get('score', 0.0),
                    'type': r.get('type', 'chunk'),
                })
        else:
            for chunk in items:
                if hasattr(chunk, 'chunk_id'):
                    doc = chunk.document_version.document
                    excerpts.append({
                        'title': doc.title,
                        'chunk_id': chunk.chunk_id,
                        'excerpt': chunk.content[:300] + '...' if len(chunk.content) > 300 else chunk.content,
                        'source': doc.category,
                        'score': 0.0,
                        'type': 'chunk',
                    })
        
        return excerpts
    
    def _generate_with_llm(self, case, chunks_or_results):
        try:
            import openai
            client = openai.OpenAI(api_key=self.openai_key)
            
            context_parts = []
            if chunks_or_results:
                first = chunks_or_results[0]
                if isinstance(first, dict):
                    for r in chunks_or_results[:10]:
                        context_parts.append(
                            f"[{r.get('chunk_id', '')}] ({r.get('title', '')}): "
                            f"{r.get('content_preview', '')}"
                        )
                else:
                    for c in chunks_or_results[:10]:
                        if hasattr(c, 'chunk_id'):
                            context_parts.append(f"[{c.chunk_id}]: {c.content}")
            
            context = "\n\n".join(context_parts)
            
            prompt = f"""Analyze this medical malpractice case and provide structured analysis.
You MUST cite the legal sources provided below using their reference IDs.
Do NOT make claims without citing a source.

Case Information:
- Case Number: {case.case_number}
- Claimant: {case.full_name}
- Healthcare Provider: {case.healthcare_provider}
- Incident Date: {case.incident_date}
- Harm Type: {case.get_harm_type_display()}
- Narrative: {case.narrative[:1000]}

Legal Context (cite these sources):
{context}

Provide:
1. A brief dispute summary with citations
2. Key facts extracted
3. Evidence completeness assessment
4. Clarifying questions needed
5. Issue classification (procedural only, not judicial)
6. Relevant legal excerpts with citations

IMPORTANT: This is advisory legal analysis only. Do NOT issue awards, judgments, or binding decisions."""

            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000
            )
            
            result_text = response.choices[0].message.content
            
            return {
                'dispute_summary': result_text,
                'key_facts': self._extract_key_facts(case),
                'evidence_checklist': self._create_evidence_checklist(case),
                'clarifying_questions': self._generate_clarifying_questions(case),
                'issue_classification': self._classify_issues(case),
                'legal_excerpts': self._get_legal_excerpts(chunks_or_results)
            }
        except Exception as e:
            logger.error("LLM generation failed: %s", e)
            return self._generate_rule_based(case, chunks_or_results)
