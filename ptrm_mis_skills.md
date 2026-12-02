# PTRM-MIS: 5-Hour Minimalist Build Plan

**System:** Patient Treatment and Recovery Monitoring MIS (Kabeza Health Center)
**Stack:** Django + Tailwind (CDN) + Chart.js (CDN) + SQLite (swap to PostgreSQL later) + Anthropic SDK (Claude AI decision support). Server-rendered templates; the only JSON endpoint is the async AI analysis result.

> **Extensions beyond the original 5-hour plan** (see Features 14–15 and section 13): the system now includes **AI recovery analysis** powered by Claude, and lets an **admin register clinicians/nurses directly from the dashboard** (not only via the Django admin).

---

## 1. What the Book Says (Condensed)

**Problem:** After discharge, clinicians cannot see how patients recover at home. Paper logbooks, no alerts, complications found too late.

**Core idea:** Patients submit a **daily recovery log** (pain, mobility, medication). The system **auto-flags dangerous values**. Clinicians see a **dashboard with a trajectory chart** and alerts.

**3 roles:** Admin, Clinician/Nurse, Patient.

**Alert rules (from the book):**
- Pain score **>= 8** out of 10
- Mobility index **<= 25%**
- Consecutive medication non-compliance (use **2 days in a row**)

**Care states (from the book):** INPATIENT → POST_DISCHARGE → RECOVERY_ACTIVE → COMPLETED or READMITTED

**Use cases in the book (this is your feature list):**

| Actor | Use case |
|---|---|
| Admin | Authenticate and manage user roles |
| Admin | **Register clinician/nurse/admin accounts from the dashboard** (extension) |
| Clinician | Create/manage patient profile |
| Clinician | Assign treatment plan |
| Clinician | Monitor recovery trajectory dashboard |
| Clinician | Review and resolve clinical alerts |
| Clinician | Generate clinical reports |
| Clinician | **Request AI recovery analysis for a treatment plan** (extension) |
| Patient | Submit daily recovery log (pain, mobility, medication) |
| Patient | View care plan schedule |

**Dashboard KPIs in the book:** Total patients, Active plans, Critical alerts, Completed. Plus dual-axis chart (mobility % vs pain 0-10), recent logs, active plans.

---

## 2. Gaps and Inconsistencies in the Book (Decide Now, Don't Waste Time Later)

| Issue | Decision for build |
|---|---|
| ERD `RecoveryLogs` has no mobility or medication fields, but code/alerts use them | Add `mobility_index` (0-100) and `medication_taken` (bool) |
| Pain range says 1-10 in one place, 0-10 in another | Use **0-10** |
| Plan status: `Active/Completed/Discontinued` vs `RECOVERY_ACTIVE/COMPLETED/...` | One enum: `RECOVERY_ACTIVE`, `COMPLETED`, `READMITTED` |
| INPATIENT and POST_DISCHARGE states exist but have no screens | Skip them. Plan is created at discharge, so it starts at `RECOVERY_ACTIVE` |
| Alerts have no "resolve" storage | Add `alert_resolved` bool + `resolved_by` on log |
| Book mentions audit logs, session timeout, SMS, offline | **Out of scope** |

---

## 3. Database Design

### 3.1 Entity-Relationship Diagram

```mermaid
erDiagram
    USER ||--o| PATIENT : "has profile (1:1)"
    PATIENT ||--o{ TREATMENT_PLAN : "has (1:M)"
    TREATMENT_PLAN ||--o{ RECOVERY_LOG : "collects (1:M)"
    USER ||--o{ RECOVERY_LOG : "resolves alert (optional)"

    USER {
        int id PK
        string username UK
        string password "PBKDF2-SHA256 hash"
        string role "ADMIN / CLINICIAN / PATIENT"
        datetime date_joined
    }
    PATIENT {
        int id PK
        int user_id FK,UK
        string first_name
        string last_name
        date date_of_birth
        string contact_number "nullable"
    }
    TREATMENT_PLAN {
        int id PK
        int patient_id FK
        string diagnosis
        date start_date
        date end_date "nullable"
        string status "RECOVERY_ACTIVE / COMPLETED / READMITTED"
        datetime created_at
    }
    RECOVERY_LOG {
        int id PK
        int plan_id FK
        date log_date
        int pain_score "0-10"
        int mobility_index "0-100"
        bool medication_taken
        text symptoms "nullable"
        text notes "nullable"
        bool has_alert
        bool alert_resolved
        int resolved_by_id FK "nullable"
        datetime resolved_at "nullable"
        datetime created_at
    }
```

