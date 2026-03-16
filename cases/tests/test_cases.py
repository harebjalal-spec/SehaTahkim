from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from cases.models import Case, WorkflowState, WorkflowTransition, CaseStatusHistory
from datetime import date


class CaseModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='user@test.com',
            password='TestPass123',
            role='user',
            full_name='Test User'
        )
        self.state = WorkflowState.objects.create(
            name='New',
            name_ar='جديد',
            order=1
        )

    def test_case_creation(self):
        case = Case.objects.create(
            claimant=self.user,
            status=self.state,
            full_name='Test Claimant',
            national_id='1234567890',
            mobile='0501234567',
            email='claimant@test.com',
            city='Riyadh',
            claimant_role='patient',
            healthcare_provider='Test Hospital',
            incident_date=date.today(),
            harm_type='physical',
            chronology_summary='Test summary',
            requested_outcome='Test outcome',
            narrative='Test narrative'
        )
        self.assertIsNotNone(case.case_number)
        self.assertTrue(case.case_number.startswith('ST-'))

    def test_case_number_auto_generation(self):
        case = Case.objects.create(
            claimant=self.user,
            status=self.state,
            full_name='Test',
            national_id='1234567890',
            mobile='0501234567',
            email='test@test.com',
            city='Riyadh',
            claimant_role='patient',
            healthcare_provider='Hospital',
            incident_date=date.today(),
            harm_type='physical',
            chronology_summary='Summary',
            requested_outcome='Outcome',
            narrative='Narrative'
        )
        self.assertIsNotNone(case.case_number)
        self.assertTrue(case.case_number.startswith('ST-'))
        self.assertEqual(len(case.case_number), 16)


class CaseWorkflowTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='TestPass123',
            role='admin',
            is_staff=True
        )
        self.arbitrator = User.objects.create_user(
            email='arbitrator@test.com',
            password='TestPass123',
            role='arbitrator'
        )
        self.user = User.objects.create_user(
            email='user@test.com',
            password='TestPass123',
            role='user'
        )
        
        self.state_new = WorkflowState.objects.create(name='New', order=1)
        self.state_review = WorkflowState.objects.create(name='Under Review', order=2)
        self.state_assigned = WorkflowState.objects.create(name='Assigned', order=3)
        self.state_closed = WorkflowState.objects.create(name='Closed', order=7)
        
        WorkflowTransition.objects.create(
            from_state=self.state_new,
            to_state=self.state_review,
            allowed_roles=['admin', 'arbitrator']
        )
        WorkflowTransition.objects.create(
            from_state=self.state_new,
            to_state=self.state_assigned,
            allowed_roles=['admin']
        )

    def test_workflow_state_creation(self):
        self.assertEqual(WorkflowState.objects.count(), 4)

    def test_workflow_transition_creation(self):
        self.assertEqual(WorkflowTransition.objects.count(), 2)

    def test_valid_transition_allowed_roles(self):
        transition = WorkflowTransition.objects.get(
            from_state=self.state_new,
            to_state=self.state_review
        )
        self.assertIn('admin', transition.allowed_roles)
        self.assertIn('arbitrator', transition.allowed_roles)

    def test_admin_only_transition(self):
        transition = WorkflowTransition.objects.get(
            from_state=self.state_new,
            to_state=self.state_assigned
        )
        self.assertIn('admin', transition.allowed_roles)
        self.assertNotIn('user', transition.allowed_roles)


class CaseCreationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='user@test.com',
            password='TestPass123',
            role='user',
            full_name='Test User'
        )
        WorkflowState.objects.create(name='New', order=1)

    def test_case_wizard_step1_requires_login(self):
        response = self.client.get(reverse('case_create_step1'))
        self.assertEqual(response.status_code, 302)

    def test_case_wizard_step1_accessible_when_logged_in(self):
        self.client.login(email='user@test.com', password='TestPass123')
        response = self.client.get(reverse('case_create_step1'))
        self.assertEqual(response.status_code, 200)

    def test_case_wizard_step1_submission(self):
        self.client.login(email='user@test.com', password='TestPass123')
        response = self.client.post(reverse('case_create_step1'), {
            'full_name': 'Test User',
            'national_id': '1234567890',
            'mobile': '0501234567',
            'email': 'test@test.com',
            'city': 'Riyadh',
            'claimant_role': 'patient'
        })
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('case_create_step2'))


class CaseAccessControlTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user1 = User.objects.create_user(
            email='user1@test.com',
            password='TestPass123',
            role='user'
        )
        self.user2 = User.objects.create_user(
            email='user2@test.com',
            password='TestPass123',
            role='user'
        )
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='TestPass123',
            role='admin'
        )
        
        self.state = WorkflowState.objects.create(name='New', order=1)
        self.case = Case.objects.create(
            claimant=self.user1,
            status=self.state,
            full_name='User1 Case',
            national_id='1234567890',
            mobile='0501234567',
            email='user1@test.com',
            city='Riyadh',
            claimant_role='patient',
            healthcare_provider='Hospital',
            incident_date=date.today(),
            harm_type='physical',
            chronology_summary='Summary',
            requested_outcome='Outcome',
            narrative='Narrative'
        )

    def test_owner_can_view_own_case(self):
        self.client.login(email='user1@test.com', password='TestPass123')
        response = self.client.get(reverse('case_detail', kwargs={'case_number': self.case.case_number}))
        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_view_case(self):
        self.client.login(email='user2@test.com', password='TestPass123')
        response = self.client.get(reverse('case_detail', kwargs={'case_number': self.case.case_number}))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_view_any_case(self):
        self.client.login(email='admin@test.com', password='TestPass123')
        response = self.client.get(reverse('case_detail', kwargs={'case_number': self.case.case_number}))
        self.assertEqual(response.status_code, 200)
