from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# API Router
router = DefaultRouter()
router.register(r'api/memories', views.MemoryViewSet, basename='memory')
router.register(r'api/chains', views.MemoryChainViewSet, basename='memorychain')
router.register(r'api/profiles', views.UserProfileViewSet, basename='userprofile')
router.register(r'api/verifications', views.VerificationViewSet, basename='verification')

urlpatterns = [
	# Include API routes
	path('', include(router.urls)),
	
	# Authentication URLs
	path('register/', views.user_register, name='user-register'),
	path('login/', views.user_login, name='user-login'),
	path('logout/', views.user_logout, name='user-logout'),
	path('activate/<int:uid>/<str:token>/', views.activate_account, name='activate-account'),
	path('forgot-password/', views.forgot_password, name='forgot-password'),
	path('password-reset/<int:uid>/<str:token>/', views.password_reset_confirm, name='password-reset-confirm'),
	
	# Utility API
	path('api/barangays/', views.get_barangays, name='get-barangays'),
	
	# Template views for frontend
	# Memory Submission Module
	path('memories/', views.memory_list, name='memory-list'),              # List all memories / submit new
	path('memories/<int:pk>/', views.memory_detail, name='memory-detail'), # View, update, or delete a memory
	path('memories/<int:pk>/verify/', views.memory_verify, name='memory-verify'), # Verify a memory

	# Timeline Module
	path('timeline/', views.memory_timeline, name='memory-timeline'),      # Browse verified memories

	# Memory Chain Module
	path('chains/', views.memory_chain_list, name='memory-chain-list'),    # List or create memory chains
	path('chains/<int:pk>/', views.memory_chain_detail, name='memory-chain-detail'), # View a memory chain

	# Visualization Module
	path('map/', views.memory_map, name='memory-map'),                     # Interactive map
	path('carousel/', views.memory_carousel, name='memory-carousel'),      # Photo carousel
	path('audio/<int:pk>/', views.memory_audio, name='memory-audio'),      # Play audio memory

	# User/Profile/Badges
	path('users/<int:pk>/', views.user_profile, name='user-profile'),      # User profile
	path('users/<int:pk>/badges/', views.user_badges, name='user-badges'), # User badges
]