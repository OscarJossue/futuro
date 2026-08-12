from django.contrib import admin
from .models import EmailLog


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "recipient", "subject", "status", "reference")
    list_filter = ("status",)
    search_fields = ("recipient", "subject", "reference")
    readonly_fields = ("created_at", "updated_at", "recipient", "subject", "status", "error", "reference")
