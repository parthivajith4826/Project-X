from django.shortcuts import render

# Create your views here.

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import authenticate
from .models import User, Role, Branch, UserActivityLog
from .serializers import (
    UserSerializer, UserCreateSerializer, 
    ChangePasswordSerializer, RoleSerializer, BranchSerializer
)

class RegisterView(generics.CreateAPIView):
    """Public registration - creates staff users"""
    queryset = User.objects.all()
    serializer_class = UserCreateSerializer
    permission_classes = [permissions.AllowAny]

class CustomTokenObtainPairView(TokenObtainPairView):
    """Login - returns JWT tokens"""
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        user = User.objects.get(email=request.data['email'])
        
        # Log the login
        UserActivityLog.objects.create(
            user=user,
            action='LOGIN',
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        response.data['user'] = UserSerializer(user).data
        return response

class ProfileView(generics.RetrieveUpdateAPIView):
    """Get/Update logged in user profile"""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user

class ChangePasswordView(generics.GenericAPIView):
    """Change password"""
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response(
                {'old_password': 'Wrong password'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'message': 'Password changed'})

# Admin endpoints
class UserListCreateView(generics.ListCreateAPIView):
    """List all users or create new (Admin only)"""
    queryset = User.objects.all().select_related('role', 'branch')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated()]

class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Get/Update/Delete user (Admin only)"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]

class RoleListView(generics.ListAPIView):
    """List all roles"""
    queryset = Role.objects.filter(is_active=True)
    serializer_class = RoleSerializer
    permission_classes = [permissions.IsAuthenticated]

class BranchListView(generics.ListAPIView):
    """List all active branches"""
    queryset = Branch.objects.filter(is_active=True)
    serializer_class = BranchSerializer
    permission_classes = [permissions.IsAuthenticated]
    
# 🔥 VIEW 2: Create branch (POST only) - For admin use
class BranchCreateView(generics.CreateAPIView):
    """Create a new branch - POST only"""
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    permission_classes = [permissions.IsAdminUser]  # Only admins can create
    
    def perform_create(self, serializer):
        # Auto-set created_by if you have that field
        serializer.save()