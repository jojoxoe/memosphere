from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Memory, Badge, UserProfile


@receiver(post_save, sender=Memory)
def award_memory_badges(sender, instance, created, **kwargs):
    """Automatically award badges when memories are verified"""
    if instance.is_verified and instance.contributor:
        try:
            user_profile = instance.contributor.userprofile
        except UserProfile.DoesNotExist:
            # Create profile if it doesn't exist
            user_profile = UserProfile.objects.create(user=instance.contributor)
        
        # Count verified memories
        verified_count = Memory.objects.filter(
            contributor=instance.contributor,
            is_verified=True
        ).count()
        
        # Award "First Memory" badge
        if verified_count == 1:
            badge, _ = Badge.objects.get_or_create(
                name="First Memory",
                defaults={
                    'description': 'Successfully submitted and verified your first memory'
                }
            )
            if not user_profile.badges.filter(id=badge.id).exists():
                user_profile.badges.add(badge)
        
        # Award "Memory Keeper" badge (5 verified memories)
        if verified_count == 5:
            badge, _ = Badge.objects.get_or_create(
                name="Memory Keeper",
                defaults={
                    'description': 'Contributed 5 verified memories to the community'
                }
            )
            if not user_profile.badges.filter(id=badge.id).exists():
                user_profile.badges.add(badge)
        
        # Award "Heritage Guardian" badge (10 verified memories)
        if verified_count == 10:
            badge, _ = Badge.objects.get_or_create(
                name="Heritage Guardian",
                defaults={
                    'description': 'Contributed 10 verified memories - a true guardian of our heritage'
                }
            )
            if not user_profile.badges.filter(id=badge.id).exists():
                user_profile.badges.add(badge)
        
        # Award "Legendary Contributor" badge (25 verified memories)
        if verified_count == 25:
            badge, _ = Badge.objects.get_or_create(
                name="Legendary Contributor",
                defaults={
                    'description': 'Amazing! 25 verified memories preserved for future generations'
                }
            )
            if not user_profile.badges.filter(id=badge.id).exists():
                user_profile.badges.add(badge)
        
        # Award type-specific badges
        if instance.memory_type == 'photo':
            photo_count = Memory.objects.filter(
                contributor=instance.contributor,
                is_verified=True,
                memory_type='photo'
            ).count()
            
            if photo_count == 5:
                badge, _ = Badge.objects.get_or_create(
                    name="Photographer",
                    defaults={
                        'description': 'Shared 5 verified photo memories'
                    }
                )
                if not user_profile.badges.filter(id=badge.id).exists():
                    user_profile.badges.add(badge)
        
        elif instance.memory_type == 'audio':
            audio_count = Memory.objects.filter(
                contributor=instance.contributor,
                is_verified=True,
                memory_type='audio'
            ).count()
            
            if audio_count == 5:
                badge, _ = Badge.objects.get_or_create(
                    name="Storyteller",
                    defaults={
                        'description': 'Preserved 5 oral history recordings'
                    }
                )
                if not user_profile.badges.filter(id=badge.id).exists():
                    user_profile.badges.add(badge)
        
        elif instance.memory_type == 'video':
            video_count = Memory.objects.filter(
                contributor=instance.contributor,
                is_verified=True,
                memory_type='video'
            ).count()
            
            if video_count == 3:
                badge, _ = Badge.objects.get_or_create(
                    name="Videographer",
                    defaults={
                        'description': 'Contributed 3 verified video memories'
                    }
                )
                if not user_profile.badges.filter(id=badge.id).exists():
                    user_profile.badges.add(badge)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Automatically create UserProfile when a new User is created"""
    if created:
        UserProfile.objects.get_or_create(user=instance)
