from django.test import TestCase
from django.contrib.auth import get_user_model
from cases.models import Case, WorkflowState, Evidence
from cases.workflow_service import (
    WorkflowService, 
    WorkflowValidationError,
    ArbitrationAgreementRequiredError,
    AwardSignatureRequiredError,
    validate_arbitration_agreement_required,
    validate_award_can_be_issued,
    ExpertOnlyRestriction
)
from ai_module.services import AIService, PROHIBITED_WORDS_AR, PROHIBITED_WORDS_EN
from datetime import date

User = get_user_model()


class ArbitrationAgreementRequiredTest(TestCase):
    
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='testpass123',
            role='admin'
        )
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='testpass123',
            role='client'
        )
        self.arbitrator = User.objects.create_user(
            email='arbitrator@test.com',
            password='testpass123',
            role='arbitrator'
        )
        
        WorkflowState.objects.get_or_create(name='arb_draft', defaults={'name_ar': 'مسودة', 'order': 1})
        WorkflowState.objects.get_or_create(name='arb_agreement', defaults={'name_ar': 'اتفاق', 'order': 2})
        WorkflowState.objects.get_or_create(name='arb_arbitrability', defaults={'name_ar': 'قابلية', 'order': 3})
    
    def create_arbitration_case(self, with_agreement=False):
        draft_state = WorkflowState.objects.get(name='arb_draft')
        case = Case.objects.create(
            claimant=self.client_user,
            case_type='arbitration',
            status=draft_state,
            full_name='Test Client',
            national_id='1234567890',
            mobile='0501234567',
            email='client@test.com',
            city='Riyadh',
            claimant_role='patient',
            healthcare_provider='Test Hospital',
            incident_date=date.today(),
            harm_type='surgical_error',
            chronology_summary='Test chronology',
            requested_outcome='Compensation',
            narrative='Test narrative',
            arbitration_agreement_uploaded=with_agreement
        )
        return case
    
    def test_arbitration_cannot_proceed_without_agreement(self):
        case = self.create_arbitration_case(with_agreement=False)
        
        is_valid = validate_arbitration_agreement_required(case)
        self.assertFalse(is_valid)
    
    def test_arbitration_can_proceed_with_agreement(self):
        case = self.create_arbitration_case(with_agreement=True)
        
        evidence = Evidence.objects.create(
            case=case,
            file='test.pdf',
            original_filename='agreement.pdf',
            file_type='pdf',
            file_size=1000,
            mime_type='application/pdf',
            checksum='abc123',
            uploaded_by=self.client_user
        )
        case.arbitration_agreement_file = evidence
        case.save()
        
        is_valid = validate_arbitration_agreement_required(case)
        self.assertTrue(is_valid)
    
    def test_transition_blocked_without_agreement(self):
        case = self.create_arbitration_case(with_agreement=False)
        case.status = WorkflowState.objects.get(name='arb_agreement')
        case.save()
        
        with self.assertRaises(ArbitrationAgreementRequiredError):
            WorkflowService.validate_transition(case, 'arb_arbitrability', self.admin)


class AIAwardGenerationBlockedTest(TestCase):
    
    def setUp(self):
        self.ai_service = AIService()
    
    def test_prohibited_words_arabic_filtered(self):
        test_text = "نحكم بأن المدعى عليه ملزم بدفع التعويض"
        filtered_text, found_words = self.ai_service.filter_prohibited_words(test_text)
        
        self.assertIn('نحكم', found_words)
        self.assertIn('ملزم', found_words)
        self.assertNotIn('نحكم', filtered_text)
        self.assertNotIn('ملزم', filtered_text)
        self.assertIn('[محذوف]', filtered_text)
    
    def test_prohibited_words_english_filtered(self):
        test_text = "We rule that the defendant is liable. This is a binding decision."
        filtered_text, found_words = self.ai_service.filter_prohibited_words(test_text)
        
        self.assertTrue(any('we rule' in w.lower() for w in found_words))
        self.assertTrue(any('binding' in w.lower() for w in found_words))
        self.assertIn('[REMOVED]', filtered_text)
    
    def test_mandatory_disclaimer_added(self):
        test_text = "Legal analysis of the case"
        result = self.ai_service.add_mandatory_disclaimer(test_text)
        
        self.assertIn('إخلاء المسؤولية', result)
        self.assertIn('Legal Disclaimer', result)
        self.assertIn('غير ملزم', result)
        self.assertIn('advisory', result.lower())
    
    def test_ai_cannot_generate_award_text(self):
        from ai_module.models import AIAnalysis
        
        analysis_types = [at[0] for at in AIAnalysis.ANALYSIS_TYPE_CHOICES]
        
        self.assertNotIn('generate_award', analysis_types)
        self.assertNotIn('award_text', analysis_types)


