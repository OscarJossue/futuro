from django.contrib import admin
from .models import Installation, Technician


@admin.register(Technician)
class TechnicianAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "active")
    list_filter = ("active",)
    search_fields = ("name", "email", "phone")


@admin.register(Installation)
class InstallationAdmin(admin.ModelAdmin):
    list_display = ("number", "contract", "technician", "scheduled_date", "scheduled_time", "status")
    list_filter = ("status", "scheduled_date", "technician")
    search_fields = ("number", "contract__number", "contract__client__first_name", "contract__client__last_name")
