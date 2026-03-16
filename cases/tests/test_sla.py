import datetime
from unittest.mock import patch

from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.management import call_command

from cases.models import Case, WorkflowState, WorkflowTransition, CaseStatusHistory, Evidence
from cases.models_sla import CaseSLA
from cases.services.sla_service import SLAService, SLA_STAGE_MAP, CLOSED_STATES
from accounts.models import AuditLog
from messaging.models import Notification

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


class _SLATestMixin:

    @classmethod
    def _setup_sla_test(cls):
        cls.states = _create_all_states()
        _create_all_transitions(cls.states)

        cls.client_user = User.objects.create_user(
            email='sla_client@test.com', password='testpass123', role='client'
        )
        cls.lawyer = User.objects.create_user(
            email='sla_lawyer@test.com', password='testpass123', role='lawyer'
        )
        cls.arbitrator = User.objects.create_user(
            email='sla_arbitrator@test.com', password='testpass123', role='arbitrator'
        )
        cls.expert = User.objects.create_user(
            email='sla_expert@test.com', password='testpass123', role='expert'
        )
        cls.admin = User.objects.create_user(
            email='sla_admin@test.com', password='testpass123', role='admin'
        )

    def _make_case(self, case_type, state_name, **extra):
        defaults = {
            'claimant': self.client_user,
            'case_type': case_type,
            'status': self.states[state_name],
            'full_name': 'Test Client',
            'national_id': '1234567890',
            'mobile': '0501234567',
            'email': 'sla_client@test.com',
            'city': 'Riyadh',
            'claimant_role': 'patient',
            'healthcare_provider': 'Test Hospital',
            'incident_date': datetime.date.today(),
            'harm_type': 'surgical_error',
            'chronology_summary': 'Test chronology',
            'requested_outcome': 'Compensation',
            'narrative': 'Test narrative',
        }
        defaults.update(extra)
        return Case.objects.create(**defaults)


