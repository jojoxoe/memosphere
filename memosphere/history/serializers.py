from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Badge, UserProfile, Memory, MemoryChain, Verification


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'date_joined')
        read_only_fields = ('id', 'date_joined')


class BadgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Badge
        fields = '__all__'


class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    badges = BadgeSerializer(many=True, read_only=True)
    
    class Meta:
        model = UserProfile
        fields = '__all__'


class MemorySerializer(serializers.ModelSerializer):
    contributor = UserSerializer(read_only=True)
    verified_by = UserSerializer(read_only=True)
    
    class Meta:
        model = Memory
        fields = '__all__'
        read_only_fields = ('submitted_at', 'is_verified', 'verified_at', 'verified_by')
    
    def validate(self, data):
        memory_type = data.get('memory_type')
        has_media = any([data.get('photo'), data.get('audio'), data.get('video')])
        
        if memory_type != 'story' and not has_media:
            raise serializers.ValidationError({
                'media': f"{memory_type.title()} memories must include at least one media file (photo, audio, or video)."
            })
        
        if data.get('photo') and data['photo'].size > 10 * 1024 * 1024:
            raise serializers.ValidationError({'photo': 'Photo file size must not exceed 10MB.'})
        
        if data.get('audio') and data['audio'].size > 50 * 1024 * 1024:
            raise serializers.ValidationError({'audio': 'Audio file size must not exceed 50MB.'})
        
        if data.get('video') and data['video'].size > 100 * 1024 * 1024:
            raise serializers.ValidationError({'video': 'Video file size must not exceed 100MB.'})
        
        return data


class MemoryChainSerializer(serializers.ModelSerializer):
    memories = MemorySerializer(many=True, read_only=True)
    memory_ids = serializers.PrimaryKeyRelatedField(
        many=True, 
        queryset=Memory.objects.filter(is_verified=True),
        write_only=True,
        source='memories'
    )
    
    class Meta:
        model = MemoryChain
        fields = ('id', 'name', 'description', 'memories', 'memory_ids')


class VerificationSerializer(serializers.ModelSerializer):
    memory = MemorySerializer(read_only=True)
    reviewer = UserSerializer(read_only=True)
    
    class Meta:
        model = Verification
        fields = '__all__'
        read_only_fields = ('reviewed_at', 'reviewer')
