from django.db import models


class Users(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('readonly', 'readonly'),
        ('write', 'write'),
    ]

    Fname = models.CharField(max_length=50)
    Lname = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255, blank=True, null=True)
    UID = models.TextField(primary_key=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    last_login = models.DateTimeField(null=True, blank=True)

    def is_authenticated(self):
        return True

    def __str__(self):
        return f"{self.Fname} {self.Lname} {self.email} {self.UID}"


class refreshTokens(models.Model):
    UID_Users = models.ForeignKey(Users, on_delete=models.CASCADE)
    refresh_token_hash = models.TextField()
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.UID_Users} {self.refresh_token_hash} {self.expires_at}"
