from django.test import TestCase, Client
from django.contrib.auth.models import User
from complaints.models import Category, Complaint
from incidents.models import Incident
import json


class IncidentIntelligenceTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(username='superadmin', password='Password123!', email='super@test.com')
        self.cat = Category.objects.create(name='Internet / Network')
        self.complaint1 = Complaint.objects.create(
            user=self.admin, title='Network offline in block B', description='Wi-Fi failure',
            category=self.cat, location='Block B Lab 1'
        )
        self.complaint2 = Complaint.objects.create(
            user=self.admin, title='Slow internet speed', description='High packet loss',
            category=self.cat, location='Block B Lab 2'
        )

    def test_create_incident_and_link_complaint(self):
        self.client.login(username='superadmin', password='Password123!')

        # 1. Create incident
        payload = {
            'title': 'Outage in Block B',
            'category_id': self.cat.id,
            'description': 'Main router power supply failed',
            'location': 'Block B',
            'severity': 'critical',
        }
        res = self.client.post('/api/incidents/', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(res.status_code, 201)
        inc_id = res.json()['incident']['id']

        # 2. Link complaint to incident
        link_res = self.client.post(
            f'/api/incidents/{inc_id}/link/',
            data=json.dumps({'complaint_id': self.complaint1.id, 'action': 'link'}),
            content_type='application/json'
        )
        self.assertEqual(link_res.status_code, 200)
        self.complaint1.refresh_from_db()
        self.assertEqual(self.complaint1.incident_id, inc_id)

        # 3. Test suggestions
        sug_res = self.client.get(f'/api/incidents/{inc_id}/suggest/')
        self.assertEqual(sug_res.status_code, 200)
        suggestions = sug_res.json()['suggestions']
        self.assertTrue(any(s['id'] == self.complaint2.id for s in suggestions))
