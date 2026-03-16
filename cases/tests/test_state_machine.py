from django.test import TestCase
from django.contrib.auth import get_user_model
from datetime import date

from cases.models import Case, WorkflowState, WorkflowTransition, Evidence, CaseStatusHistory
from cases.workflow_service import (
    WorkflowService,
    ArbitrationAgreementRequiredError,
    AwardSignatureRequiredError,
)
from accounts.models import AuditLog

User = get_user_model()

CONSULTATION_STATES = [
    ('con_draft', 'مسودة استشارة', 1),
    ('con_submitted', 'مقدمة', 2),
    ('con_documents', 'مستندات', 3),
    ('con_ai_analysis', 'تحليل ذكاء اصطناعي', 4),
    ('con_lawyer_review', 'مراجعة محامي', 5),
    ('con_opinion_ready', 'الرأي جاهز', 6),
    ('con_delivered', 'تم التسليم', 7),
    ('con_closed', 'مغلقة', 8),
]

ARBITRATION_STATES = [
    ('arb_draft', 'مسودة تحكيم', 101),
    ('arb_agreement', 'اتفاق التحكيم', 102),
    ('arb_arbitrability', 'قابلية التحكيم', 103),
    ('arb_arbitrator_appoint', 'تعيين المحكم', 104),
    ('arb_arbitrator_accept', 'قبول المحكم', 105),
    ('arb_conflict_disclosure', 'إفصاح تعارض', 106),
    ('arb_file_build', 'بناء الملف', 107),
    ('arb_procedural_order', 'أمر إجرائي', 108),
    ('arb_submissions', 'المذكرات', 109),
    ('arb_expert_appoint', 'تعيين خبير', 110),
    ('arb_expert_report', 'تقرير خبير', 111),
    ('arb_hearing_schedule', 'جدولة جلسة', 112),
    ('arb_hearing', 'جلسة استماع', 113),
    ('arb_closing_submissions', 'مذكرات ختامية', 114),
    ('arb_deliberation', 'مداولة', 115),
    ('arb_award_draft', 'صياغة الحكم', 116),
    ('arb_award_signature', 'توقيع الحكم', 117),
    ('arb_court_deposit', 'إيداع المحكمة', 118),
    ('arb_closed', 'مغلقة', 119),
]

CONSULTATION_TRANSITIONS = [
    ('con_draft', 'con_submitted', ['client', 'admin']),
    ('con_submitted', 'con_documents', ['admin', 'arbitrator']),
    ('con_documents', 'con_ai_analysis', ['lawyer', 'admin']),
    ('con_ai_analysis', 'con_lawyer_review', ['lawyer', 'admin']),
    ('con_lawyer_review', 'con_opinion_ready', ['lawyer', 'admin']),
    ('con_opinion_ready', 'con_delivered', ['arbitrator', 'admin']),
    ('con_delivered', 'con_closed', ['admin']),
]

ARBITRATION_TRANSITIONS = [
    ('arb_draft', 'arb_agreement', ['client', 'admin']),
    ('arb_agreement', 'arb_arbitrability', ['arbitrator', 'admin']),
    ('arb_arbitrability', 'arb_arbitrator_appoint', ['admin']),
    ('arb_arbitrator_appoint', 'arb_arbitrator_accept', ['arbitrator', 'admin']),
    ('arb_arbitrator_accept', 'arb_conflict_disclosure', ['arbitrator', 'admin']),
    ('arb_conflict_disclosure', 'arb_file_build', ['arbitrator', 'admin']),
    ('arb_file_build', 'arb_procedural_order', ['arbitrator', 'lawyer', 'admin']),
    ('arb_procedural_order', 'arb_submissions', ['arbitrator', 'admin']),
    ('arb_submissions', 'arb_expert_appoint', ['arbitrator', 'admin']),
    ('arb_expert_appoint', 'arb_expert_report', ['expert', 'admin']),
    ('arb_expert_report', 'arb_hearing_schedule', ['arbitrator', 'admin']),
    ('arb_hearing_schedule', 'arb_hearing', ['arbitrator', 'admin']),
    ('arb_hearing', 'arb_closing_submissions', ['arbitrator', 'admin']),
    ('arb_closing_submissions', 'arb_deliberation', ['arbitrator', 'admin']),
    ('arb_deliberation', 'arb_award_draft', ['arbitrator', 'admin']),
    ('arb_award_draft', 'arb_award_signature', ['arbitrator', 'admin']),
    ('arb_award_signature', 'arb_court_deposit', ['arbitrator', 'admin']),
    ('arb_court_deposit', 'arb_closed', ['admin']),
]


