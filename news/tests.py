from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core import mail
from unittest.mock import patch, MagicMock
from rest_framework.test import APIClient
from rest_framework import status

from .models import Publisher, Article, Newsletter

User = get_user_model()


class UserModelTests(TestCase):
    def setUp(self):
        self.reader = User.objects.create_user(
            username='reader1',
            email='reader1@test.com',
            password='testpass123',
            role=User.Role.READER
        )
        self.editor = User.objects.create_user(
            username='editor1',
            email='editor1@test.com',
            password='testpass123',
            role=User.Role.EDITOR
        )
        self.journalist = User.objects.create_user(
            username='journalist1',
            email='journalist1@test.com',
            password='testpass123',
            role=User.Role.JOURNALIST
        )
    
    def test_user_creation_with_reader_role(self):
        self.assertEqual(self.reader.role, User.Role.READER)
        self.assertTrue(self.reader.is_reader)
        self.assertFalse(self.reader.is_editor)
        self.assertFalse(self.reader.is_journalist)
    
    def test_user_creation_with_editor_role(self):
        self.assertEqual(self.editor.role, User.Role.EDITOR)
        self.assertTrue(self.editor.is_editor)
        self.assertFalse(self.editor.is_reader)
        self.assertFalse(self.editor.is_journalist)
    
    def test_user_creation_with_journalist_role(self):
        self.assertEqual(self.journalist.role, User.Role.JOURNALIST)
        self.assertTrue(self.journalist.is_journalist)
        self.assertFalse(self.journalist.is_reader)
        self.assertFalse(self.journalist.is_editor)
    
    def test_user_group_assignment(self):
        from django.contrib.auth.models import Group
        
        Group.objects.get_or_create(name='READERs')
        Group.objects.get_or_create(name='EDITORs')
        Group.objects.get_or_create(name='JOURNALISTs')
        
        self.reader.save()
        self.editor.save()
        self.journalist.save()
        
        self.assertTrue(self.reader.groups.filter(name='READERs').exists())
        self.assertTrue(self.editor.groups.filter(name='EDITORs').exists())
        self.assertTrue(self.journalist.groups.filter(name='JOURNALISTs').exists())


class PublisherModelTests(TestCase):
    def setUp(self):
        self.publisher = Publisher.objects.create(
            name='Test Publisher',
            description='A test publisher'
        )
        self.editor = User.objects.create_user(
            username='editor1',
            email='editor1@test.com',
            password='testpass123',
            role=User.Role.EDITOR
        )
        self.journalist = User.objects.create_user(
            username='journalist1',
            email='journalist1@test.com',
            password='testpass123',
            role=User.Role.JOURNALIST
        )
    
    def test_publisher_creation(self):
        self.assertEqual(str(self.publisher), 'Test Publisher')
        self.assertEqual(self.publisher.name, 'Test Publisher')
    
    def test_publisher_editor_relationship(self):
        self.publisher.editors.add(self.editor)
        self.assertIn(self.editor, self.publisher.editors.all())
        self.assertIn(self.publisher, self.editor.publishers_editing.all())
    
    def test_publisher_journalist_relationship(self):
        self.publisher.journalists.add(self.journalist)
        self.assertIn(self.journalist, self.publisher.journalists.all())
        self.assertIn(self.publisher, self.journalist.publishers_writing.all())


