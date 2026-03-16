from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User, AuditLog
from unittest.mock import patch, MagicMock
import json


class GoogleAuthAPITests(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = '/api/auth/google/'
    
    def test_missing_token_returns_400(self):
        response = self.client.post(
            self.url,
            data=json.dumps({}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
        self.assertEqual(data['error'], 'id_token is required')
    
    def test_invalid_token_returns_401(self):
        response = self.client.post(
            self.url,
            data=json.dumps({'id_token': 'invalid_token_here'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertIn('error', data)
    
    @patch('accounts.api_views.id_token.verify_oauth2_token')
    def test_valid_token_creates_user_and_returns_jwt(self, mock_verify):
        mock_verify.return_value = {
            'email': 'newuser@example.com',
            'email_verified': True,
            'name': 'Test User',
            'sub': '1234567890',
        }
        
        self.assertFalse(User.objects.filter(email='newuser@example.com').exists())
        
        response = self.client.post(
            self.url,
            data=json.dumps({'id_token': 'valid_google_token'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertIn('access', data)
        self.assertIn('refresh', data)
        self.assertIn('role', data)
        self.assertEqual(data['email'], 'newuser@example.com')
        
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())
        user = User.objects.get(email='newuser@example.com')
        self.assertEqual(user.full_name, 'Test User')
        self.assertEqual(user.role, 'client')
        self.assertTrue(user.is_active)
    
    @patch('accounts.api_views.id_token.verify_oauth2_token')
    def test_existing_user_login_returns_jwt(self, mock_verify):
        existing_user = User.objects.create(
            email='existing@example.com',
            role='lawyer',
            is_active=True
        )
        
        mock_verify.return_value = {
            'email': 'existing@example.com',
            'email_verified': True,
            'name': 'Existing User',
            'sub': '9876543210',
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps({'id_token': 'valid_google_token'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['role'], 'lawyer')
        self.assertEqual(data['email'], 'existing@example.com')
        
        self.assertEqual(User.objects.filter(email='existing@example.com').count(), 1)
    
    @patch('accounts.api_views.id_token.verify_oauth2_token')
    def test_google_login_creates_audit_log(self, mock_verify):
        mock_verify.return_value = {
            'email': 'audituser@example.com',
            'email_verified': True,
            'name': 'Audit User',
            'sub': '1122334455',
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps({'id_token': 'valid_google_token'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        audit_log = AuditLog.objects.filter(action='google_login').first()
        self.assertIsNotNone(audit_log)
        self.assertEqual(audit_log.details['method'], 'google_identity_services')
        self.assertTrue(audit_log.details['created_new_user'])
    
    @patch('accounts.api_views.id_token.verify_oauth2_token')
    def test_unverified_email_returns_400(self, mock_verify):
        mock_verify.return_value = {
            'email': 'unverified@example.com',
            'email_verified': False,
            'name': 'Unverified User',
            'sub': '5566778899',
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps({'id_token': 'valid_google_token'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
    
    @patch('accounts.api_views.id_token.verify_oauth2_token')
    def test_no_email_returns_400(self, mock_verify):
        mock_verify.return_value = {
            'email_verified': True,
            'name': 'No Email User',
            'sub': '0011223344',
        }
        
        response = self.client.post(
            self.url,
            data=json.dumps({'id_token': 'valid_google_token'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