If Mermaid does not render in your viewer, use the plain version:

```
User (1) ──── (0..1) Patient (1) ──── (M) TreatmentPlan (1) ──── (M) RecoveryLog
  └──────────────────────── resolved_by (optional FK) ──────────────────┘
```

### 3.2 Data Dictionary

Django names tables `core_<model>` automatically (for example `core_patient`).

**Table 1: User** (extends `AbstractUser`, so Django provides username, password, first/last name, email, is_active, is_staff, date_joined)

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INT (auto) | PK | Unique account id |
| username | VARCHAR(150) | UNIQUE, NOT NULL | Login name |
| password | VARCHAR(128) | NOT NULL | PBKDF2-SHA256 salted hash |
| role | VARCHAR(10) | NOT NULL, choices `ADMIN` / `CLINICIAN` / `PATIENT` | RBAC tier |

**Table 2: Patient**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INT (auto) | PK | Clinical record id |
| user_id | INT | FK → User, UNIQUE, NOT NULL, `on_delete=CASCADE` | One login per patient |
| first_name | VARCHAR(50) | NOT NULL | Given name |
| last_name | VARCHAR(50) | NOT NULL | Family name |
| date_of_birth | DATE | NOT NULL | Age and risk context |
| contact_number | VARCHAR(15) | NULL | Urgent follow-up phone |

**Table 3: TreatmentPlan**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INT (auto) | PK | Plan id |
| patient_id | INT | FK → Patient, NOT NULL, `on_delete=CASCADE` | Owner of the plan |
| diagnosis | VARCHAR(100) | NOT NULL | Diagnosis / discharge label |
| start_date | DATE | NOT NULL | Monitoring starts |
| end_date | DATE | NULL | Target end of monitoring |
| status | VARCHAR(20) | NOT NULL, default `RECOVERY_ACTIVE` | Care state |
| created_at | DATETIME | auto_now_add | Audit timestamp |

**Table 4: RecoveryLog**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| id | INT (auto) | PK | Log id |
| plan_id | INT | FK → TreatmentPlan, NOT NULL, `on_delete=CASCADE` | Plan this log belongs to |
| log_date | DATE | NOT NULL | Day of the entry |
| pain_score | SMALLINT | NOT NULL, 0 to 10 | Self-reported pain |
| mobility_index | SMALLINT | NOT NULL, 0 to 100 | Self-reported mobility % |
| medication_taken | BOOLEAN | NOT NULL, default True | Medication adherence |
| symptoms | TEXT | NULL | Free-text symptoms |
| notes | TEXT | NULL | Patient or clinician notes |
| has_alert | BOOLEAN | NOT NULL, default False | Set by alert engine |
| alert_resolved | BOOLEAN | NOT NULL, default False | Clinician reviewed |
| resolved_by_id | INT | FK → User, NULL, `on_delete=SET_NULL` | Who resolved it |
| resolved_at | DATETIME | NULL | When it was resolved |
| created_at | DATETIME | auto_now_add | Submission time |

**Table-level constraints and indexes**

| Rule | Why |
|---|---|
| `UNIQUE (plan_id, log_date)` | One log per plan per day |
| `CHECK (pain_score BETWEEN 0 AND 10)` | Book requirement (UAT-02) |
| `CHECK (mobility_index BETWEEN 0 AND 100)` | Book requirement |
| `INDEX (has_alert, alert_resolved)` | Fast "unresolved alerts" dashboard query |
| `INDEX (plan_id, log_date)` | Fast chart query (covered by the unique constraint) |
| Only one `RECOVERY_ACTIVE` plan per patient | Enforced in the form/view (simple check) |

**Normalization:** 3NF. No repeating groups, no derived data stored except `has_alert` (stored on purpose so the dashboard can filter fast).

### 3.3 Django Models (copy into `core/models.py`)

```python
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
```

