from django.test import TestCase, Client
from django.contrib.auth.models import User
import json


class AuthenticationTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_register_and_login_flow(self):
        # 1. Test registration
        payload = {
            'username': 'johndoe',
            'email': 'john@example.com',
            'full_name': 'John Doe',
            'password': 'SecurePassword123!',
            'confirm_password': 'SecurePassword123!',
            'department': 'Facilities',
            'phone': '1234567890'
        }
        res = self.client.post('/api/auth/register/', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data['user']['username'], 'johndoe')
        self.assertEqual(data['user']['role'], 'user')

        # 2. Test /api/auth/me/
        res = self.client.get('/api/auth/me/')
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()['authenticated'])
        self.assertEqual(res.json()['user']['username'], 'johndoe')

        # 3. Test logout
        res = self.client.post('/api/auth/logout/')
        self.assertEqual(res.status_code, 200)

        # 4. Verify logged out
        res = self.client.get('/api/auth/me/')
        self.assertFalse(res.json()['authenticated'])

        # 5. Test login
        login_payload = {
            'username': 'johndoe',
            'password': 'SecurePassword123!'
        }
        res = self.client.post('/api/auth/login/', data=json.dumps(login_payload), content_type='application/json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['user']['username'], 'johndoe')