class AwardSignatureRequiredTest(TestCase):
    
    def setUp(self):
        self.arbitrator = User.objects.create_user(
            email='arbitrator@test.com',
            password='testpass123',
            role='arbitrator'
        )
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='testpass123',
            role='client'
        )
        
        WorkflowState.objects.get_or_create(name='arb_award_draft', defaults={'name_ar': 'صياغة الحكم', 'order': 1})
        WorkflowState.objects.get_or_create(name='arb_award_signature', defaults={'name_ar': 'توقيع الحكم', 'order': 2})
        WorkflowState.objects.get_or_create(name='arb_court_deposit', defaults={'name_ar': 'إيداع المحكمة', 'order': 3})
    
    def _create_agreement_evidence(self, case):
        evidence = Evidence.objects.create(
            case=case,
            file='agreement.pdf',
            original_filename='agreement.pdf',
            file_type='pdf',
            file_size=1000,
            mime_type='application/pdf',
            checksum='abc123',
            uploaded_by=self.client_user
        )
        case.arbitration_agreement_file = evidence
        case.save()
        return evidence

    def create_case_at_award_stage(self, signed=False):
        award_sig_state = WorkflowState.objects.get(name='arb_award_signature')
        court_deposit_state = WorkflowState.objects.get(name='arb_court_deposit')
        from cases.models import WorkflowTransition
        WorkflowTransition.objects.get_or_create(
            from_state=award_sig_state,
            to_state=court_deposit_state,
            defaults={'allowed_roles': ['arbitrator', 'admin']}
        )
        case = Case.objects.create(
            claimant=self.client_user,
            case_type='arbitration',
            status=award_sig_state,
            full_name='Test Client',
            national_id='1234567890',
            mobile='0501234567',
            email='client@test.com',
            city='Riyadh',
            claimant_role='patient',
            healthcare_provider='Test Hospital',
            incident_date=date.today(),
            harm_type='surgical_error',
            chronology_summary='Test chronology',
            requested_outcome='Compensation',
            narrative='Test narrative',
            arbitration_agreement_uploaded=True,
            arbitrability_confirmed=True,
            arbitrator_acceptance_signed=True,
            conflict_disclosure_signed=True,
            award_text_ar='نص الحكم التحكيمي',
            award_signed_by_arbitrator=signed
        )
        self._create_agreement_evidence(case)
        return case
    
    def test_cannot_proceed_without_award_signature(self):
        case = self.create_case_at_award_stage(signed=False)
        
        with self.assertRaises(AwardSignatureRequiredError):
            WorkflowService.validate_transition(case, 'arb_court_deposit', self.arbitrator)
    
    def test_can_proceed_with_award_signature(self):
        case = self.create_case_at_award_stage(signed=True)
        
        is_valid, error = WorkflowService.validate_transition(case, 'arb_court_deposit', self.arbitrator)
        self.assertTrue(is_valid)


