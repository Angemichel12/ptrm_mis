from django import forms

from .models import Patient, RecoveryLog, TreatmentPlan, User


class TailwindMixin:
    """Apply consistent input styling to every field without repeating classes."""
    input_class = ("w-full rounded-lg border border-slate-200 px-3 py-2 "
                   "focus:outline-none focus:ring-2 focus:ring-primary")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            field.widget.attrs.setdefault("class", self.input_class)


class PatientRegistrationForm(TailwindMixin, forms.ModelForm):
    """Creates a login (role=PATIENT) and its Patient profile in one step."""
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput, min_length=8,
                               help_text="Temporary password; share it with the patient.")

    class Meta:
        model = Patient
        fields = ["first_name", "last_name", "date_of_birth", "contact_number"]
        widgets = {"date_of_birth": forms.DateInput(attrs={"type": "date"})}

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username

    def save(self, commit=True):
        user = User.objects.create_user(
            username=self.cleaned_data["username"],
            password=self.cleaned_data["password"],
            role=User.Role.PATIENT,
        )
        patient = super().save(commit=False)
        patient.user = user
        if commit:
            patient.save()
        return patient


class StaffRegistrationForm(TailwindMixin, forms.ModelForm):
    """Creates a staff login (Clinician / Nurse or Admin) from the dashboard."""
    STAFF_ROLES = [
        (User.Role.CLINICIAN, User.Role.CLINICIAN.label),
        (User.Role.ADMIN, User.Role.ADMIN.label),
    ]

    role = forms.ChoiceField(choices=STAFF_ROLES, initial=User.Role.CLINICIAN,
                             help_text="Clinician / Nurse can manage patients; "
                                       "Admin can also register staff.")
    password = forms.CharField(widget=forms.PasswordInput, min_length=8,
                               help_text="Temporary password; share it with the staff member.")

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "role", "password"]

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username

    def save(self, commit=True):
        role = self.cleaned_data["role"]
        user = User.objects.create_user(
            username=self.cleaned_data["username"],
            password=self.cleaned_data["password"],
            first_name=self.cleaned_data.get("first_name", ""),
            last_name=self.cleaned_data.get("last_name", ""),
            email=self.cleaned_data.get("email", ""),
            role=role,
            # Admins get Django admin-site access; clinicians/nurses do not.
            is_staff=(role == User.Role.ADMIN),
        )
        return user


class TreatmentPlanForm(TailwindMixin, forms.ModelForm):
    class Meta:
        model = TreatmentPlan
        fields = ["diagnosis", "start_date", "end_date"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }


class RecoveryLogForm(TailwindMixin, forms.ModelForm):
    class Meta:
        model = RecoveryLog
        fields = ["pain_score", "mobility_index", "medication_taken", "symptoms"]
        widgets = {
            "pain_score": forms.NumberInput(attrs={"min": 0, "max": 10}),
            "mobility_index": forms.NumberInput(attrs={"min": 0, "max": 100}),
            "symptoms": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "pain_score": "Pain score (0–10)",
            "mobility_index": "Mobility index (0–100%)",
            "medication_taken": "I took my medication today",
        }
