from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager

class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    permissions = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = '"auth_schema"."roles"'

    def __str__(self):
        return self.name

class UserManager(BaseUserManager):
    def create_user(self, username, full_name, password=None, **extra_fields):
        if not username:
            raise ValueError('Username required')
        user = self.model(username=username, full_name=full_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, full_name='Admin', password=None, **extra_fields):
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_staff', True)
        # Assuming role_id 1 is Super Admin from the seed data
        # We might need to fetch the role or just create it if missing in tests, 
        # but in production seed data exists.
        return self.create_user(username, full_name, password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=50, unique=True)
    full_name = models.CharField(max_length=100)
    # Map Django's password field to password_hash column or just use password_hash field?
    # AbstractBaseUser handles password. If we want to use existing field matching, 
    # we need to ensure the column names align.
    # Django uses 'password'. Our DB has 'password_hash'. 
    # Let's try to map it using db_column if possible, or we might need a custom field.
    # But AbstractBaseUser doesn't support db_column on password easily.
    # Actually, for simplicity given the constraints, I will add a `password` field 
    # that fails to map if I don't follow Django conventions, but with managed=False, 
    # we must match the DB. 
    # Let's alias password to password_hash if possible.
    password = models.CharField(max_length=128, db_column='password_hash')
    
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, db_column='role_id')
    is_active = models.BooleanField(default=True)
    last_login = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Required for Django Admin/Auth
    is_staff = models.BooleanField(default=False) # Not in DB, but needed for admin? 
    # We can add is_staff to DB or compute it based on role.
    # For now, let's assume superusers are staff.
    
    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        managed = True
        db_table = '"auth_schema"."users"'

    @property
    def is_admin(self):
        return self.role and self.role.name == 'Super Admin'
        
    @property
    def is_staff_member(self):
        # Allow admin and manager to access admin site if needed
        return self.is_admin or (self.role and self.role.name == 'Manager')

    def __str__(self):
        return f"{self.username} ({self.role})"
