from django.test import TestCase, Client
from django.contrib.auth.models import User
from complaints.models import Category, Complaint, ComplaintActivity
import json


class ComplaintManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='user1', password='Password123!', email='u1@test.com')
        self.admin = User.objects.create_superuser(username='admin1', password='Password123!', email='admin@test.com')
        self.category = Category.objects.create(name='Internet / Network', default_priority='high')

    def test_create_and_manage_complaint(self):
        self.client.login(username='user1', password='Password123!')

        # 1. Submit complaint
        payload = {
            'title': 'Wi-Fi not working in Lab 4',
            'description': 'The wireless connection drops every 5 minutes in Lab 4.',
            'category': self.category.id,
            'location': 'Lab 4, Science Block',
            'severity': 'high',
        }
        res = self.client.post('/api/complaints/', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(res.status_code, 201)
        data = res.json()
        ref = data['complaint']['reference_number']
        self.assertTrue(ref.startswith('REQ-'))
        self.assertEqual(data['complaint']['status'], 'submitted')
        self.assertEqual(data['complaint']['priority'], 'high')

        # 2. Activity created
        activities = data['complaint']['activities']
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities[0]['action'], 'Submitted')

        # 3. User lists own complaints
        res = self.client.get('/api/complaints/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()['complaints']), 1)

        # 4. Switch to admin to update status
        self.client.login(username='admin1', password='Password123!')
        res = self.client.post(
            f'/api/complaints/{ref}/status/',
            data=json.dumps({'status': 'in_progress', 'notes': 'Technician dispatched'}),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['complaint']['status'], 'in_progress')
