from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import Patient, RecoveryLog, TreatmentPlan, User


class Command(BaseCommand):
    help = "Reset the database to a known demo state (users, patients, plans, 14 days of logs)."

    def handle(self, *args, **options):
        # Wipe domain data for a deterministic demo; keep superusers.
        RecoveryLog.objects.all().delete()
        TreatmentPlan.objects.all().delete()
        Patient.objects.all().delete()
        User.objects.filter(role__in=[User.Role.PATIENT, User.Role.CLINICIAN]).delete()

        # Admin (reuse superuser if present) and clinician.
        admin, created = User.objects.get_or_create(
            username="admin", defaults={"role": User.Role.ADMIN, "is_staff": True, "is_superuser": True})
        if created:
            admin.set_password("admin12345")
            admin.save()
        clinician = User.objects.create_user("nurse", password="nurse12345", role=User.Role.CLINICIAN)

        today = timezone.localdate()

        # (first, last, dob, diagnosis, profile) where profile shapes the 14-day trajectory.
        people = [
            ("John", "Doe", "1980-05-14", "Post-op knee replacement", "recovering"),
            ("Akineza", "Mary", "1975-09-02", "Hip fracture rehab", "recovering"),
            ("Uwumuremyi", "Jones", "1968-01-20", "Cardiac surgery recovery", "high_pain"),
            ("Mukamuhire", "Janine", "1990-11-11", "Post-op shoulder repair", "missed_meds"),
            ("Nyinawumuntu", "Dative", "1985-03-30", "Appendectomy recovery", "completed"),
        ]

        for i, (first, last, dob, diagnosis, profile) in enumerate(people, start=1):
            user = User.objects.create_user(
                f"{first.lower()}.{last.lower()}", password="patient12345", role=User.Role.PATIENT)
            patient = Patient.objects.create(
                user=user, first_name=first, last_name=last, date_of_birth=dob,
                contact_number=f"078800{i:04d}")
            status = (TreatmentPlan.Status.COMPLETED if profile == "completed"
                      else TreatmentPlan.Status.ACTIVE)
            plan = TreatmentPlan.objects.create(
                patient=patient, diagnosis=diagnosis, status=status,
                start_date=today - timedelta(days=13),
                end_date=today if profile == "completed" else today + timedelta(days=14))

            for day in range(14):
                log_date = today - timedelta(days=13 - day)
                pain, mobility, med = self._reading(profile, day)
                RecoveryLog.objects.create(
                    plan=plan, log_date=log_date, pain_score=pain,
                    mobility_index=mobility, medication_taken=med)

        alerts = RecoveryLog.objects.filter(has_alert=True).count()
        self.stdout.write(self.style.SUCCESS(
            f"Seeded 1 admin, 1 clinician, {len(people)} patients, "
            f"{RecoveryLog.objects.count()} logs ({alerts} flagged)."))
        self.stdout.write("Logins: admin/admin12345, nurse/nurse12345, <first>.<last>/patient12345")

    @staticmethod
    def _reading(profile, day):
        """Return (pain_score, mobility_index, medication_taken) for a given day index."""
        if profile == "high_pain":
            # PT-1045 analogue: a high-pain, low-mobility flare mid-recovery.
            if day in (6, 7):
                return 8, 22, True
            return max(2, 7 - day // 3), min(90, 35 + day * 4), True
        if profile == "missed_meds":
            # Two consecutive missed doses -> adherence alert.
            med = day not in (8, 9)
            return max(2, 6 - day // 3), min(90, 40 + day * 4), med
        # recovering / completed: pain down, mobility up, meds taken.
        return max(1, 7 - day // 2), min(95, 30 + day * 5), True
