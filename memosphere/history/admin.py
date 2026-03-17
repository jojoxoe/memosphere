from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html

from .admin_actions import (
    flag_selected_memories,
    reject_selected_memories,
    resolve_selected_flags,
    revert_selected_verifications,
    verify_selected_memories,
)
from .admin_filters import MediaPresenceFilter, RecentSubmissionFilter
from .admin_inlines import ModerationFlagInline, UserProfileInline, VerificationInline
from .models import AdminAuditLog, Badge, Memory, MemoryChain, ModerationFlag, UserProfile, Verification


class UserProfileRoleFilter(admin.SimpleListFilter):
    title = 'profile role'
    parameter_name = 'profile_role'

    def lookups(self, request, model_admin):
        return [
            ('historian', 'Historian'),
            ('leader', 'Community Leader'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'historian':
            return queryset.filter(userprofile__is_historian=True)
        if self.value() == 'leader':
            return queryset.filter(userprofile__is_community_leader=True)
        return queryset


class CustomUserAdmin(DjangoUserAdmin):
    inlines = [UserProfileInline]
    list_display = ('username', 'email', 'is_staff', 'is_active', 'is_historian', 'is_community_leader', 'date_joined')
    list_filter = DjangoUserAdmin.list_filter + (UserProfileRoleFilter,)

    def is_historian(self, obj):
        return getattr(obj, 'userprofile', None) and obj.userprofile.is_historian
    is_historian.boolean = True

    def is_community_leader(self, obj):
        return getattr(obj, 'userprofile', None) and obj.userprofile.is_community_leader
    is_community_leader.boolean = True


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_historian', 'is_community_leader', 'badge_count')
    list_filter = ('is_historian', 'is_community_leader')
    search_fields = ('user__username', 'user__email')
    filter_horizontal = ('badges',)

    def badge_count(self, obj):
        return obj.badges.count()

    def save_model(self, request, obj, form, change):
        role_change = False
        if change:
            previous = UserProfile.objects.get(pk=obj.pk)
            role_change = (
                previous.is_historian != obj.is_historian or
                previous.is_community_leader != obj.is_community_leader
            )
        super().save_model(request, obj, form, change)
        if role_change:
            AdminAuditLog.objects.create(
                actor=request.user,
                action='role_change',
                model_name=obj._meta.label,
                object_id=obj.pk,
                object_repr=str(obj),
                metadata={
                    'is_historian': obj.is_historian,
                    'is_community_leader': obj.is_community_leader,
                },
            )

@admin.register(Memory)
class MemoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'contributor', 'memory_type', 'location', 'is_verified', 'has_media', 'submitted_at')
    list_filter = ('is_verified', 'memory_type', RecentSubmissionFilter, MediaPresenceFilter)
    search_fields = ('title', 'description', 'location', 'contributor__username')
    readonly_fields = ('submitted_at', 'verified_at', 'photo_preview', 'audio_preview', 'video_preview')
    date_hierarchy = 'submitted_at'
    inlines = [VerificationInline, ModerationFlagInline]
    actions = [
        verify_selected_memories,
        reject_selected_memories,
        revert_selected_verifications,
        flag_selected_memories,
    ]
    
    fieldsets = (
        ('Memory Information', {
            'fields': ('title', 'description', 'memory_type', 'contributor')
        }),
        ('Location', {
            'fields': ('location', 'latitude', 'longitude', 'date')
        }),
        ('Media Files', {
            'fields': ('photo', 'photo_preview', 'audio', 'audio_preview', 'video', 'video_preview'),
            'description': 'Preview and manage uploaded media files'
        }),
        ('Verification', {
            'fields': ('is_verified', 'verified_by', 'verified_at', 'submitted_at'),
            'classes': ('collapse',)
        }),
    )
    
    def has_media(self, obj):
        """Show if memory has any media files"""
        media_icons = []
        if obj.photo:
            media_icons.append('📷')
        if obj.audio:
            media_icons.append('🎤')
        if obj.video:
            media_icons.append('🎬')
        return ' '.join(media_icons) if media_icons else '📝'
    has_media.short_description = 'Media'
    
    def photo_preview(self, obj):
        """Display photo preview in admin"""
        if obj.photo:
            return format_html(
                '<img src="{}" style="max-width: 400px; max-height: 300px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);" />'
                '<br><br><a href="{}" target="_blank" class="button">Open Full Size</a>',
                obj.photo.url,
                obj.photo.url
            )
        return format_html('<span style="color: #999;">No photo uploaded</span>')
    photo_preview.short_description = 'Photo Preview'
    
    def audio_preview(self, obj):
        """Display audio player in admin"""
        if obj.audio:
            return format_html(
                '<audio controls style="width: 100%; max-width: 400px;">'
                '<source src="{}" type="audio/mpeg">'
                'Your browser does not support audio playback.'
                '</audio>'
                '<br><br><a href="{}" target="_blank" class="button">Download Audio</a>',
                obj.audio.url,
                obj.audio.url
            )
        return format_html('<span style="color: #999;">No audio uploaded</span>')
    audio_preview.short_description = 'Audio Player'
    
    def video_preview(self, obj):
        """Display video player in admin"""
        if obj.video:
            return format_html(
                '<video controls style="max-width: 400px; max-height: 300px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">'
                '<source src="{}" type="video/mp4">'
                'Your browser does not support video playback.'
                '</video>'
                '<br><br><a href="{}" target="_blank" class="button">Download Video</a>',
                obj.video.url,
                obj.video.url
            )
        return format_html('<span style="color: #999;">No video uploaded</span>')
    video_preview.short_description = 'Video Player'
    
    def save_model(self, request, obj, form, change):
        if obj.is_verified and not obj.verified_by:
            obj.verified_by = request.user
        if obj.is_verified and not obj.verified_at:
            from django.utils import timezone
            obj.verified_at = timezone.now()
        super().save_model(request, obj, form, change)
        AdminAuditLog.objects.create(
            actor=request.user,
            action='update',
            model_name=obj._meta.label,
            object_id=obj.pk,
            object_repr=str(obj),
            metadata={'is_verified': obj.is_verified},
        )

@admin.register(MemoryChain)
class MemoryChainAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name', 'description')
    filter_horizontal = ('memories',)

@admin.register(Verification)
class VerificationAdmin(admin.ModelAdmin):
    list_display = ('memory', 'status', 'reviewer', 'reviewed_at')
    list_filter = ('status', 'reviewed_at')
    search_fields = ('memory__title', 'reviewer__username')
    readonly_fields = ('reviewed_at',)
    actions = ['mark_verified', 'mark_rejected', 'mark_pending']

    def _sync_memory(self, request, verification, status):
        from django.utils import timezone

        verification.status = status
        verification.reviewer = request.user
        verification.reviewed_at = timezone.now()
        verification.save(update_fields=['status', 'reviewer', 'reviewed_at'])

        memory = verification.memory
        memory.is_verified = (status == 'verified')
        memory.verified_by = request.user if status in ('verified', 'rejected') else None
        memory.verified_at = timezone.now() if status in ('verified', 'rejected') else None
        memory.save(update_fields=['is_verified', 'verified_by', 'verified_at'])

        action_map = {'verified': 'verify', 'rejected': 'reject', 'pending': 'revert'}
        AdminAuditLog.objects.create(
            actor=request.user,
            action=action_map[status],
            model_name=verification._meta.label,
            object_id=verification.pk,
            object_repr=str(verification),
            metadata={'memory_id': memory.pk, 'status': status},
        )

    def mark_verified(self, request, queryset):
        for verification in queryset:
            self._sync_memory(request, verification, 'verified')
        self.message_user(request, f'{queryset.count()} verification records marked as verified.')

    def mark_rejected(self, request, queryset):
        for verification in queryset:
            self._sync_memory(request, verification, 'rejected')
        self.message_user(request, f'{queryset.count()} verification records marked as rejected.')

    def mark_pending(self, request, queryset):
        for verification in queryset:
            self._sync_memory(request, verification, 'pending')
        self.message_user(request, f'{queryset.count()} verification records reset to pending.')

    mark_verified.short_description = 'Mark selected as verified'
    mark_rejected.short_description = 'Mark selected as rejected'
    mark_pending.short_description = 'Reset selected to pending'


@admin.register(ModerationFlag)
class ModerationFlagAdmin(admin.ModelAdmin):
    list_display = ('memory', 'reason', 'status', 'flagged_by', 'assigned_to', 'created_at', 'resolved_at')
    list_filter = ('status', 'reason', 'created_at')
    search_fields = ('memory__title', 'notes', 'flagged_by__username', 'assigned_to__username')
    readonly_fields = ('created_at', 'updated_at', 'resolved_at')
    actions = [resolve_selected_flags]

    def save_model(self, request, obj, form, change):
        from django.utils import timezone

        if not obj.flagged_by and request.user.is_authenticated:
            obj.flagged_by = request.user
        if obj.status == 'resolved' and not obj.resolved_at:
            obj.resolved_at = timezone.now()
            if not obj.resolved_by and request.user.is_authenticated:
                obj.resolved_by = request.user
        super().save_model(request, obj, form, change)
        AdminAuditLog.objects.create(
            actor=request.user,
            action='resolve_flag' if obj.status == 'resolved' else 'update',
            model_name=obj._meta.label,
            object_id=obj.pk,
            object_repr=str(obj),
            metadata={'status': obj.status, 'memory_id': obj.memory_id},
        )


@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor', 'action', 'model_name', 'object_id', 'object_repr')
    list_filter = ('action', 'model_name', 'created_at')
    search_fields = ('actor__username', 'object_repr', 'model_name')
    readonly_fields = ('actor', 'action', 'model_name', 'object_id', 'object_repr', 'metadata', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
