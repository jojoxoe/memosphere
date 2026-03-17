from django.contrib import admin

from .models import ModerationFlag, UserProfile, Verification


class VerificationInline(admin.StackedInline):
    model = Verification
    extra = 0
    can_delete = False
    readonly_fields = ('reviewed_at',)


class ModerationFlagInline(admin.TabularInline):
    model = ModerationFlag
    extra = 0
    readonly_fields = ('created_at', 'updated_at', 'resolved_at')


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    extra = 0
    fk_name = 'user'
