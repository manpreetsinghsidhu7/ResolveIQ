from django.test import TestCase, Client
from django.contrib.auth.models import User
from complaints.models import Category
from knowledge.models import KnowledgeArticle
import json


class KnowledgeBaseTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_superuser(username='superadmin', password='Password123!', email='super@test.com')
        self.cat = Category.objects.create(name='Technical Issues')

    def test_article_crud_and_suggest(self):
        self.client.login(username='superadmin', password='Password123!')

        # 1. Create article
        payload = {
            'title': 'Projector Signal Lost Troubleshooting',
            'category_id': self.cat.id,
            'problem_description': 'Projector shows blue screen or no signal.',
            'root_cause': 'Loose HDMI port or input source mismatch.',
            'resolution_steps': '1. Check HDMI\n2. Switch input source\n3. Restart unit',
            'preventive_recommendations': 'Secure cables with strain relief.',
            'is_published': True
        }
        res = self.client.post('/api/knowledge/', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(res.status_code, 201)
        art_id = res.json()['article']['id']

        # 2. View article & check views increment
        res = self.client.get(f'/api/knowledge/{art_id}/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['article']['views_count'], 1)

        # 3. Suggest articles
        sug_res = self.client.get('/api/knowledge/suggest/?q=Projector')
        self.assertEqual(sug_res.status_code, 200)
        self.assertEqual(len(sug_res.json()['suggestions']), 1)