class TestSLAInitialization(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_case_creation_assigns_initial_sla(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        self.assertIsNotNone(sla)
        self.assertEqual(sla.stage, 'initial_review')
        self.assertEqual(sla.sla_status, 'active')
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'active')
        self.assertIsNotNone(case.current_sla_deadline)

    def test_sla_deadline_matches_stage_duration(self):
        case = self._make_case('consultation', 'con_submitted')
        before = timezone.now()
        sla = SLAService.initialize_sla(case)
        after = timezone.now()
        expected_duration = datetime.timedelta(hours=24)
        self.assertGreaterEqual(sla.deadline, before + expected_duration)
        self.assertLessEqual(sla.deadline, after + expected_duration)

    def test_arbitration_case_gets_correct_priority(self):
        case = self._make_case('arbitration', 'arb_draft', harm_type='wrongful_death')
        sla = SLAService.initialize_sla(case)
        self.assertEqual(sla.sla_priority, 'critical')

    def test_consultation_case_gets_medium_priority(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        self.assertEqual(sla.sla_priority, 'medium')

    def test_closed_state_does_not_create_sla(self):
        case = self._make_case('consultation', 'con_closed')
        sla = SLAService.initialize_sla(case)
        self.assertIsNone(sla)

    def test_initialization_creates_audit_log(self):
        case = self._make_case('consultation', 'con_submitted')
        initial_count = AuditLog.objects.filter(action='sla_initialized').count()
        SLAService.initialize_sla(case)
        self.assertEqual(
            AuditLog.objects.filter(action='sla_initialized').count(),
            initial_count + 1
        )


class TestSLATransition(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_stage_change_assigns_correct_new_deadline(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)

        before = timezone.now()
        new_sla = SLAService.transition_sla(case, 'con_documents', self.admin)
        after = timezone.now()

        self.assertIsNotNone(new_sla)
        self.assertEqual(new_sla.stage, 'document_review')
        expected_duration = datetime.timedelta(hours=48)
        self.assertGreaterEqual(new_sla.deadline, before + expected_duration)
        self.assertLessEqual(new_sla.deadline, after + expected_duration)

    def test_previous_sla_completed_on_transition(self):
        case = self._make_case('consultation', 'con_submitted')
        old_sla = SLAService.initialize_sla(case)
        SLAService.transition_sla(case, 'con_documents', self.admin)
        old_sla.refresh_from_db()
        self.assertEqual(old_sla.sla_status, 'completed')
        self.assertIsNotNone(old_sla.completed_at)

    def test_closed_case_becomes_completed(self):
        case = self._make_case('consultation', 'con_delivered')
        SLAService.initialize_sla(case)
        result = SLAService.transition_sla(case, 'con_closed', self.admin)
        self.assertIsNone(result)
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'completed')
        self.assertIsNone(case.current_sla_deadline)

    def test_arb_closed_marks_sla_completed(self):
        case = self._make_case('arbitration', 'arb_court_deposit')
        SLAService.initialize_sla(case)
        result = SLAService.transition_sla(case, 'arb_closed', self.admin)
        self.assertIsNone(result)
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'completed')

    def test_transition_creates_audit_log(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        initial_count = AuditLog.objects.filter(action='sla_stage_changed').count()
        SLAService.transition_sla(case, 'con_documents', self.admin)
        self.assertEqual(
            AuditLog.objects.filter(action='sla_stage_changed').count(),
            initial_count + 1
        )

    def test_all_sla_stages_are_mapped(self):
        for state_name in SLA_STAGE_MAP:
            stage, duration = SLA_STAGE_MAP[state_name]
            self.assertIn(stage, [c[0] for c in CaseSLA.SLA_STAGE_CHOICES])
            self.assertIsInstance(duration, datetime.timedelta)


class TestSLAWarningAndBreach(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_warning_status_within_threshold(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() + datetime.timedelta(hours=1)
        sla.save(update_fields=['deadline'])
        case.current_sla_deadline = sla.deadline
        case.save(update_fields=['current_sla_deadline'])

        result = SLAService.check_and_update_status(case)
        self.assertEqual(result, 'warning')
        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'warning')
        self.assertTrue(sla.warning_sent)
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'warning')
        self.assertTrue(case.sla_warning_sent)

    def test_breach_status_past_deadline(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() - datetime.timedelta(hours=1)
        sla.save(update_fields=['deadline'])
        case.current_sla_deadline = sla.deadline
        case.save(update_fields=['current_sla_deadline'])

        result = SLAService.check_and_update_status(case)
        self.assertEqual(result, 'breached')
        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'breached')
        self.assertIsNotNone(sla.breached_at)
        self.assertEqual(sla.escalation_level, 1)
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'breached')
        self.assertIsNotNone(case.sla_breached_at)

    def test_breach_creates_notification(self):
        case = self._make_case('consultation', 'con_submitted')
        case.assigned_admin = self.admin
        case.save(update_fields=['assigned_admin'])
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() - datetime.timedelta(hours=1)
        sla.save(update_fields=['deadline'])

        initial_count = Notification.objects.count()
        SLAService.check_and_update_status(case)
        self.assertGreater(Notification.objects.count(), initial_count)

    def test_warning_creates_notification(self):
        case = self._make_case('consultation', 'con_submitted')
        case.arbitrator = self.arbitrator
        case.save(update_fields=['arbitrator'])
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() + datetime.timedelta(hours=1)
        sla.save(update_fields=['deadline'])

        initial_count = Notification.objects.count()
        SLAService.check_and_update_status(case)
        self.assertGreater(Notification.objects.count(), initial_count)

    def test_active_sla_far_from_deadline_stays_active(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        result = SLAService.check_and_update_status(case)
        self.assertEqual(result, 'active')
        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'active')

    def test_breach_creates_audit_log(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() - datetime.timedelta(hours=1)
        sla.save(update_fields=['deadline'])

        initial_count = AuditLog.objects.filter(action='sla_breached').count()
        SLAService.check_and_update_status(case)
        self.assertEqual(
            AuditLog.objects.filter(action='sla_breached').count(),
            initial_count + 1
        )


class TestSLAPauseResume(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_pause_sla_stops_countdown(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)

        success, msg = SLAService.pause_sla(case, 'Awaiting documents', self.admin)
        self.assertTrue(success)

        sla = CaseSLA.objects.filter(case=case, sla_status='paused').first()
        self.assertIsNotNone(sla)
        self.assertIsNotNone(sla.paused_at)
        self.assertEqual(sla.pause_reason, 'Awaiting documents')
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'paused')

    def test_paused_sla_time_remaining_frozen(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        original_deadline = sla.deadline

        SLAService.pause_sla(case, 'Test pause', self.admin)
        sla.refresh_from_db()
        self.assertEqual(sla.deadline, original_deadline)

    def test_resume_sla_extends_deadline(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        original_deadline = sla.deadline

        SLAService.pause_sla(case, 'Test pause', self.admin)

        import time
        time.sleep(0.1)

        success, msg = SLAService.resume_sla(case, self.admin)
        self.assertTrue(success)

        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'active')
        self.assertGreater(sla.deadline, original_deadline)
        self.assertIsNone(sla.paused_at)
        self.assertGreater(sla.total_paused_duration, datetime.timedelta(0))

    def test_pause_no_active_sla_fails(self):
        case = self._make_case('consultation', 'con_closed')
        success, msg = SLAService.pause_sla(case, 'No SLA', self.admin)
        self.assertFalse(success)

    def test_resume_no_paused_sla_fails(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        success, msg = SLAService.resume_sla(case, self.admin)
        self.assertFalse(success)

    def test_pause_creates_audit_log(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        initial_count = AuditLog.objects.filter(action='sla_paused').count()
        SLAService.pause_sla(case, 'Test', self.admin)
        self.assertEqual(
            AuditLog.objects.filter(action='sla_paused').count(),
            initial_count + 1
        )

    def test_resume_creates_audit_log(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        SLAService.pause_sla(case, 'Test', self.admin)
        initial_count = AuditLog.objects.filter(action='sla_resumed').count()
        SLAService.resume_sla(case, self.admin)
        self.assertEqual(
            AuditLog.objects.filter(action='sla_resumed').count(),
            initial_count + 1
        )


class TestSLAOverride(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_manual_override_changes_deadline(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        new_deadline = timezone.now() + datetime.timedelta(days=10)

        success, msg = SLAService.override_deadline(
            case, new_deadline, 'Extended by admin', self.admin
        )
        self.assertTrue(success)

        sla = CaseSLA.objects.filter(case=case).order_by('-created_at').first()
        self.assertEqual(sla.deadline, new_deadline)
        self.assertEqual(sla.override_reason, 'Extended by admin')
        self.assertEqual(sla.overridden_by, self.admin)
        self.assertIsNotNone(sla.overridden_at)
        case.refresh_from_db()
        self.assertEqual(case.current_sla_deadline, new_deadline)

    def test_override_logged_in_audit(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        new_deadline = timezone.now() + datetime.timedelta(days=5)
        initial_count = AuditLog.objects.filter(action='sla_override').count()

        SLAService.override_deadline(case, new_deadline, 'Test override', self.admin)

        self.assertEqual(
            AuditLog.objects.filter(action='sla_override').count(),
            initial_count + 1
        )
        log = AuditLog.objects.filter(action='sla_override').order_by('-id').first()
        self.assertIn('Test override', str(log.details.get('reason', '')))

    def test_override_resets_breached_to_active(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() - datetime.timedelta(hours=1)
        sla.save(update_fields=['deadline'])
        SLAService.check_and_update_status(case)

        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'breached')

        new_deadline = timezone.now() + datetime.timedelta(days=3)
        SLAService.override_deadline(case, new_deadline, 'Extend', self.admin)

        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'active')
        self.assertIsNone(sla.breached_at)

    def test_override_no_sla_fails(self):
        case = self._make_case('consultation', 'con_closed')
        new_deadline = timezone.now() + datetime.timedelta(days=1)
        success, msg = SLAService.override_deadline(
            case, new_deadline, 'Test', self.admin
        )
        self.assertFalse(success)


class TestSLAAuthorization(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_client_cannot_pause_sla_via_view(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)

        factory = RequestFactory()
        request = factory.post(f'/cases/{case.case_number}/sla/pause/', {
            'pause_reason': 'Client trying to pause'
        })
        request.user = self.client_user
        request.META['HTTP_USER_AGENT'] = 'TestAgent'
        request.META['REMOTE_ADDR'] = '127.0.0.1'

        from cases.views import sla_pause
        response = sla_pause(request, case.case_number)
        self.assertEqual(response.status_code, 403)

    def test_client_cannot_override_sla_via_view(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)

        factory = RequestFactory()
        request = factory.post(f'/cases/{case.case_number}/sla/override/', {
            'override_reason': 'Client override attempt',
            'new_deadline': (timezone.now() + datetime.timedelta(days=5)).isoformat(),
        })
        request.user = self.client_user
        request.META['HTTP_USER_AGENT'] = 'TestAgent'
        request.META['REMOTE_ADDR'] = '127.0.0.1'

        from cases.views import sla_override
        response = sla_override(request, case.case_number)
        self.assertEqual(response.status_code, 403)

    def test_admin_can_pause_sla(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        success, msg = SLAService.pause_sla(case, 'Admin pause', self.admin)
        self.assertTrue(success)

    def test_arbitrator_can_pause_sla(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        success, msg = SLAService.pause_sla(case, 'Arbitrator pause', self.arbitrator)
        self.assertTrue(success)

    def test_lawyer_cannot_override_sla_via_view(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)

        factory = RequestFactory()
        request = factory.post(f'/cases/{case.case_number}/sla/override/', {
            'override_reason': 'Lawyer override attempt',
            'new_deadline': (timezone.now() + datetime.timedelta(days=5)).isoformat(),
        })
        request.user = self.lawyer
        request.META['HTTP_USER_AGENT'] = 'TestAgent'
        request.META['REMOTE_ADDR'] = '127.0.0.1'

        from cases.views import sla_override
        response = sla_override(request, case.case_number)
        self.assertEqual(response.status_code, 403)


class TestSLAManagementCommand(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_command_runs_without_error(self):
        call_command('check_sla_status')

    def test_command_dry_run(self):
        call_command('check_sla_status', dry_run=True)

    def test_command_detects_breach(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() - datetime.timedelta(hours=2)
        sla.save(update_fields=['deadline'])
        case.current_sla_deadline = sla.deadline
        case.save(update_fields=['current_sla_deadline'])

        call_command('check_sla_status')

        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'breached')
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'breached')

    def test_command_detects_warning(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() + datetime.timedelta(hours=1)
        sla.save(update_fields=['deadline'])
        case.current_sla_deadline = sla.deadline
        case.save(update_fields=['current_sla_deadline'])

        call_command('check_sla_status')

        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'warning')
        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'warning')

    def test_command_dry_run_does_not_modify(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.deadline = timezone.now() - datetime.timedelta(hours=2)
        sla.save(update_fields=['deadline'])
        case.current_sla_deadline = sla.deadline
        case.save(update_fields=['current_sla_deadline'])

        call_command('check_sla_status', dry_run=True)

        sla.refresh_from_db()
        self.assertEqual(sla.sla_status, 'active')


class TestSLATimeRemaining(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_get_time_remaining_active(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        remaining = SLAService.get_time_remaining(case)
        self.assertIsNotNone(remaining)
        self.assertGreater(remaining, datetime.timedelta(0))

    def test_get_time_remaining_no_deadline(self):
        case = self._make_case('consultation', 'con_submitted')
        remaining = SLAService.get_time_remaining(case)
        self.assertIsNone(remaining)

    def test_get_time_remaining_completed(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        case.sla_status = 'completed'
        case.save(update_fields=['sla_status'])
        remaining = SLAService.get_time_remaining(case)
        self.assertIsNone(remaining)

    def test_get_time_remaining_paused(self):
        case = self._make_case('consultation', 'con_submitted')
        SLAService.initialize_sla(case)
        SLAService.pause_sla(case, 'Test', self.admin)
        case.refresh_from_db()
        remaining = SLAService.get_time_remaining(case)
        self.assertIsNone(remaining)


class TestSLAMetrics(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_get_sla_metrics_returns_expected_keys(self):
        metrics = SLAService.get_sla_metrics()
        self.assertIn('active_cases', metrics)
        self.assertIn('near_deadline', metrics)
        self.assertIn('breached_cases', metrics)
        self.assertIn('sla_stats', metrics)
        self.assertIn('compliance_rate', metrics)
        self.assertIn('avg_completion_seconds', metrics)
        self.assertIn('stage_counts', metrics)

    def test_compliance_rate_all_completed(self):
        case = self._make_case('consultation', 'con_submitted')
        sla = SLAService.initialize_sla(case)
        sla.sla_status = 'completed'
        sla.completed_at = timezone.now()
        sla.save(update_fields=['sla_status', 'completed_at'])

        metrics = SLAService.get_sla_metrics()
        self.assertEqual(metrics['compliance_rate'], 100.0)


class TestSLAWorkflowIntegration(_SLATestMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        cls._setup_sla_test()

    def test_workflow_transition_triggers_sla_transition(self):
        from cases.workflow_service import WorkflowService

        case = self._make_case('consultation', 'con_draft')
        SLAService.initialize_sla(case)

        ok, err = WorkflowService.transition_case(
            case, 'con_submitted', self.client_user
        )
        self.assertTrue(ok, err)

        case.refresh_from_db()
        sla = CaseSLA.objects.filter(
            case=case, sla_status__in=['active', 'warning']
        ).first()
        self.assertIsNotNone(sla)
        self.assertEqual(sla.stage, 'initial_review')

    def test_workflow_close_completes_sla(self):
        from cases.workflow_service import WorkflowService

        case = self._make_case('consultation', 'con_delivered')
        SLAService.initialize_sla(case)

        ok, err = WorkflowService.transition_case(
            case, 'con_closed', self.admin
        )
        self.assertTrue(ok, err)

        case.refresh_from_db()
        self.assertEqual(case.sla_status, 'completed')

        active_slas = CaseSLA.objects.filter(
            case=case, sla_status__in=['active', 'warning']
        ).count()
        self.assertEqual(active_slas, 0)