The `save()` method with the alert rule is added in Feature 8.

### 3.4 Key Queries You Will Need

| Screen | Query |
|---|---|
| Dashboard: total patients | `Patient.objects.count()` |
| Dashboard: active plans | `TreatmentPlan.objects.filter(status="RECOVERY_ACTIVE").count()` |
| Dashboard: critical alerts | `RecoveryLog.objects.filter(has_alert=True, alert_resolved=False)` |
| Dashboard: completed | `TreatmentPlan.objects.filter(status="COMPLETED").count()` |
| Patient chart | `plan.logs.order_by("log_date")` |
| Patient's active plan | `patient.plans.filter(status="RECOVERY_ACTIVE").first()` |
| Report averages | `RecoveryLog.objects.aggregate(Avg("pain_score"), Avg("mobility_index"))` |

Use `select_related("plan__patient")` on every list of logs to avoid slow N+1 queries.

---

## 4. Medical Color System (Only 3 Colors)

Three brand colors, each with one clear meaning. Everything else is plain white and gray (neutrals, not counted as brand colors). Fewer colors means less confusion for tired clinicians and anxious patients.

| Role | Color | Hex | Meaning in the system | Why it works for health |
|---|---|---|---|---|
| **Primary** | Medical Blue | `#0056B9` | Navbar, buttons, links, headings, chart line for mobility | Blue signals trust, calm and professionalism, and is the most common color in clinical software |
| **Success** | Recovery Green | `#198754` | Normal status, completed plans, "medication taken", chart line for good trend, success messages | Green signals healing, safety and progress |
| **Alert** | Alert Red | `#C62828` | Critical alerts, pain line on chart, errors, "Resolve" needed badge | Red is universally read as "needs attention now", so it must be used **only** for real alerts |

### Neutrals (not counted)

| Use | Value | Tailwind |
|---|---|---|
| Page background | `#F8FAFC` | `bg-slate-50` |
| Cards | `#FFFFFF` | `bg-white` |
| Body text | `#343A40` (book value) | `text-slate-700` |
| Borders | light gray | `border-slate-200` |

### Tints (no extra colors)

For soft backgrounds like badges, alert banners and row highlights, use the **same three colors at low opacity** instead of adding new colors:

- `bg-primary/10 text-primary`
- `bg-success/10 text-success`
- `bg-danger/10 text-danger`

### Tailwind CDN Setup (put in `base.html`)

```html
<script src="https://cdn.tailwindcss.com"></script>
<script>
  tailwind.config = {
    theme: {
      extend: {
        colors: {
          primary: "#0056B9",
          success: "#198754",
          danger:  "#C62828",
        },
      },
    },
  };
</script>
```

### Usage Rules

| Element | Classes |
|---|---|
| Primary button | `bg-primary text-white hover:bg-primary/90 rounded-lg px-4 py-2` |
| Success button / "Mark Completed" | `bg-success text-white hover:bg-success/90` |
| Danger button / "Resolve alert" | `bg-danger text-white hover:bg-danger/90` |
| Normal badge | `bg-success/10 text-success rounded-full px-2 py-0.5 text-sm` |
| Alert badge | `bg-danger/10 text-danger rounded-full px-2 py-0.5 text-sm font-semibold` |
| Alert row | `bg-danger/5 border-l-4 border-danger` |
| KPI: Total patients and Active plans | number in `text-primary` |
| KPI: Critical alerts | number in `text-danger` (use `text-slate-700` if it is 0) |
| KPI: Completed | number in `text-success` |
| Chart: Mobility line | `#0056B9` |
| Chart: Pain line | `#C62828` |

### UX Rules for Colors

1. **Never use color alone.** Always add a text label or icon ("Alert", "Normal") so color-blind users can still understand the status.
2. **Red only means danger.** Do not use red for decoration or delete buttons on non-critical items.
3. **Keep contrast readable.** These exact shades pass the WCAG AA contrast check for white text on them. Note that the book's `#28A745` green fails for white text, so `#198754` is used instead.
4. **One primary action per screen** in blue. Everything secondary stays gray or outlined.
5. **Lots of white space.** Cards on a very light gray background keep the screen calm and clinical.

---

## 5. Time Budget (300 minutes)