class ExpertOnlyMedicalReportTest(TestCase):
    
    def setUp(self):
        self.expert = User.objects.create_user(
            email='expert@test.com',
            password='testpass123',
            role='expert'
        )
        self.lawyer = User.objects.create_user(
            email='lawyer@test.com',
            password='testpass123',
            role='lawyer'
        )
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='testpass123',
            role='client'
        )
        
        WorkflowState.objects.get_or_create(name='arb_expert_appoint', defaults={'name_ar': 'تعيين خبير', 'order': 1})
        WorkflowState.objects.get_or_create(name='arb_expert_report', defaults={'name_ar': 'تقرير خبير', 'order': 2})
    
    def create_arbitration_case(self):
        state = WorkflowState.objects.get(name='arb_expert_appoint')
        report_state = WorkflowState.objects.get(name='arb_expert_report')
        from cases.models import WorkflowTransition
        WorkflowTransition.objects.get_or_create(
            from_state=state,
            to_state=report_state,
            defaults={'allowed_roles': ['expert', 'arbitrator', 'admin']}
        )
        case = Case.objects.create(
            claimant=self.client_user,
            case_type='arbitration',
            status=state,
            full_name='Test Client',
            national_id='1234567890',
            mobile='0501234567',
            email='client@test.com',
            city='Riyadh',
            claimant_role='patient',
            healthcare_provider='Test Hospital',
            incident_date=date.today(),
            harm_type='surgical_error',
            chronology_summary='Test chronology',
            requested_outcome='Compensation',
            narrative='Test narrative',
            arbitration_agreement_uploaded=True
        )
        evidence = Evidence.objects.create(
            case=case,
            file='agreement.pdf',
            original_filename='agreement.pdf',
            file_type='pdf',
            file_size=1000,
            mime_type='application/pdf',
            checksum='abc123',
            uploaded_by=self.client_user
        )
        case.arbitration_agreement_file = evidence
        case.save()
        return case
    
    def test_only_expert_can_upload_medical_report(self):
        case = self.create_arbitration_case()
        
        is_valid, _ = ExpertOnlyRestriction.validate_expert_report_upload(self.expert, case)
        self.assertTrue(is_valid)
        
        is_valid, error = ExpertOnlyRestriction.validate_expert_report_upload(self.lawyer, case)
        self.assertFalse(is_valid)
        self.assertIn('expert', error.lower())
    
    def test_lawyer_cannot_transition_to_expert_report_state(self):
        case = self.create_arbitration_case()
        
        is_valid, error = WorkflowService.validate_transition(case, 'arb_expert_report', self.lawyer)
        self.assertFalse(is_valid)
    
    def test_expert_can_transition_to_expert_report_state(self):
        case = self.create_arbitration_case()
        
        is_valid, _ = WorkflowService.validate_transition(case, 'arb_expert_report', self.expert)
        self.assertTrue(is_valid)


class WorkflowPathSeparationTest(TestCase):
    
    def setUp(self):
        self.client_user = User.objects.create_user(
            email='client@test.com',
            password='testpass123',
            role='client'
        )
        
        WorkflowState.objects.get_or_create(name='con_draft', defaults={'name_ar': 'مسودة استشارة', 'order': 1})
        WorkflowState.objects.get_or_create(name='arb_draft', defaults={'name_ar': 'مسودة تحكيم', 'order': 101})
    
    def test_consultation_and_arbitration_paths_separate(self):
        self.assertNotEqual(
            WorkflowService.CONSULTATION_STATES,
            WorkflowService.ARBITRATION_STATES
        )
        
        consultation_set = set(WorkflowService.CONSULTATION_STATES)
        arbitration_set = set(WorkflowService.ARBITRATION_STATES)
        
        intersection = consultation_set.intersection(arbitration_set)
        self.assertEqual(len(intersection), 0)
    
    def test_initial_states_correct(self):
        con_state = WorkflowService.get_initial_state('consultation')
        arb_state = WorkflowService.get_initial_state('arbitration')
        
        if con_state:
            self.assertEqual(con_state.name, 'con_draft')
        
        if arb_state:
            self.assertEqual(arb_state.name, 'arb_draft')
