from django.utils import timezone

from .models import AdminAuditLog, ModerationFlag, Verification


def _log_action(request, action, obj, metadata=None):
    AdminAuditLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action,
        model_name=obj._meta.label,
        object_id=obj.pk,
        object_repr=str(obj),
        metadata=metadata or {},
    )


def verify_selected_memories(modeladmin, request, queryset):
    processed = 0
    for memory in queryset:
        memory.is_verified = True
        memory.verified_at = timezone.now()
        memory.verified_by = request.user
        memory.save(update_fields=['is_verified', 'verified_at', 'verified_by'])
        Verification.objects.update_or_create(
            memory=memory,
            defaults={
                'reviewer': request.user,
                'status': 'verified',
                'reviewed_at': timezone.now(),
            },
        )
        _log_action(request, 'verify', memory)
        processed += 1
    modeladmin.message_user(request, f'{processed} memories verified successfully.')


verify_selected_memories.short_description = 'Verify selected memories'


def reject_selected_memories(modeladmin, request, queryset):
    processed = 0
    for memory in queryset:
        memory.is_verified = False
        memory.verified_at = timezone.now()
        memory.verified_by = request.user
        memory.save(update_fields=['is_verified', 'verified_at', 'verified_by'])
        Verification.objects.update_or_create(
            memory=memory,
            defaults={
                'reviewer': request.user,
                'status': 'rejected',
                'reviewed_at': timezone.now(),
            },
        )
        _log_action(request, 'reject', memory)
        processed += 1
    modeladmin.message_user(request, f'{processed} memories marked as rejected.')


reject_selected_memories.short_description = 'Reject selected memories'


def revert_selected_verifications(modeladmin, request, queryset):
    processed = 0
    for memory in queryset:
        memory.is_verified = False
        memory.verified_at = None
        memory.verified_by = None
        memory.save(update_fields=['is_verified', 'verified_at', 'verified_by'])
        Verification.objects.update_or_create(
            memory=memory,
            defaults={
                'reviewer': request.user,
                'status': 'pending',
                'reviewed_at': timezone.now(),
            },
        )
        _log_action(request, 'revert', memory)
        processed += 1
    modeladmin.message_user(request, f'{processed} memories returned to pending review.')


revert_selected_verifications.short_description = 'Revert selected memories to pending'


def flag_selected_memories(modeladmin, request, queryset):
    created = 0
    for memory in queryset:
        flag = ModerationFlag.objects.create(
            memory=memory,
            reason='other',
            notes='Flagged in bulk from Django admin.',
            status='open',
            flagged_by=request.user if request.user.is_authenticated else None,
        )
        _log_action(request, 'flag', memory, metadata={'flag_id': flag.pk})
        created += 1
    modeladmin.message_user(request, f'{created} moderation flags created.')


flag_selected_memories.short_description = 'Flag selected memories for moderation'


def resolve_selected_flags(modeladmin, request, queryset):
    updated = 0
    now = timezone.now()
    for flag in queryset:
        if flag.status != 'resolved':
            flag.status = 'resolved'
            flag.resolved_by = request.user if request.user.is_authenticated else None
            flag.resolved_at = now
            flag.save(update_fields=['status', 'resolved_by', 'resolved_at', 'updated_at'])
            _log_action(request, 'resolve_flag', flag, metadata={'memory_id': flag.memory_id})
            updated += 1
    modeladmin.message_user(request, f'{updated} flags resolved.')


resolve_selected_flags.short_description = 'Resolve selected moderation flags'
