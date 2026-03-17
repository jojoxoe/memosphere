from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Memory, UserProfile, Badge, MemoryChain
from rest_framework.test import APITestCase
from rest_framework import status


class MemoryModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            email='test@example.com'
        )
        # Profile is auto-created by signal, so just get it
        self.profile = UserProfile.objects.get(user=self.user)
    
    def test_memory_creation(self):
        """Test that a memory can be created"""
        memory = Memory.objects.create(
            title='Test Memory',
            description='This is a test memory',
            contributor=self.user,
            memory_type='story',
            location='Poblacion'
        )
        self.assertEqual(memory.title, 'Test Memory')
        self.assertFalse(memory.is_verified)
    
    def test_story_without_media(self):
        """Test that story type doesn't require media"""
        memory = Memory.objects.create(
            title='Text Story',
            description='Just a text story',
            contributor=self.user,
            memory_type='story',
            location='Poblacion'
        )
        self.assertEqual(memory.memory_type, 'story')
        self.assertFalse(memory.photo)


class MemoryAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.client = Client()
    
    def test_get_memories_unauthenticated(self):
        """Test that unauthenticated users can view verified memories"""
        response = self.client.get('/history/api/memories/')
        self.assertEqual(response.status_code, 200)
    
    def test_create_memory_authenticated(self):
        """Test that authenticated users can create memories"""
        self.client.login(username='testuser', password='testpass123')
        data = {
            'title': 'New Memory',
            'description': 'A new memory description',
            'memory_type': 'story',
            'location': 'Poblacion'
        }
        response = self.client.post('/history/api/memories/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class BadgeAwardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        # Profile is auto-created by signal, so just get it
        self.profile = UserProfile.objects.get(user=self.user)
    
    def test_first_memory_badge_awarded(self):
        """Test that first memory badge is awarded"""
        memory = Memory.objects.create(
            title='First Memory',
            description='My first memory',
            contributor=self.user,
            memory_type='story',
            location='Poblacion',
            is_verified=True
        )
        
        # Trigger signal manually in test
        from .signals import award_memory_badges
        award_memory_badges(Memory, memory, False)
        
        self.profile.refresh_from_db()
        badge_names = [badge.name for badge in self.profile.badges.all()]
        self.assertIn('First Memory', badge_names)

