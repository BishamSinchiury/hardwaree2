from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction as db_transaction
from django.db.models import F
from decimal import Decimal
from .models import User
from .serializers import UserSerializer, CustomTokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from .permissions import IsAdmin, IsManagerOrAdmin, IsCashierOrHigher
from audit.models import AuditLog
from django_filters import rest_framework as filters


class UserFilter(filters.FilterSet):
    role = filters.CharFilter(field_name='role')
    is_active = filters.BooleanFilter(field_name='is_active')
    
    class Meta:
        model = User
        fields = ['role', 'is_active']


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by('username')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    filterset_class = UserFilter
    
    def perform_create(self, serializer):
        password = self.request.data.get('password')
        user = serializer.save()
        if password:
            user.set_password(password)
            user.save()
        # Audit log
        AuditLog.objects.create(
            who=self.request.user,
            action='create',
            model='User',
            new_data={'username': user.username, 'role': str(user.role)}
        )
    
    def perform_update(self, serializer):
        old_data = UserSerializer(self.get_object()).data
        password = self.request.data.get('password')
        user = serializer.save()
        if password:
            user.set_password(password)
            user.save()
        # Audit log
        AuditLog.objects.create(
            who=self.request.user,
            action='update',
            model='User',
            previous_data=old_data,
            new_data=serializer.data
        )
    
    def perform_destroy(self, instance):
        # Instead of deleting, deactivate
        old_data = UserSerializer(instance).data
        instance.is_active = False
        instance.save()
        AuditLog.objects.create(
            who=self.request.user,
            action='deactivate',
            model='User',
            previous_data=old_data
        )