def _create_all_states():
    states = {}
    for name, name_ar, order in CONSULTATION_STATES + ARBITRATION_STATES:
        state, _ = WorkflowState.objects.get_or_create(
            name=name, defaults={'name_ar': name_ar, 'order': order}
        )
        states[name] = state
    return states


def _create_all_transitions(states):
    for from_name, to_name, roles in CONSULTATION_TRANSITIONS + ARBITRATION_TRANSITIONS:
        WorkflowTransition.objects.get_or_create(
            from_state=states[from_name],
            to_state=states[to_name],
            defaults={'allowed_roles': roles},
        )


class _WorkflowTestMixin:

    @classmethod
    def _setup_workflow_class(cls):
        cls.states = _create_all_states()
        _create_all_transitions(cls.states)

        cls.client_user = User.objects.create_user(
            email='client@test.com', password='testpass123', role='client'
        )
        cls.lawyer = User.objects.create_user(
            email='lawyer@test.com', password='testpass123', role='lawyer'
        )
        cls.arbitrator = User.objects.create_user(
            email='arbitrator@test.com', password='testpass123', role='arbitrator'
        )
        cls.expert = User.objects.create_user(
            email='expert@test.com', password='testpass123', role='expert'
        )
        cls.admin = User.objects.create_user(
            email='admin@test.com', password='testpass123', role='admin'
        )

    def _user_for_role(self, role):
        return {
            'client': self.client_user,
            'lawyer': self.lawyer,
            'arbitrator': self.arbitrator,
            'expert': self.expert,
            'admin': self.admin,
        }[role]

    def _make_case(self, case_type, state_name, with_agreement=False, with_award_text=False, award_signed=False):
        state = self.states[state_name]
        case = Case.objects.create(
            claimant=self.client_user,
            case_type=case_type,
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
            arbitration_agreement_uploaded=with_agreement,
            award_text_ar='نص الحكم' if with_award_text else '',
            award_signed_by_arbitrator=award_signed,
        )
        if with_agreement:
            evidence = Evidence.objects.create(
                case=case,
                file='agreement.pdf',
                original_filename='agreement.pdf',
                file_type='pdf',
                file_size=1000,
                mime_type='application/pdf',
                checksum='abc123def456',
                uploaded_by=self.client_user,
            )
            case.arbitration_agreement_file = evidence
            case.save()
        return case