| # | Feature | Min | Running total |
|---|---|---|---|
| 0 | Project setup | 15 | 0:15 |
| 1 | Models and migrations | 25 | 0:40 |
| 2 | Login, logout, role redirect | 25 | 1:05 |
| 3 | Base layout + home page (Tailwind) | 20 | 1:25 |
| 4 | Admin: manage users (Django admin) | 10 | 1:35 |
| 5 | Clinician: register + list patients | 30 | 2:05 |
| 6 | Clinician: assign treatment plan | 20 | 2:25 |
| 7 | Patient: portal + submit daily log | 30 | 2:55 |
| 8 | Alert engine (auto-flag) | 15 | 3:10 |
| 9 | Clinician dashboard: KPIs + alerts + resolve | 30 | 3:40 |
| 10 | Dual-axis trajectory chart | 25 | 4:05 |
| 11 | Plan state transition (complete / readmit) | 15 | 4:20 |
| 12 | Clinical report (print + CSV) | 15 | 4:35 |
| 13 | Seed data, smoke test, polish | 25 | 5:00 |

---

## 6. Features in Build Order

### Feature 0: Project Setup (15 min)
**Goal:** Running Django project with Tailwind.
- [ ] `python -m venv venv`, `pip install django`
- [ ] `django-admin startproject config .` then `python manage.py startapp core`
- [ ] Add `core` to `INSTALLED_APPS`
- [ ] Create `templates/` folder, add to `TEMPLATES['DIRS']`
- [ ] Use **Tailwind via CDN** (`<script src="https://cdn.tailwindcss.com"></script>`). No Node, no build step.
- [ ] Use **Chart.js via CDN** (later)

**Done when:** `runserver` shows the Django welcome page.

---

### Feature 1: Models and Migrations (25 min)
**Goal:** All 4 tables exist.
- [ ] Copy the models from **section 3.3**
- [ ] `User(AbstractUser)` with `role` choices; set `AUTH_USER_MODEL = "core.User"` **before first migrate**
- [ ] Register all in `admin.py`
- [ ] `makemigrations`, `migrate`, `createsuperuser`

**Done when:** You can add all 4 records by hand in `/admin/`.

---

### Feature 2: Login, Logout, Role Redirect (25 min)
**Goal:** Each role lands on the right page.
- [ ] Use Django's `LoginView` with a custom `login.html`
- [ ] Custom view `home_redirect`: PATIENT → `/patient/`, CLINICIAN/ADMIN → `/dashboard/`
- [ ] `LOGIN_REDIRECT_URL = "/redirect/"`, `LOGOUT_REDIRECT_URL = "/"`
- [ ] Write a reusable decorator `role_required(*roles)` returning 403 if the role doesn't match (this is your RBAC, UAT-01 in the book)
- [ ] Skip the role dropdown on the login form. The role comes from the database, which is safer and faster.

**Done when:** A patient visiting `/dashboard/` gets a 403 page.

---

### Feature 3: Base Layout and Home Page (20 min)
**Goal:** Every page looks consistent.
- [ ] `base.html`: navbar (logo text, links by role, login/logout), message area, content block
- [ ] `home.html`: hero title, 3 cards: **Daily Recovery Logs**, **Real-Time Clinical Alerts**, **Dual-Axis Recovery Analytics**, and a "Sign In" button
- [ ] Add the Tailwind color config and use only the 3 brand colors from **section 4** (Blue `#0056B9`, Green `#198754`, Red `#C62828`)

**Done when:** Home and login pages look presentable on phone width.

---

### Feature 4: Admin Manages Users (10 min)
**Goal:** Admin creates clinician and patient accounts. **Don't build this UI; use Django admin.**
- [ ] Customize `UserAdmin` to show `role`
- [ ] Give the Admin role `is_staff=True`

**Done when:** You can create a Clinician user from `/admin/`.

---

### Feature 5: Clinician Registers and Lists Patients (30 min)
**Goal:** Use case "Create and manage patient profile".
- [ ] `/clinician/patients/` list table with search by name
- [ ] `/clinician/patients/new/` one form that creates **User (role=PATIENT) + Patient** together (username, temp password, name, DOB, phone)
- [ ] `/clinician/patients/<id>/` detail page: profile + their plans + their logs (empty for now)
- [ ] Protect all with `@role_required("CLINICIAN", "ADMIN")`

