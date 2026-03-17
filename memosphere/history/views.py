from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth.models import User

from .models import Badge, UserProfile, Memory, MemoryChain, Verification
from .serializers import (
    BadgeSerializer, UserProfileSerializer, MemorySerializer, 
    MemoryChainSerializer, VerificationSerializer, UserSerializer
)
from .forms import UserRegistrationForm, PasswordResetRequestForm, CustomSetPasswordForm
from .constants import PADRE_GARCIA_BARANGAYS


# Custom permission classes
class IsHistorianOrAdmin(permissions.BasePermission):
    """Allow only historians or admins to verify memories"""
    def has_permission(self, request, view):
        if request.user and request.user.is_authenticated:
            if request.user.is_staff or request.user.is_superuser:
                return True
            try:
                return request.user.userprofile.is_historian or request.user.userprofile.is_community_leader
            except UserProfile.DoesNotExist:
                return False
        return False


# ViewSets for API
class MemoryViewSet(viewsets.ModelViewSet):
    queryset = Memory.objects.all()
    serializer_class = MemorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        queryset = Memory.objects.all()
        # Non-authenticated users see only verified memories
        if not self.request.user.is_authenticated:
            queryset = queryset.filter(is_verified=True)
        # Authenticated users see verified memories + their own pending memories
        elif not (self.request.user.is_staff or 
                  (hasattr(self.request.user, 'userprofile') and self.request.user.userprofile.is_historian)):
            queryset = queryset.filter(
                models.Q(is_verified=True) | models.Q(contributor=self.request.user)
            )
        # Staff and historians see all memories
        
        # Filter by query parameters
        memory_type = self.request.query_params.get('type', None)
        location = self.request.query_params.get('location', None)
        year = self.request.query_params.get('year', None)
        contributor = self.request.query_params.get('contributor', None)
        
        if memory_type:
            queryset = queryset.filter(memory_type=memory_type)
        if location:
            queryset = queryset.filter(location__icontains=location)
        if year:
            queryset = queryset.filter(date__year=year)
        if contributor:
            queryset = queryset.filter(contributor__id=contributor)
        
        return queryset.order_by('-submitted_at')
    
    def perform_create(self, serializer):
        serializer.save(contributor=self.request.user)
    
    @action(detail=True, methods=['post'], permission_classes=[IsHistorianOrAdmin])
    def verify(self, request, pk=None):
        """Verify a memory (historians/admins only)"""
        memory = self.get_object()
        memory.is_verified = True
        memory.verified_at = timezone.now()
        memory.verified_by = request.user
        memory.save()
        
        # Create or update verification record
        verification, created = Verification.objects.update_or_create(
            memory=memory,
            defaults={
                'reviewer': request.user,
                'status': 'verified',
                'reviewed_at': timezone.now(),
                'notes': request.data.get('notes', '')
            }
        )
        
        return Response({'status': 'memory verified'})
    
    @action(detail=False, methods=['get'])
    def timeline(self, request):
        """Get memories for timeline view"""
        memories = self.get_queryset().filter(is_verified=True).order_by('date', 'submitted_at')
        serializer = self.get_serializer(memories, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def map_data(self, request):
        """Get memories with location data for map view"""
        memories = self.get_queryset().filter(
            is_verified=True,
            latitude__isnull=False,
            longitude__isnull=False
        )
        serializer = self.get_serializer(memories, many=True)
        return Response(serializer.data)


class MemoryChainViewSet(viewsets.ModelViewSet):
    queryset = MemoryChain.objects.all()
    serializer_class = MemoryChainSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class UserProfileViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    @action(detail=True, methods=['get'])
    def badges(self, request, pk=None):
        """Get user's badges"""
        profile = self.get_object()
        badges = profile.badges.all()
        serializer = BadgeSerializer(badges, many=True)
        return Response(serializer.data)


class VerificationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Verification.objects.all()
    serializer_class = VerificationSerializer
    permission_classes = [IsHistorianOrAdmin]
    
    def get_queryset(self):
        queryset = Verification.objects.all()
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by('-reviewed_at')


# Template views
def landing_page(request):
    return render(request, 'history/landing.html')

def memory_list(request):
    context = {
        'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY
    }
    return render(request, 'history/memory_list.html', context)

def memory_detail(request, pk):
    memory = get_object_or_404(Memory, pk=pk)
    context = {
        'memory': memory,
        'google_maps_api_key': settings.GOOGLE_MAPS_API_KEY
    }
    return render(request, 'history/memory_detail.html', context)

def memory_verify(request, pk):
    return render(request, 'history/memory_verify.html', {'pk': pk})

def memory_timeline(request):
    return render(request, 'history/timeline.html')

def memory_chain_list(request):
    return render(request, 'history/chain_list.html')

def memory_chain_detail(request, pk):
    chain = get_object_or_404(MemoryChain, pk=pk)
    return render(request, 'history/chain_detail.html', {'chain': chain})

def memory_map(request):
    return render(request, 'history/map.html')

def memory_carousel(request):
    return render(request, 'history/carousel.html')

def memory_audio(request, pk):
    memory = get_object_or_404(Memory, pk=pk)
    return render(request, 'history/audio.html', {'memory': memory})

def user_profile(request, pk):
    user = get_object_or_404(User, pk=pk)
    return render(request, 'history/profile.html', {'profile_user': user})

def user_badges(request, pk):
    user = get_object_or_404(User, pk=pk)
    return render(request, 'history/badges.html', {'profile_user': user})

# Authentication views
def user_register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create user profile (use get_or_create to avoid duplicates)
            UserProfile.objects.get_or_create(user=user)
            
            # Send verification email
            token = default_token_generator.make_token(user)
            uid = user.pk
            activation_link = request.build_absolute_uri(
                reverse('activate-account', kwargs={'uid': uid, 'token': token})
            )
            
            subject = 'Activate Your PADRE GARCIA Account'
            message = f'''Hello {user.first_name},

Thank you for registering with PADRE GARCIA!

Please click the link below to activate your account:
{activation_link}

If you did not create this account, please ignore this email.

Best regards,
PADRE GARCIA Team'''
            
            try:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
                messages.success(request, 'Account created! Please check your email to activate your account.')
            except Exception as e:
                messages.warning(request, f'Account created but email could not be sent. Please contact support.')
            
            return redirect('user-login')
    else:
        form = UserRegistrationForm()
    return render(request, 'history/register.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            next_url = request.GET.get('next', '/')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'history/login.html')

def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('/')

def activate_account(request, uid, token):
    """Activate user account via email verification link"""
    try:
        user = User.objects.get(pk=uid)
    except User.DoesNotExist:
        messages.error(request, 'Invalid activation link.')
        return redirect('user-login')
    
    if default_token_generator.check_token(user, token):
        if user.is_active:
            messages.info(request, 'Your account is already activated. You can log in.')
        else:
            user.is_active = True
            user.save()
            messages.success(request, 'Your account has been activated! You can now log in.')
    else:
        messages.error(request, 'Activation link is invalid or has expired.')
    
    return redirect('user-login')

def forgot_password(request):
    """Handle password reset request"""
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.get(email=email)
            
            # Generate password reset token
            token = default_token_generator.make_token(user)
            uid = user.pk
            reset_link = request.build_absolute_uri(
                reverse('password-reset-confirm', kwargs={'uid': uid, 'token': token})
            )
            
            subject = 'Reset Your PADRE GARCIA Password'
            message = f'''Hello {user.first_name},

We received a request to reset your password for your PADRE GARCIA account.

Click the link below to reset your password:
{reset_link}

If you did not request a password reset, please ignore this email. Your password will remain unchanged.

This link will expire in 3 days.

Best regards,
PADRE GARCIA Team'''
            
            try:
                send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
                messages.success(request, 'Password reset link has been sent to your email.')
                return redirect('user-login')
            except Exception as e:
                messages.error(request, 'Failed to send email. Please try again later.')
    else:
        form = PasswordResetRequestForm()
    
    return render(request, 'history/forgot_password.html', {'form': form})

def password_reset_confirm(request, uid, token):
    """Handle password reset confirmation"""
    try:
        user = User.objects.get(pk=uid)
    except User.DoesNotExist:
        messages.error(request, 'Invalid reset link.')
        return redirect('user-login')
    
    if not default_token_generator.check_token(user, token):
        messages.error(request, 'Reset link is invalid or has expired.')
        return redirect('user-login')
    
    if request.method == 'POST':
        form = CustomSetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your password has been reset successfully! You can now log in.')
            return redirect('user-login')
    else:
        form = CustomSetPasswordForm(user)
    
    return render(request, 'history/password_reset_confirm.html', {'form': form})

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def get_barangays(request):
    """API endpoint to get list of barangays in Padre Garcia"""
    return Response({'barangays': PADRE_GARCIA_BARANGAYS})