class TestAllowedConsultationTransitions(_WorkflowTestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_workflow_class()

    def test_con_draft_to_con_submitted(self):
        case = self._make_case('consultation', 'con_draft')
        ok, err = WorkflowService.transition_case(case, 'con_submitted', self.client_user)
        self.assertTrue(ok, err)
        case.refresh_from_db()
        self.assertEqual(case.status.name, 'con_submitted')

    def test_con_submitted_to_con_documents(self):
        case = self._make_case('consultation', 'con_submitted')
        ok, err = WorkflowService.transition_case(case, 'con_documents', self.admin)
        self.assertTrue(ok, err)
        case.refresh_from_db()
        self.assertEqual(case.status.name, 'con_documents')

    def test_con_documents_to_con_ai_analysis(self):
        case = self._make_case('consultation', 'con_documents')
        ok, err = WorkflowService.transition_case(case, 'con_ai_analysis', self.lawyer)
        self.assertTrue(ok, err)
        case.refresh_from_db()
        self.assertEqual(case.status.name, 'con_ai_analysis')

    def test_con_ai_analysis_to_con_lawyer_review(self):
        case = self._make_case('consultation', 'con_ai_analysis')
        ok, err = WorkflowService.transition_case(case, 'con_lawyer_review', self.lawyer)
        self.assertTrue(ok, err)
        case.refresh_from_db()
        self.assertEqual(case.status.name, 'con_lawyer_review')

    def test_con_lawyer_review_to_con_opinion_ready(self):
        case = self._make_case('consultation', 'con_lawyer_review')
        ok, err = WorkflowService.transition_case(case, 'con_opinion_ready', self.lawyer)
        self.assertTrue(ok, err)
        case.refresh_from_db()
        self.assertEqual(case.status.name, 'con_opinion_ready')

    def test_con_opinion_ready_to_con_delivered(self):
        case = self._make_case('consultation', 'con_opinion_ready')
        ok, err = WorkflowService.transition_case(case, 'con_delivered', self.arbitrator)
        self.assertTrue(ok, err)
        case.refresh_from_db()
        self.assertEqual(case.status.name, 'con_delivered')

    def test_con_delivered_to_con_closed(self):
        case = self._make_case('consultation', 'con_delivered')
        ok, err = WorkflowService.transition_case(case, 'con_closed', self.admin)
        self.assertTrue(ok, err)
        case.refresh_from_db()
        self.assertEqual(case.status.name, 'con_closed')

    def test_full_consultation_path_sequential(self):
        transitions = CONSULTATION_TRANSITIONS
        case = self._make_case('consultation', 'con_draft')
        for from_s, to_s, roles in transitions:
            user = self._user_for_role(roles[0])
            ok, err = WorkflowService.transition_case(case, to_s, user)
            self.assertTrue(ok, f"Failed {from_s} -> {to_s} with role {roles[0]}: {err}")
            case.refresh_from_db()
            self.assertEqual(case.status.name, to_s)


class TestAllowedArbitrationTransitions(_WorkflowTestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_workflow_class()

    def _arb_case(self, state_name, **kwargs):
        defaults = {
            'with_agreement': True,
            'with_award_text': False,
            'award_signed': False,
        }
        defaults.update(kwargs)
        return self._make_case('arbitration', state_name, **defaults)

    def test_arb_draft_to_arb_agreement(self):
        case = self._make_case('arbitration', 'arb_draft', with_agreement=False)
        ok, err = WorkflowService.transition_case(case, 'arb_agreement', self.client_user)
        self.assertTrue(ok, err)

    def test_arb_agreement_to_arb_arbitrability(self):
        case = self._arb_case('arb_agreement')
        ok, err = WorkflowService.transition_case(case, 'arb_arbitrability', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_arbitrability_to_arb_arbitrator_appoint(self):
        case = self._arb_case('arb_arbitrability')
        ok, err = WorkflowService.transition_case(case, 'arb_arbitrator_appoint', self.admin)
        self.assertTrue(ok, err)

    def test_arb_arbitrator_appoint_to_arb_arbitrator_accept(self):
        case = self._arb_case('arb_arbitrator_appoint')
        ok, err = WorkflowService.transition_case(case, 'arb_arbitrator_accept', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_arbitrator_accept_to_arb_conflict_disclosure(self):
        case = self._arb_case('arb_arbitrator_accept')
        ok, err = WorkflowService.transition_case(case, 'arb_conflict_disclosure', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_conflict_disclosure_to_arb_file_build(self):
        case = self._arb_case('arb_conflict_disclosure')
        ok, err = WorkflowService.transition_case(case, 'arb_file_build', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_file_build_to_arb_procedural_order_by_lawyer(self):
        case = self._arb_case('arb_file_build')
        ok, err = WorkflowService.transition_case(case, 'arb_procedural_order', self.lawyer)
        self.assertTrue(ok, err)

    def test_arb_file_build_to_arb_procedural_order_by_arbitrator(self):
        case = self._arb_case('arb_file_build')
        ok, err = WorkflowService.transition_case(case, 'arb_procedural_order', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_procedural_order_to_arb_submissions(self):
        case = self._arb_case('arb_procedural_order')
        ok, err = WorkflowService.transition_case(case, 'arb_submissions', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_submissions_to_arb_expert_appoint(self):
        case = self._arb_case('arb_submissions')
        ok, err = WorkflowService.transition_case(case, 'arb_expert_appoint', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_expert_appoint_to_arb_expert_report(self):
        case = self._arb_case('arb_expert_appoint')
        ok, err = WorkflowService.transition_case(case, 'arb_expert_report', self.expert)
        self.assertTrue(ok, err)

    def test_arb_expert_report_to_arb_hearing_schedule(self):
        case = self._arb_case('arb_expert_report')
        ok, err = WorkflowService.transition_case(case, 'arb_hearing_schedule', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_hearing_schedule_to_arb_hearing(self):
        case = self._arb_case('arb_hearing_schedule')
        ok, err = WorkflowService.transition_case(case, 'arb_hearing', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_hearing_to_arb_closing_submissions(self):
        case = self._arb_case('arb_hearing')
        ok, err = WorkflowService.transition_case(case, 'arb_closing_submissions', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_closing_submissions_to_arb_deliberation(self):
        case = self._arb_case('arb_closing_submissions')
        ok, err = WorkflowService.transition_case(case, 'arb_deliberation', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_deliberation_to_arb_award_draft(self):
        case = self._arb_case('arb_deliberation')
        ok, err = WorkflowService.transition_case(case, 'arb_award_draft', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_award_draft_to_arb_award_signature(self):
        case = self._arb_case('arb_award_draft', with_award_text=True)
        ok, err = WorkflowService.transition_case(case, 'arb_award_signature', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_award_signature_to_arb_court_deposit(self):
        case = self._arb_case('arb_award_signature', with_award_text=True, award_signed=True)
        ok, err = WorkflowService.transition_case(case, 'arb_court_deposit', self.arbitrator)
        self.assertTrue(ok, err)

    def test_arb_court_deposit_to_arb_closed(self):
        case = self._arb_case('arb_court_deposit', with_award_text=True, award_signed=True)
        ok, err = WorkflowService.transition_case(case, 'arb_closed', self.admin)
        self.assertTrue(ok, err)

    def test_full_arbitration_path_sequential(self):
        case = self._make_case('arbitration', 'arb_draft', with_agreement=False)

        ok, err = WorkflowService.transition_case(case, 'arb_agreement', self.client_user)
        self.assertTrue(ok, err)
        case.refresh_from_db()

        evidence = Evidence.objects.create(
            case=case,
            file='agreement.pdf',
            original_filename='agreement.pdf',
            file_type='pdf',
            file_size=1000,
            mime_type='application/pdf',
            checksum='full_path_hash',
            uploaded_by=self.client_user,
        )
        case.arbitration_agreement_uploaded = True
        case.arbitration_agreement_file = evidence
        case.save()

        remaining = ARBITRATION_TRANSITIONS[1:]
        for from_s, to_s, roles in remaining:
            if to_s == 'arb_award_signature':
                case.award_text_ar = 'نص الحكم'
                case.save()
            if to_s in ('arb_court_deposit', 'arb_closed'):
                case.award_signed_by_arbitrator = True
                case.save()
            user = self._user_for_role(roles[0])
            ok, err = WorkflowService.transition_case(case, to_s, user)
            self.assertTrue(ok, f"Failed {from_s} -> {to_s} with {roles[0]}: {err}")
            case.refresh_from_db()
            self.assertEqual(case.status.name, to_s)


class TestDisallowedTransitions(_WorkflowTestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_workflow_class()

    def test_skip_state_consultation(self):
        case = self._make_case('consultation', 'con_draft')
        ok, err = WorkflowService.transition_case(case, 'con_ai_analysis', self.admin)
        self.assertFalse(ok)
        self.assertIn('Invalid transition', str(err))

    def test_skip_state_arbitration(self):
        case = self._make_case('arbitration', 'arb_draft', with_agreement=True)
        ok, err = WorkflowService.transition_case(case, 'arb_arbitrator_appoint', self.admin)
        self.assertFalse(ok)

    def test_wrong_role_client_tries_arbitrator_transition(self):
        case = self._make_case('arbitration', 'arb_agreement', with_agreement=True)
        ok, err = WorkflowService.transition_case(case, 'arb_arbitrability', self.client_user)
        self.assertFalse(ok)
        self.assertIn('role', str(err).lower())

    def test_wrong_role_client_tries_lawyer_transition(self):
        case = self._make_case('consultation', 'con_documents')
        ok, err = WorkflowService.transition_case(case, 'con_ai_analysis', self.client_user)
        self.assertFalse(ok)

    def test_cross_path_consultation_to_arbitration(self):
        case = self._make_case('consultation', 'con_draft')
        ok, err = WorkflowService.transition_case(case, 'arb_draft', self.admin)
        self.assertFalse(ok)
        self.assertIn('consultation', str(err).lower())

    def test_cross_path_arbitration_to_consultation(self):
        case = self._make_case('arbitration', 'arb_draft')
        ok, err = WorkflowService.transition_case(case, 'con_draft', self.admin)
        self.assertFalse(ok)
        self.assertIn('arbitration', str(err).lower())

    def test_backward_transition_consultation(self):
        case = self._make_case('consultation', 'con_submitted')
        ok, err = WorkflowService.transition_case(case, 'con_draft', self.admin)
        self.assertFalse(ok)

    def test_backward_transition_arbitration(self):
        case = self._make_case('arbitration', 'arb_agreement', with_agreement=True)
        ok, err = WorkflowService.transition_case(case, 'arb_draft', self.admin)
        self.assertFalse(ok)

    def test_invalid_target_state(self):
        case = self._make_case('consultation', 'con_draft')
        ok, err = WorkflowService.transition_case(case, 'nonexistent_state', self.admin)
        self.assertFalse(ok)
        self.assertIn('Invalid target state', str(err))

    def test_expert_cannot_do_non_expert_transition(self):
        case = self._make_case('consultation', 'con_draft')
        ok, err = WorkflowService.transition_case(case, 'con_submitted', self.expert)
        self.assertFalse(ok)


class TestHardBlocks(_WorkflowTestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_workflow_class()

    def test_arb_arbitrability_without_agreement_raises(self):
        case = self._make_case('arbitration', 'arb_agreement', with_agreement=False)
        with self.assertRaises(ArbitrationAgreementRequiredError):
            WorkflowService.validate_transition(case, 'arb_arbitrability', self.arbitrator)

    def test_arb_arbitrability_without_agreement_file_raises(self):
        state = self.states['arb_agreement']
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
            arbitration_agreement_uploaded=True,
        )
        with self.assertRaises(ArbitrationAgreementRequiredError):
            WorkflowService.validate_transition(case, 'arb_arbitrability', self.arbitrator)

    def test_arb_court_deposit_without_award_signature_raises(self):
        case = self._make_case(
            'arbitration', 'arb_award_signature',
            with_agreement=True, with_award_text=True, award_signed=False,
        )
        with self.assertRaises(AwardSignatureRequiredError):
            WorkflowService.validate_transition(case, 'arb_court_deposit', self.arbitrator)

    def test_arb_closed_without_award_signature_raises(self):
        case = self._make_case(
            'arbitration', 'arb_court_deposit',
            with_agreement=True, with_award_text=True, award_signed=False,
        )
        with self.assertRaises(AwardSignatureRequiredError):
            WorkflowService.validate_transition(case, 'arb_closed', self.admin)

    def test_arb_award_signature_without_award_text(self):
        case = self._make_case(
            'arbitration', 'arb_award_draft',
            with_agreement=True, with_award_text=False,
        )
        ok, err = WorkflowService.validate_transition(case, 'arb_award_signature', self.arbitrator)
        self.assertFalse(ok)
        self.assertIn('Award text', str(err))

    def test_arb_expert_report_by_non_expert_lawyer(self):
        case = self._make_case('arbitration', 'arb_expert_appoint', with_agreement=True)
        ok, err = WorkflowService.validate_transition(case, 'arb_expert_report', self.lawyer)
        self.assertFalse(ok)
        self.assertIn('expert', str(err).lower())

    def test_arb_expert_report_by_non_expert_client(self):
        case = self._make_case('arbitration', 'arb_expert_appoint', with_agreement=True)
        ok, err = WorkflowService.validate_transition(case, 'arb_expert_report', self.client_user)
        self.assertFalse(ok)

    def test_arb_expert_report_by_expert_passes(self):
        case = self._make_case('arbitration', 'arb_expert_appoint', with_agreement=True)
        ok, err = WorkflowService.validate_transition(case, 'arb_expert_report', self.expert)
        self.assertTrue(ok, err)


class TestAuditLogging(_WorkflowTestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_workflow_class()

    def test_transition_creates_audit_log(self):
        case = self._make_case('consultation', 'con_draft')
        initial_count = AuditLog.objects.count()
        ok, err = WorkflowService.transition_case(
            case, 'con_submitted', self.client_user,
            notes='Test transition', ip_address='127.0.0.1', user_agent='TestAgent'
        )
        self.assertTrue(ok, err)
        self.assertGreaterEqual(AuditLog.objects.count(), initial_count + 1)

    def test_audit_log_has_correct_details(self):
        case = self._make_case('consultation', 'con_draft')
        WorkflowService.transition_case(
            case, 'con_submitted', self.client_user,
            notes='Submitting case', ip_address='10.0.0.1', user_agent='Mozilla/5.0'
        )
        log = AuditLog.objects.filter(action='case_status').latest('created_at')
        self.assertEqual(log.user, self.client_user)
        self.assertEqual(log.target_model, 'Case')
        self.assertEqual(log.target_id, case.id)
        self.assertEqual(log.details['from_state'], 'con_draft')
        self.assertEqual(log.details['to_state'], 'con_submitted')
        self.assertEqual(log.details['notes'], 'Submitting case')
        self.assertEqual(log.ip_address, '10.0.0.1')
        self.assertEqual(log.user_agent, 'Mozilla/5.0')

    def test_transition_creates_case_status_history(self):
        case = self._make_case('consultation', 'con_draft')
        initial_count = CaseStatusHistory.objects.count()
        WorkflowService.transition_case(case, 'con_submitted', self.client_user, notes='History test')
        self.assertEqual(CaseStatusHistory.objects.count(), initial_count + 1)

    def test_case_status_history_has_correct_data(self):
        case = self._make_case('consultation', 'con_draft')
        WorkflowService.transition_case(case, 'con_submitted', self.client_user, notes='History data')
        history = CaseStatusHistory.objects.filter(case=case).latest('created_at')
        self.assertEqual(history.from_status.name, 'con_draft')
        self.assertEqual(history.to_status.name, 'con_submitted')
        self.assertEqual(history.changed_by, self.client_user)
        self.assertEqual(history.notes, 'History data')

    def test_failed_transition_does_not_create_audit_log(self):
        case = self._make_case('consultation', 'con_draft')
        initial_count = AuditLog.objects.count()
        ok, err = WorkflowService.transition_case(case, 'con_ai_analysis', self.client_user)
        self.assertFalse(ok)
        self.assertEqual(AuditLog.objects.count(), initial_count)

    def test_multiple_transitions_create_multiple_logs(self):
        case = self._make_case('consultation', 'con_draft')
        WorkflowService.transition_case(case, 'con_submitted', self.client_user)
        case.refresh_from_db()
        WorkflowService.transition_case(case, 'con_documents', self.admin)
        logs = AuditLog.objects.filter(action='case_status', target_id=case.id)
        self.assertEqual(logs.count(), 2)
        histories = CaseStatusHistory.objects.filter(case=case)
        self.assertEqual(histories.count(), 2)


class TestWorkflowProgress(_WorkflowTestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_workflow_class()

    def test_consultation_progress_at_draft(self):
        case = self._make_case('consultation', 'con_draft')
        progress = WorkflowService.get_workflow_progress(case)
        self.assertEqual(progress['progress'], 1)
        self.assertEqual(progress['total'], 8)
        self.assertEqual(progress['current'], 'con_draft')
        self.assertEqual(progress['percentage'], 12)

    def test_consultation_progress_at_closed(self):
        case = self._make_case('consultation', 'con_closed')
        progress = WorkflowService.get_workflow_progress(case)
        self.assertEqual(progress['progress'], 8)
        self.assertEqual(progress['total'], 8)
        self.assertEqual(progress['current'], 'con_closed')
        self.assertEqual(progress['percentage'], 100)

    def test_consultation_progress_midway(self):
        case = self._make_case('consultation', 'con_ai_analysis')
        progress = WorkflowService.get_workflow_progress(case)
        self.assertEqual(progress['progress'], 4)
        self.assertEqual(progress['total'], 8)
        self.assertEqual(progress['percentage'], 50)

    def test_arbitration_progress_at_draft(self):
        case = self._make_case('arbitration', 'arb_draft')
        progress = WorkflowService.get_workflow_progress(case)
        self.assertEqual(progress['progress'], 1)
        self.assertEqual(progress['total'], 19)
        self.assertEqual(progress['current'], 'arb_draft')
        self.assertEqual(progress['percentage'], 5)

    def test_arbitration_progress_at_closed(self):
        case = self._make_case('arbitration', 'arb_closed')
        progress = WorkflowService.get_workflow_progress(case)
        self.assertEqual(progress['progress'], 19)
        self.assertEqual(progress['total'], 19)
        self.assertEqual(progress['percentage'], 100)

    def test_arbitration_progress_midway(self):
        case = self._make_case('arbitration', 'arb_expert_appoint')
        progress = WorkflowService.get_workflow_progress(case)
        self.assertEqual(progress['progress'], 10)
        self.assertEqual(progress['total'], 19)
        self.assertEqual(progress['percentage'], 52)

    def test_progress_with_no_status(self):
        case = self._make_case('consultation', 'con_draft')
        case.status = None
        case.save()
        progress = WorkflowService.get_workflow_progress(case)
        self.assertEqual(progress['progress'], 0)
        self.assertEqual(progress['total'], 0)
        self.assertIsNone(progress['current'])


class TestGetAvailableTransitions(_WorkflowTestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_workflow_class()

    def test_client_sees_submit_from_con_draft(self):
        case = self._make_case('consultation', 'con_draft')
        available = WorkflowService.get_available_transitions(case, self.client_user)
        to_states = [t['to_state'] for t in available]
        self.assertIn('con_submitted', to_states)

    def test_client_does_not_see_lawyer_transitions(self):
        case = self._make_case('consultation', 'con_documents')
        available = WorkflowService.get_available_transitions(case, self.client_user)
        to_states = [t['to_state'] for t in available]
        self.assertNotIn('con_ai_analysis', to_states)

    def test_admin_sees_transitions(self):
        case = self._make_case('consultation', 'con_draft')
        available = WorkflowService.get_available_transitions(case, self.admin)
        to_states = [t['to_state'] for t in available]
        self.assertIn('con_submitted', to_states)

    def test_no_transitions_from_closed(self):
        case = self._make_case('consultation', 'con_closed')
        available = WorkflowService.get_available_transitions(case, self.admin)
        self.assertEqual(len(available), 0)

    def test_no_transitions_without_status(self):
        case = self._make_case('consultation', 'con_draft')
        case.status = None
        case.save()
        available = WorkflowService.get_available_transitions(case, self.admin)
        self.assertEqual(available, [])

    def test_expert_sees_expert_report_transition(self):
        case = self._make_case('arbitration', 'arb_expert_appoint', with_agreement=True)
        available = WorkflowService.get_available_transitions(case, self.expert)
        to_states = [t['to_state'] for t in available]
        self.assertIn('arb_expert_report', to_states)

    def test_lawyer_does_not_see_expert_report_transition(self):
        case = self._make_case('arbitration', 'arb_expert_appoint', with_agreement=True)
        available = WorkflowService.get_available_transitions(case, self.lawyer)
        to_states = [t['to_state'] for t in available]
        self.assertNotIn('arb_expert_report', to_states)
