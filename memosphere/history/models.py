
from django.db import models
from django.contrib.auth.models import User

class Badge(models.Model):
	name = models.CharField(max_length=100)
	description = models.TextField(blank=True)
	icon = models.ImageField(upload_to='badges/', blank=True, null=True)

	def __str__(self):
		return self.name

class UserProfile(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE)
	bio = models.TextField(blank=True)
	badges = models.ManyToManyField(Badge, blank=True)
	is_historian = models.BooleanField(default=False)
	is_community_leader = models.BooleanField(default=False)

	def __str__(self):
		return self.user.username

class Memory(models.Model):
	MEMORY_TYPE_CHOICES = [
		('story', 'Story'),
		('photo', 'Photo'),
		('audio', 'Audio'),
		('video', 'Video'),
	]
	title = models.CharField(max_length=200)
	description = models.TextField()
	contributor = models.ForeignKey(User, on_delete=models.CASCADE)
	memory_type = models.CharField(max_length=10, choices=MEMORY_TYPE_CHOICES)
	photo = models.ImageField(upload_to='memories/photos/', blank=True, null=True)
	audio = models.FileField(upload_to='memories/audio/', blank=True, null=True)
	video = models.FileField(upload_to='memories/videos/', blank=True, null=True)
	location = models.CharField(max_length=255, help_text='Sitio/Barangay/Location')
	latitude = models.FloatField(blank=True, null=True)
	longitude = models.FloatField(blank=True, null=True)
	date = models.DateField(blank=True, null=True)
	submitted_at = models.DateTimeField(auto_now_add=True)
	is_verified = models.BooleanField(default=False)
	verified_at = models.DateTimeField(blank=True, null=True)
	verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_memories')
	
	class Meta:
		indexes = [
			models.Index(fields=['is_verified', '-submitted_at']),
			models.Index(fields=['contributor', 'is_verified']),
			models.Index(fields=['location']),
			models.Index(fields=['memory_type']),
			models.Index(fields=['date']),
		]
		ordering = ['-submitted_at']
		verbose_name = 'Memory'
		verbose_name_plural = 'Memories'

	def __str__(self):
		return self.title

class MemoryChain(models.Model):
	name = models.CharField(max_length=200)
	description = models.TextField(blank=True)
	memories = models.ManyToManyField(Memory, related_name='chains')

	def __str__(self):
		return self.name

class Verification(models.Model):
	memory = models.OneToOneField(Memory, on_delete=models.CASCADE)
	reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
	status = models.CharField(max_length=20, choices=[('pending', 'Pending'), ('verified', 'Verified'), ('rejected', 'Rejected')], default='pending')
	reviewed_at = models.DateTimeField(blank=True, null=True)
	notes = models.TextField(blank=True)

	def __str__(self):
		return f"{self.memory.title} - {self.status}"


class ModerationFlag(models.Model):
	STATUS_CHOICES = [
		('open', 'Open'),
		('in_review', 'In Review'),
		('resolved', 'Resolved'),
	]
	REASON_CHOICES = [
		('inappropriate', 'Inappropriate Content'),
		('spam', 'Spam'),
		('misleading', 'Misleading Information'),
		('copyright', 'Copyright Concern'),
		('other', 'Other'),
	]

	memory = models.ForeignKey(Memory, on_delete=models.CASCADE, related_name='moderation_flags')
	reason = models.CharField(max_length=20, choices=REASON_CHOICES, default='other')
	notes = models.TextField(blank=True)
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
	flagged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='flags_created')
	assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='flags_assigned')
	resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='flags_resolved')
	resolved_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['status', '-created_at']
		indexes = [
			models.Index(fields=['status', '-created_at']),
			models.Index(fields=['reason']),
		]

	def __str__(self):
		return f"{self.memory.title} [{self.status}]"


class AdminAuditLog(models.Model):
	ACTION_CHOICES = [
		('verify', 'Verify'),
		('reject', 'Reject'),
		('revert', 'Revert Verification'),
		('flag', 'Flag Memory'),
		('resolve_flag', 'Resolve Flag'),
		('role_change', 'Role Change'),
		('update', 'Update'),
		('delete', 'Delete'),
	]

	actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='admin_actions')
	action = models.CharField(max_length=20, choices=ACTION_CHOICES)
	model_name = models.CharField(max_length=100)
	object_id = models.PositiveIntegerField(null=True, blank=True)
	object_repr = models.CharField(max_length=255)
	metadata = models.JSONField(default=dict, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-created_at']
		indexes = [
			models.Index(fields=['action', '-created_at']),
			models.Index(fields=['model_name', 'object_id']),
		]

	def __str__(self):
		return f"{self.action} - {self.model_name} ({self.object_id})"
