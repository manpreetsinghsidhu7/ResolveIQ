from django.test import TestCase, Client
from django.contrib.auth.models import User
from complaints.models import Category, Complaint, Feedback
import json


class ResolutionVerificationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='alice', password='Password123!', email='alice@test.com')
        self.admin = User.objects.create_superuser(username='admin_boss', password='Password123!', email='boss@test.com')
        self.cat = Category.objects.create(name='Plumbing')

        # Create a resolved complaint
        self.complaint = Complaint.objects.create(
            user=self.user,
            title='Leaky tap in restroom',
            description='Water leaking from sink tap.',
            category=self.cat,
            location='Floor 1 Restroom',
            status='resolved'
        )

    def test_user_confirm_resolution(self):
        self.client.login(username='alice', password='Password123!')
        res = self.client.post(
            f'/api/notifications/verify/{self.complaint.reference_number}/',
            data=json.dumps({'action': 'confirm'}),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.status, 'closed')
        self.assertTrue(self.complaint.resolution_verified)

    def test_user_reject_resolution(self):
        self.client.login(username='alice', password='Password123!')
        res = self.client.post(
            f'/api/notifications/verify/{self.complaint.reference_number}/',
            data=json.dumps({'action': 'reject', 'reason': 'Tap is still leaking slowly.'}),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.status, 'reopened')
        self.assertFalse(self.complaint.resolution_verified)
        self.assertEqual(self.complaint.resolution_rejected_reason, 'Tap is still leaking slowly.')

    def test_user_feedback(self):
        # First close the complaint
        self.complaint.status = 'closed'
        self.complaint.save()

        self.client.login(username='alice', password='Password123!')
        res = self.client.post(
            f'/api/notifications/feedback/{self.complaint.reference_number}/',
            data=json.dumps({'rating': 5, 'comments': 'Quick and professional work.'}),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(Feedback.objects.filter(complaint=self.complaint).exists())
