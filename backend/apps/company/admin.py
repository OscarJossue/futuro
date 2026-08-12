from django.contrib import admin
from .models import CompanyProfile, EmailConfiguration


class SingletonAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CompanyProfile)
class CompanyProfileAdmin(SingletonAdmin):
    list_display = ("company_name", "ruc", "phone", "public_email")


@admin.register(EmailConfiguration)
class EmailConfigurationAdmin(SingletonAdmin):
    exclude = ("password_encrypted",)
    list_display = ("host", "username", "from_email", "is_enabled")
    readonly_fields = ("created_at", "updated_at")
