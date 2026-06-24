from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        ENGINEER = 'engineer', 'Engineer'
        OPERATOR = 'operator', 'Operator'
        VIEWER = 'viewer', 'Viewer'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER
    )

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_engineer_role(self):
        return self.role in [self.Role.ADMIN, self.Role.ENGINEER] or self.is_superuser

    @property
    def is_operator_role(self):
        return self.role in [self.Role.ADMIN, self.Role.ENGINEER, self.Role.OPERATOR] or self.is_superuser

    @property
    def is_viewer_role(self):
        return True  # All authenticated users have at least viewer role

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    avatar_url = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Profile for {self.user.username}"
