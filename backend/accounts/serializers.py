from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, Role

class UserSerializer(serializers.ModelSerializer):
    role = serializers.SlugRelatedField(slug_field='name', queryset=Role.objects.all())

    class Meta:
        model = User
        fields = ('id', 'username', 'full_name', 'role', 'is_active', 'last_login')
        read_only_fields = ('id', 'last_login')


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add user data to response
        data.update({
            'user': {
                'id': self.user.id,
                'username': self.user.username,
                'role': self.user.role.name if self.user.role else None,
                'full_name': self.user.full_name
            }
        })
        
        return data