**Done when:** Create a patient, then log in as that patient.

---

### Feature 6: Assign Treatment Plan (20 min)
**Goal:** Use case "Assign treatment plan".
- [ ] `/clinician/patients/<id>/plan/new/` form: diagnosis, start date, end date
- [ ] Status defaults to `RECOVERY_ACTIVE`
- [ ] Show plans on patient detail page
- [ ] Block creating a second active plan for the same patient (simple check)

**Done when:** Patient detail shows an active plan.

---

### Feature 7: Patient Portal and Daily Log (30 min)
**Goal:** Use cases "View care plan schedule" and "Submit daily recovery log".
- [ ] `/patient/` page: active plan (diagnosis, dates, days remaining) and last 7 logs
- [ ] `/patient/log/` form: pain (0-10), mobility (0-100), medication taken (checkbox), symptoms
- [ ] Use `ModelForm` with `NumberInput min/max`
- [ ] Auto-attach the patient's active plan and today's date
- [ ] If already logged today, show a message instead of the form
- [ ] Show friendly error banner on invalid input (UAT-02 in the book)

**Done when:** Patient submits a log and it appears in the list.

---

### Feature 8: Alert Engine (15 min)
**Goal:** Auto-flag abnormal logs. This is the **heart of the book**.
- [ ] In `RecoveryLog.save()`, compute:
  ```python
  missed_yesterday = previous log exists and not previous.medication_taken
  self.has_alert = (
      self.pain_score >= 8
      or self.mobility_index <= 25
      or (not self.medication_taken and missed_yesterday)
  )
  ```
- [ ] Add a method `alert_reasons()` returning a list of strings (shown on the dashboard)
- [ ] Show a red warning on the patient's page after submit: "Your clinician has been notified."

**Done when:** Submitting pain 9, mobility 20 sets `has_alert=True` (UAT-03 in the book).

---

### Feature 9: Clinician Dashboard, Alerts and Resolve (30 min)
**Goal:** Use cases "Monitor dashboard" and "Review and resolve alerts".
- [ ] `/dashboard/` with 4 KPI cards:
  - Total patients
  - Active plans
  - Critical alerts (unresolved)
  - Completed plans
- [ ] **Unresolved alerts** table: patient, date, pain, mobility, reasons, "Resolve" button, "View patient" link
- [ ] **Recent logs** table (last 10) with Normal/Alert badge
- [ ] **Active plans** table
- [ ] `POST /clinician/alerts/<log_id>/resolve/` sets `alert_resolved=True`, then redirects back

**Done when:** Alerts appear and disappear when resolved.

---

### Feature 10: Dual-Axis Trajectory Chart (25 min)
**Goal:** Visual recovery trend. This is objective (iii) of the book.
- [ ] Add a chart on the **patient detail page** (clinician) and on the **patient portal** (patient)
- [ ] In the view, build `labels`, `pain_data`, `mobility_data` from logs and pass them with `json_script`. **No API needed.**
- [ ] Chart.js line chart: left Y axis = Mobility % (blue `#0056B9`), right Y axis = Pain 0-10 (red `#C62828`), X = dates
- [ ] Red dots on days where `has_alert` is true (optional, 5 min)

**Done when:** Chart shows both lines with 2 axes.

---

### Feature 11: Plan State Transition (15 min)
**Goal:** Care state logic.
- [ ] On patient detail, two buttons: **Mark Completed** and **Mark Readmitted** (POST only)
- [ ] Only allowed when status is `RECOVERY_ACTIVE`
- [ ] Optional rule: block "Completed" if unresolved alerts exist (matches the book: "without unresolved alert triggers")
- [ ] Completed or readmitted plans stop accepting new logs

**Done when:** Dashboard Completed KPI increases (UAT-05 in the book).

---

### Feature 12: Clinical Report (15 min)
**Goal:** Use case "Generate clinical reports".
- [ ] `/clinician/reports/` page with summary: total logs, alerts count, alert rate, average pain, average mobility, plans by status
- [ ] **Print button** (`window.print()` with Tailwind `print:hidden`)
- [ ] **CSV export** of all logs using Python's `csv` module and `HttpResponse`, with no extra library

