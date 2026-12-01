from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, Patient, TreatmentPlan, RecoveryLog


@admin.register(User)
class UserAdmin(UserAdmin):
    list_display = ("username", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Role", {"fields": ("role",)}),)


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "date_of_birth", "contact_number")
    search_fields = ("first_name", "last_name")


@admin.register(TreatmentPlan)
class TreatmentPlanAdmin(admin.ModelAdmin):
    list_display = ("patient", "diagnosis", "status", "start_date", "end_date")
    list_filter = ("status",)


@admin.register(RecoveryLog)
class RecoveryLogAdmin(admin.ModelAdmin):
    list_display = ("plan", "log_date", "pain_score", "mobility_index",
                    "medication_taken", "has_alert", "alert_resolved")
    list_filter = ("has_alert", "alert_resolved")
