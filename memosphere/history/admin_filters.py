from datetime import timedelta

from django.contrib import admin
from django.db.models import Q
from django.utils import timezone


class RecentSubmissionFilter(admin.SimpleListFilter):
    title = 'submission window'
    parameter_name = 'submission_window'

    def lookups(self, request, model_admin):
        return [
            ('7d', 'Last 7 days'),
            ('30d', 'Last 30 days'),
            ('365d', 'Last 365 days'),
        ]

    def queryset(self, request, queryset):
        now = timezone.now()
        if self.value() == '7d':
            return queryset.filter(submitted_at__gte=now - timedelta(days=7))
        if self.value() == '30d':
            return queryset.filter(submitted_at__gte=now - timedelta(days=30))
        if self.value() == '365d':
            return queryset.filter(submitted_at__gte=now - timedelta(days=365))
        return queryset


class MediaPresenceFilter(admin.SimpleListFilter):
    title = 'media availability'
    parameter_name = 'has_media'

    def lookups(self, request, model_admin):
        return [
            ('yes', 'Has media'),
            ('no', 'No media'),
        ]

    def queryset(self, request, queryset):
        has_media_q = (
            (Q(photo__isnull=False) & ~Q(photo='')) |
            (Q(audio__isnull=False) & ~Q(audio='')) |
            (Q(video__isnull=False) & ~Q(video=''))
        )
        if self.value() == 'yes':
            return queryset.filter(has_media_q)
        if self.value() == 'no':
            return queryset.exclude(has_media_q)
        return queryset
