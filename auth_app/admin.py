from django.contrib import admin

from .models import Users, refreshTokens

admin.site.register(Users)
admin.site.register(refreshTokens)