**Done when:** CSV downloads and opens in Excel.

---

### Feature 13: Seed Data, Smoke Test and Polish (25 min)
**Goal:** Demo-ready.
- [ ] Management command `seed_demo` creating: 1 admin, 1 clinician, 5 patients, plans, 14 days of logs (include 2 alert cases like the book's PT-1045: pain 8, mobility 22%)
- [ ] Walk through the whole flow once as each of the 3 roles
- [ ] Walk through the 5 UAT cases from the book (see section 8)
- [ ] Add Django `messages` for success and error feedback
- [ ] `DEBUG=False` is not needed; keep local

---

## 6b. Extension Features (Added After the 5-Hour Plan)

### Feature 14: AI Recovery Analysis (Claude Decision Support)
**Goal:** Give the clinician an on-demand, plain-language read of a patient's recovery trajectory, plus suggested next steps — generated by Claude from the plan's recovery logs.

- [ ] `core/ai.py`:
  - `is_configured()` → true when `ANTHROPIC_API_KEY` is set
  - `_build_prompt(plan)` → serialises the patient, plan, and every recovery log (date, pain, mobility, medication, alert flag) into a compact table
  - `analyze_treatment_plan(plan)` → calls the Anthropic SDK (`client.messages.create`) and returns plain text
  - A `SYSTEM_PROMPT` pins the model to three fixed sections — **RECOVERY TRAJECTORY**, **KEY CONCERNS**, **SUGGESTED NEXT STEPS** — and a mandatory "decision support only" disclaimer line
- [ ] Settings (read from env): `ANTHROPIC_API_KEY` (default `""`) and `ANTHROPIC_MODEL` (default `claude-opus-4-8`)
- [ ] Dependency: `anthropic==2.16.0` in `requirements.txt`
- [ ] Two views in `clinician.py`, both `@role_required("CLINICIAN", "ADMIN")`:
  - `analyze_plan` → renders the page shell instantly (`clinician/analysis.html`)
  - `analyze_plan_result` → runs the analysis and returns **JSON** (the only JSON endpoint in the app); returns 400 if unconfigured or no logs, 502 on an API error
- [ ] `analysis.html` fetches the result asynchronously: spinner + skeleton while loading, then renders the text; a "Re-run analysis" button; graceful states for "not configured" and "no logs yet"
- [ ] Entry point: an "Analyse" action on the patient detail page

**Done when:** With a valid `ANTHROPIC_API_KEY`, opening a patient's analysis page shows a Claude-generated recovery summary; without the key it shows a friendly "not configured" message instead of erroring.

**Note:** Decision support only — it never auto-resolves alerts or changes plan state; the clinician makes the final call.

---

### Feature 15: Admin Registers Staff from the Dashboard
**Goal:** Let an admin create clinician/nurse (and other admin) logins from the app UI, not only from `/admin/`.

- [ ] `StaffRegistrationForm` (`forms.py`): username, first/last name, email, password (min 8), and a **role** picker limited to `CLINICIAN` ("Clinician / Nurse") and `ADMIN`. Rejects duplicate usernames. On save it `create_user`s with the chosen role and sets `is_staff=True` only for admins.
- [ ] Views in `core/views/staff.py`, both `@role_required("ADMIN")`:
  - `staff_list` → paginated directory of all admin/clinician accounts (`clinician/staff_list.html`)
  - `staff_new` → create form (`clinician/staff_form.html`), redirects to the list on success
- [ ] URLs: `/admin-staff/` and `/admin-staff/new/`
- [ ] A **Staff** sidebar link in `base_app.html`, shown only when `user.role == "ADMIN"`
- [ ] A **"+ Register clinician / nurse"** button on the dashboard, admin-only

**Done when:** An admin creates a clinician from the dashboard and that person can log in; a clinician visiting `/admin-staff/new/` gets a 403.

---

## 7. URL Map (Reference)

| URL | Role | Feature |
|---|---|---|
| `/` | public | 3 |
| `/login/`, `/logout/` | public | 2 |
| `/redirect/` | any | 2 |
| `/admin/` | admin | 4 |
| `/dashboard/` | clinician, admin | 9 |
| `/clinician/patients/` | clinician, admin | 5 |
| `/clinician/patients/new/` | clinician, admin | 5 |
| `/clinician/patients/<id>/` | clinician, admin | 5, 10, 11 |
| `/clinician/patients/<id>/plan/new/` | clinician, admin | 6 |
| `/clinician/patients/<id>/analyze/` | clinician, admin | 14 |
| `/clinician/patients/<id>/analyze/result/` (JSON) | clinician, admin | 14 |
| `/clinician/alerts/<id>/resolve/` | clinician, admin | 9 |
| `/clinician/plans/<id>/complete/` and `/readmit/` | clinician, admin | 11 |
| `/clinician/reports/` and `/clinician/reports/csv/` | clinician, admin | 12 |
| `/admin-staff/` and `/admin-staff/new/` | admin | 15 |
| `/patient/` | patient | 7, 10 |
| `/patient/log/` | patient | 7 |

---

## 8. Acceptance Checklist (from the book's UAT table)

| ID | Test | Expected |
|---|---|---|
| UAT-01 | Patient opens `/clinician/...` directly | 403 |
| UAT-02 | Patient enters pain = 12 | Rejected with error message |
| UAT-03 | Patient logs pain 9, mobility 20 | Alert flagged, shows on clinician dashboard |
| UAT-04 | Open patient with 7 logs | Dual-axis chart renders |
| UAT-05 | Clinician marks plan completed | Status becomes COMPLETED, KPI updates |

---

## 9. Explicitly Out of Scope (Don't Touch in 5 Hours)

- PostgreSQL setup (use SQLite; change `DATABASES` at the end if you have time)
- Audit logs, session timeout, PBKDF2 customization (Django already uses PBKDF2-SHA256 by default, so you get this free and can claim it)
- INPATIENT and POST_DISCHARGE screens
- SMS, email, push notifications
- Offline or mobile app
- ~~Predictive analytics~~ — superseded by **Feature 14 (Claude AI decision support)**, which provides retrospective analysis and suggested next steps (not predictive modelling)
- REST API or JavaScript frontend frameworks (the one exception is the single JSON endpoint behind the async AI analysis)
- ~~Custom admin UI for users (use Django admin)~~ — superseded by **Feature 15**: admins now register staff from the dashboard

---

## 10. If You Finish Early (Stretch, in Priority Order)

1. Highlight alert days with red dots on the chart
2. Patient "streak" or missed-log indicator on clinician patient list
3. Filter dashboard alerts by date
4. Edit patient profile page
5. Switch database to PostgreSQL

---

## 11. Suggested Folder Structure

```
config/                 # settings, urls (ANTHROPIC_API_KEY / ANTHROPIC_MODEL in settings.py)
core/
  models.py             # Feature 1, 8
  decorators.py         # Feature 2 (role_required)
  forms.py              # Features 5, 6, 7, 15 (StaffRegistrationForm)
  charts.py             # Feature 10 (build_trajectory)
  ai.py                 # Feature 14 (Claude decision support)
  views/
    auth.py             # Feature 2
    clinician.py        # Features 5, 6, 9, 11, 12, 14
    patient.py          # Feature 7
    staff.py            # Feature 15 (admin staff registration)
    public.py           # Feature 3 (home)
  urls.py
  management/commands/seed_demo.py   # Feature 13
templates/
  base.html  base_app.html  base_public.html  home.html  login.html
  clinician/ dashboard.html patient_list.html patient_form.html patient_detail.html
             plan_form.html reports.html analysis.html staff_list.html staff_form.html
  patient/   portal.html log_form.html
  partials/  pagination.html empty.html messages.html trajectory_chart.html
  errors/403.html
requirements.txt        # includes anthropic==2.16.0
```

---

## 12. Rules to Stay on Time

1. **Finish each feature end to end** (model, view, template, quick manual test) before starting the next.
2. **One template per page**, extending `base.html`. Don't over-style.
3. **Use Django built-ins** (auth, admin, ModelForm, messages) wherever possible.
4. **If a feature runs 10 minutes over, cut its optional bullets** and move on.
5. **Commit to git after every feature.**
