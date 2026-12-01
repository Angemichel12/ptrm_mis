from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        CLINICIAN = "CLINICIAN", "Clinician / Nurse"
        PATIENT = "PATIENT", "Patient"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.PATIENT)


class Patient(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="patient")
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    date_of_birth = models.DateField()
    contact_number = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class TreatmentPlan(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "RECOVERY_ACTIVE", "Active recovery"
        COMPLETED = "COMPLETED", "Completed"
        READMITTED = "READMITTED", "Readmitted"

    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="plans")
    diagnosis = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.diagnosis} ({self.patient})"


class RecoveryLog(models.Model):
    plan = models.ForeignKey(TreatmentPlan, on_delete=models.CASCADE, related_name="logs")
    log_date = models.DateField()
    pain_score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(10)])
    mobility_index = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(100)])
    medication_taken = models.BooleanField(default=True)
    symptoms = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    has_alert = models.BooleanField(default=False)
    alert_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(User, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("plan", "log_date")
        ordering = ["log_date"]
        indexes = [models.Index(fields=["has_alert", "alert_resolved"])]

    def __str__(self):
        return f"{self.plan.patient} - {self.log_date}"

    def _missed_previous_dose(self):
        """True if the most recent earlier log for this plan also missed medication."""
        previous = (RecoveryLog.objects.filter(plan=self.plan, log_date__lt=self.log_date)
                    .order_by("-log_date").first())
        return previous is not None and not previous.medication_taken

    def alert_reasons(self):
        reasons = []
        if self.pain_score >= 8:
            reasons.append(f"High pain ({self.pain_score}/10)")
        if self.mobility_index <= 25:
            reasons.append(f"Low mobility ({self.mobility_index}%)")
        if not self.medication_taken and self._missed_previous_dose():
            reasons.append("Medication missed 2 days running")
        return reasons

    def save(self, *args, **kwargs):
        self.has_alert = (
            self.pain_score >= 8
            or self.mobility_index <= 25
            or (not self.medication_taken and self._missed_previous_dose())
        )
        super().save(*args, **kwargs)