class ArticleModelTests(TestCase):
    def setUp(self):
        self.journalist = User.objects.create_user(
            username='journalist1',
            email='journalist1@test.com',
            password='testpass123',
            role=User.Role.JOURNALIST
        )
        self.editor = User.objects.create_user(
            username='editor1',
            email='editor1@test.com',
            password='testpass123',
            role=User.Role.EDITOR
        )
        self.publisher = Publisher.objects.create(
            name='Test Publisher',
            description='A test publisher'
        )
        self.article = Article.objects.create(
            title='Test Article',
            content='This is a test article.',
            author=self.journalist,
            publisher=self.publisher
        )
    
    def test_article_creation(self):
        self.assertEqual(str(self.article), 'Test Article')
        self.assertEqual(self.article.author, self.journalist)
        self.assertEqual(self.article.publisher, self.publisher)
        self.assertFalse(self.article.is_approved)
    
    def test_article_approval_workflow(self):
        self.assertFalse(self.article.is_approved)
        self.assertIsNone(self.article.approved_by)
        
        self.article.is_approved = True
        self.article.approved_by = self.editor
        self.article.save()
        
        self.assertTrue(self.article.is_approved)
        self.assertEqual(self.article.approved_by, self.editor)
    
    def test_independent_article(self):
        independent_article = Article.objects.create(
            title='Independent Article',
            content='This is an independent article.',
            author=self.journalist,
            publisher=None
        )
        self.assertTrue(independent_article.is_independent)
        self.assertIsNone(independent_article.publisher)


class ArticleViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.reader = User.objects.create_user(
            username='reader1',
            email='reader1@test.com',
            password='testpass123',
            role=User.Role.READER
        )
        self.journalist = User.objects.create_user(
            username='journalist1',
            email='journalist1@test.com',
            password='testpass123',
            role=User.Role.JOURNALIST
        )
        self.editor = User.objects.create_user(
            username='editor1',
            email='editor1@test.com',
            password='testpass123',
            role=User.Role.EDITOR
        )
        self.publisher = Publisher.objects.create(name='Test Publisher')
        self.article = Article.objects.create(
            title='Test Article',
            content='Test content',
            author=self.journalist,
            publisher=self.publisher,
            is_approved=True
        )
        self.pending_article = Article.objects.create(
            title='Pending Article',
            content='Pending content',
            author=self.journalist,
            publisher=self.publisher,
            is_approved=False
        )
    
    def test_article_list_view(self):
        response = self.client.get(reverse('news:article_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Article')
        self.assertNotContains(response, 'Pending Article')
    
    def test_article_detail_view_public(self):
        response = self.client.get(reverse('news:article_detail', args=[self.article.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Article')
    
    def test_article_create_view_requires_login(self):
        response = self.client.get(reverse('news:article_create'))
        self.assertRedirects(response, f"{reverse('news:login')}?next={reverse('news:article_create')}")
    
    def test_article_create_view_requires_journalist(self):
        self.client.login(username='reader1', password='testpass123')
        response = self.client.get(reverse('news:article_create'))
        self.assertEqual(response.status_code, 403)
    
    def test_journalist_can_create_article(self):
        self.client.login(username='journalist1', password='testpass123')
        response = self.client.get(reverse('news:article_create'))
        self.assertEqual(response.status_code, 200)
    
    def test_pending_articles_view_requires_editor(self):
        self.client.login(username='reader1', password='testpass123')
        response = self.client.get(reverse('news:pending_articles'))
        self.assertRedirects(response, reverse('news:home'))
    
    def test_editor_can_view_pending_articles(self):
        self.client.login(username='editor1', password='testpass123')
        response = self.client.get(reverse('news:pending_articles'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pending Article')


class APITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.reader = User.objects.create_user(
            username='reader1',
            email='reader1@test.com',
            password='testpass123',
            role=User.Role.READER
        )
        self.journalist = User.objects.create_user(
            username='journalist1',
            email='journalist1@test.com',
            password='testpass123',
            role=User.Role.JOURNALIST
        )
        self.publisher = Publisher.objects.create(name='Test Publisher')
        self.publisher.journalists.add(self.journalist)
        self.reader.publisher_subscriptions.add(self.publisher)
        
        self.article = Article.objects.create(
            title='Test Article',
            content='Test content',
            author=self.journalist,
            publisher=self.publisher,
            is_approved=True
        )
    
    def test_unauthenticated_api_access_fails(self):
        response = self.client.get(reverse('api:subscribed_articles'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_subscribed_articles_endpoint(self):
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('api:subscribed_articles'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['title'], 'Test Article')
    
    def test_publisher_articles_endpoint(self):
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('api:publisher_articles', args=[self.publisher.pk]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_journalist_articles_endpoint(self):
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('api:journalist_articles', args=[self.journalist.pk]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
    
    def test_unsubscribed_content_not_returned(self):
        other_publisher = Publisher.objects.create(name='Other Publisher')
        other_article = Article.objects.create(
            title='Other Article',
            content='Other content',
            author=self.journalist,
            publisher=other_publisher,
            is_approved=True
        )
        
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('api:subscribed_articles'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertNotEqual(response.data['results'][0]['title'], 'Other Article')
    
    def test_api_pagination(self):
        for i in range(25):
            Article.objects.create(
                title=f'Article {i}',
                content=f'Content {i}',
                author=self.journalist,
                publisher=self.publisher,
                is_approved=True
            )
        
        self.client.force_authenticate(user=self.reader)
        response = self.client.get(reverse('api:subscribed_articles'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('count', response.data)
        self.assertIn('next', response.data)
        self.assertIn('previous', response.data)
        self.assertEqual(len(response.data['results']), 20)


class IntegrationTests(TestCase):
    def setUp(self):
        self.journalist = User.objects.create_user(
            username='journalist1',
            email='journalist1@test.com',
            password='testpass123',
            role=User.Role.JOURNALIST
        )
        self.reader = User.objects.create_user(
            username='reader1',
            email='reader1@test.com',
            password='testpass123',
            role=User.Role.READER
        )
        self.editor = User.objects.create_user(
            username='editor1',
            email='editor1@test.com',
            password='testpass123',
            role=User.Role.EDITOR
        )
        self.publisher = Publisher.objects.create(name='Test Publisher')
        self.publisher.journalists.add(self.journalist)
        self.reader.publisher_subscriptions.add(self.publisher)
        self.reader.journalist_subscriptions.add(self.journalist)
        
        self.article = Article.objects.create(
            title='Test Article',
            content='Test content',
            author=self.journalist,
            publisher=self.publisher,
            is_approved=False
        )
    
    @patch('news.signals.send_mail')
    def test_email_sent_on_approval(self, mock_send_mail):
        mock_send_mail.return_value = True
        
        self.article.is_approved = True
        self.article.approved_by = self.editor
        self.article.save()
        
        from django.conf import settings
        settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    
    @patch('news.signals.requests.post')
    def test_twitter_post_on_approval(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'id': '123'}
        mock_post.return_value = mock_response
        
        self.article.is_approved = True
        self.article.approved_by = self.editor
        self.article.save()


class SubscriptionTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.reader = User.objects.create_user(
            username='reader1',
            email='reader1@test.com',
            password='testpass123',
            role=User.Role.READER
        )
        self.journalist = User.objects.create_user(
            username='journalist1',
            email='journalist1@test.com',
            password='testpass123',
            role=User.Role.JOURNALIST
        )
        self.publisher = Publisher.objects.create(name='Test Publisher')
    
    def test_subscribe_to_publisher(self):
        self.client.login(username='reader1', password='testpass123')
        response = self.client.get(
            reverse('news:subscribe_publisher', args=[self.publisher.pk]) + '?action=subscribe'
        )
        self.assertRedirects(response, reverse('news:dashboard'))
        self.assertIn(self.publisher, self.reader.publisher_subscriptions.all())
    
    def test_unsubscribe_from_publisher(self):
        self.reader.publisher_subscriptions.add(self.publisher)
        self.client.login(username='reader1', password='testpass123')
        response = self.client.get(
            reverse('news:subscribe_publisher', args=[self.publisher.pk]) + '?action=unsubscribe'
        )
        self.assertRedirects(response, reverse('news:dashboard'))
        self.assertNotIn(self.publisher, self.reader.publisher_subscriptions.all())
    
    def test_subscribe_to_journalist(self):
        self.client.login(username='reader1', password='testpass123')
        response = self.client.get(
            reverse('news:subscribe_journalist', args=[self.journalist.pk]) + '?action=subscribe'
        )
        self.assertRedirects(response, reverse('news:dashboard'))
        self.assertIn(self.journalist, self.reader.journalist_subscriptions.all())
