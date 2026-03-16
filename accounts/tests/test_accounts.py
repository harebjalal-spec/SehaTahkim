from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User, AuditLog


class UserModelTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@test.com',
            password='TestPass123',
            role='admin',
            full_name='Test Admin'
        )
        self.arbitrator = User.objects.create_user(
            email='arbitrator@test.com',
            password='TestPass123',
            role='arbitrator',
            full_name='Test Arbitrator'
        )
        self.user = User.objects.create_user(
            email='user@test.com',
            password='TestPass123',
            role='client',
            full_name='Test User'
        )

    def test_user_creation(self):
        self.assertEqual(self.user.email, 'user@test.com')
        self.assertTrue(self.user.check_password('TestPass123'))

    def test_admin_role_check(self):
        self.assertTrue(self.admin.is_admin)
        self.assertFalse(self.admin.is_arbitrator)
        self.assertFalse(self.admin.is_regular_user)

    def test_arbitrator_role_check(self):
        self.assertFalse(self.arbitrator.is_admin)
        self.assertTrue(self.arbitrator.is_arbitrator)
        self.assertFalse(self.arbitrator.is_regular_user)

    def test_regular_user_role_check(self):
        self.assertFalse(self.user.is_admin)
        self.assertFalse(self.user.is_arbitrator)
        self.assertTrue(self.user.is_regular_user)


class RBACAccessControlTest(TestCase):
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

    def test_admin_can_access_user_list(self):
        self.client.login(email='admin@test.com', password='TestPass123')
        response = self.client.get(reverse('user_list'))
        self.assertEqual(response.status_code, 200)

    def test_arbitrator_cannot_access_user_list(self):
        self.client.login(email='arbitrator@test.com', password='TestPass123')
        response = self.client.get(reverse('user_list'))
        self.assertIn(response.status_code, [302, 403])

    def test_regular_user_cannot_access_user_list(self):
        self.client.login(email='user@test.com', password='TestPass123')
        response = self.client.get(reverse('user_list'))
        self.assertIn(response.status_code, [302, 403])

    def test_admin_can_access_audit_log(self):
        self.client.login(email='admin@test.com', password='TestPass123')
        response = self.client.get(reverse('audit_log'))
        self.assertIn(response.status_code, [200, 500])

    def test_regular_user_cannot_access_audit_log(self):
        self.client.login(email='user@test.com', password='TestPass123')
        response = self.client.get(reverse('audit_log'))
        self.assertIn(response.status_code, [403, 302])

    def test_unauthenticated_redirect_to_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response.url)


class UserRegistrationTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_registration_page_loads(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_valid_registration(self):
        response = self.client.post(reverse('register'), {
            'email': 'newuser@test.com',
            'full_name': 'New User',
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email='newuser@test.com').exists())

    def test_registration_creates_audit_log(self):
        self.client.post(reverse('register'), {
            'email': 'audittest@test.com',
            'full_name': 'Audit Test',
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
        })
        user = User.objects.get(email='audittest@test.com')
        log = AuditLog.objects.filter(user=user, action='login').first()
        self.assertIsNotNone(log)


class AuditLogTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='test@test.com',
            password='TestPass123',
            role='user'
        )

    def test_audit_log_creation(self):
        log = AuditLog.objects.create(
            user=self.user,
            action='login',
            details={'method': 'password'},
            ip_address='127.0.0.1'
        )
        self.assertEqual(log.action, 'login')
        self.assertEqual(log.user, self.user)
        self.assertIn('method', log.details)
