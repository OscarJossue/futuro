from django.contrib import admin
from .models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("display_name", "identification", "email", "phone", "city")
    search_fields = ("first_name", "last_name", "identification", "email", "phone")
