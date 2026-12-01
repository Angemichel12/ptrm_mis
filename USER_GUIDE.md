# PTRM-MIS — User Guide & Testing Manual

**Patient Treatment and Recovery Monitoring MIS — Kabeza Health Center**

This guide explains how to run the system, what each type of user can do, and how
to test every feature step by step.

---

## 1. Quick Start

### 1.1 Run the system

From the project folder (`D:\projects\ptrm_mis`):

```
venv\Scripts\python manage.py runserver
```

Then open **http://127.0.0.1:8000/** in your browser.

To stop the server, press `Ctrl + C` in the terminal.

### 1.2 Load demo data (recommended before testing)

This creates all the users, patients, treatment plans and 14 days of recovery logs
(including two real alert cases) so you have something to test against:

```
venv\Scripts\python manage.py seed_demo
```

> ⚠️ `seed_demo` resets the demo data every time you run it (it deletes existing
> patients, plans and logs, but keeps the admin superuser). Run it once to get a
> clean, known state.

### 1.3 Demo logins

| Role | Username | Password |
|---|---|---|
| **Admin** | `admin` | `admin12345` |
| **Clinician / Nurse** | `nurse` | `nurse12345` |
| **Patient** | `john.doe` | `patient12345` |
| Patient | `mary.smith` | `patient12345` |
| Patient | `peter.jones` | `patient12345` |
| Patient | `sarah.brown` | `patient12345` |
| Patient | `david.lee` | `patient12345` |

> These are demo passwords only. Change them before using the system for real.

---

## 2. The Three Roles at a Glance

The system has **role-based access control (RBAC)**. Your role is stored on your
account, and it decides which pages you can open. If you try to open a page your
role is not allowed to see, you get a **403 Access Denied** page.

| Capability | Admin | Clinician / Nurse | Patient |
|---|:---:|:---:|:---:|
| Sign in / sign out | ✅ | ✅ | ✅ |
| Manage user accounts & roles (Django admin) | ✅ | ❌ | ❌ |
| Register & list patients | ✅ | ✅ | ❌ |
| Assign treatment plans | ✅ | ✅ | ❌ |
| View clinical dashboard (KPIs, alerts) | ✅ | ✅ | ❌ |
| Resolve clinical alerts | ✅ | ✅ | ❌ |
| View recovery trajectory charts | ✅ | ✅ | ✅ (own) |
| Complete / readmit a plan | ✅ | ✅ | ❌ |
| Generate reports & export CSV | ✅ | ✅ | ❌ |
| Submit a daily recovery log | ❌ | ❌ | ✅ |
| View own care plan schedule | ❌ | ❌ | ✅ |

After logging in, each role is automatically sent to the right landing page:

- **Patient** → `/patient/` (My Recovery)
- **Clinician / Admin** → `/dashboard/` (Clinical Dashboard)

---

## 3. What the ADMIN can do

The admin manages **user accounts and roles**. There is no custom screen for this —
the admin uses the built-in **Django admin site**.

### How to use it
1. Sign in as `admin` / `admin12345`.
2. Go to **http://127.0.0.1:8000/admin/**.
3. From here you can:
   - **Add a user** (Users → Add). Set a username, password, and **role**
     (`Admin`, `Clinician / Nurse`, or `Patient`).
   - **Change a user's role** or reset a password.
   - **View or edit** any Patient, Treatment plan or Recovery log record directly.

> **Tip:** The quickest way to create a *patient* (login + clinical profile in one
> step) is the clinician screen in Section 4.2 — not the Django admin. Use the
> Django admin mainly to create **clinician** or **admin** accounts.

---

## 4. What the CLINICIAN / NURSE can do

The clinician is the main user of the system. After signing in as
`nurse` / `nurse12345`, you land on the **Clinical Dashboard**. Use the **left
sidebar** to move between Dashboard, Patients and Reports. Your account menu
(sign out) is the **profile icon at the top right**.

### 4.1 Monitor the dashboard — `/dashboard/`
- Four **KPI cards**: Total patients, Active plans, Critical alerts (unresolved),
  Completed plans.
- **Unresolved alerts** table — every flagged log that still needs attention, with
  the patient, date, pain, mobility, the reason(s), a **Resolve** button and a
  **View patient** link.
- **Recent logs** (last 10) with a Normal / Alert badge.
- **Active plans** table.

### 4.2 Register a patient — `/clinician/patients/new/`
- Sidebar → **Patients** → **+ Register patient**.
- Fill in username, a temporary password, name, date of birth and phone.
- This creates **both** the login account (role = Patient) **and** the clinical
  profile at once. Give the temporary password to the patient.

### 4.3 Find & view patients — `/clinician/patients/`
- Sidebar → **Patients** shows the list; use the **search box** to filter by name.
- Click **View** to open a patient. The patient page shows profile, treatment
  plans, the **dual-axis recovery chart**, and all recovery logs.

### 4.4 Assign a treatment plan
- On a patient page, click **+ Assign plan**.
- Enter diagnosis, start date and (optional) end date. The plan starts as
  **Active recovery**.
- A patient can only have **one active plan at a time** — the button disappears
  once an active plan exists.

### 4.5 Review and resolve alerts
- On the dashboard, click **Resolve** next to an alert. It records who resolved it
  and when, and the alert drops off the unresolved list.

### 4.6 Complete or readmit a plan
- On a patient page (with an active plan) use **Mark Completed** or
  **Mark Readmitted**.
- **Mark Completed is blocked while the patient has unresolved alerts** — resolve
  them first.
- Once a plan is completed or readmitted, the patient can **no longer submit logs**
  for it.

### 4.7 Generate reports — `/clinician/reports/`
- Sidebar → **Reports**. Shows total logs, alert count, alert rate, average pain,
  average mobility and plans by status.
- **Print** button for a clean printout (the sidebar/buttons are hidden on print).
- **Export CSV** downloads every recovery log as a spreadsheet file.

---

## 5. What the PATIENT can do

After signing in as a patient (e.g. `john.doe` / `patient12345`) you land on
**My Recovery** (`/patient/`).

### 5.1 View the care plan schedule — `/patient/`
- See the current diagnosis, start/end dates and **days remaining**.
- See the **recovery trajectory chart** and the **last 7 logs**.

### 5.2 Submit a daily recovery log — `/patient/log/`
- Click **Submit today's log**.
- Enter **pain (0–10)**, **mobility (0–100%)**, tick whether you **took your
  medication**, and add any symptoms.
- Rules:
  - You can submit **one log per day**. If today's log already exists, the page
    shows "Today's log submitted ✓" instead of the form.
  - Invalid values (e.g. pain = 12) are **rejected with an error message**.
  - If your values trigger an alert, you'll see a red notice:
    *"Your clinician has been notified."*

A patient can only ever see **their own** data. They cannot open the dashboard,
patient list or reports (those return 403).

---

## 6. How the Alert Engine Works (reference)

Every time a patient submits a log, the system automatically flags it as an
**alert** if **any** of these are true:

| Rule | Condition |
|---|---|
| High pain | pain score **≥ 8** / 10 |
| Low mobility | mobility index **≤ 25%** |
| Medication non-compliance | medication not taken **2 days in a row** |

Flagged logs appear in the clinician's **Unresolved alerts** list until a clinician
resolves them.

**Care states of a plan:** `Active recovery` → `Completed` **or** `Readmitted`.

---

## 7. How to Test the System

### 7.1 Set up a clean test
```
venv\Scripts\python manage.py seed_demo
venv\Scripts\python manage.py runserver
```
Open http://127.0.0.1:8000/.

### 7.2 Full walkthrough (all three roles)

**As a Patient** (`john.doe` / `patient12345`)
1. Sign in → you land on **My Recovery**.
2. Confirm you see the care plan, days remaining, chart and recent logs.
3. Click **Submit today's log**, enter pain **9**, mobility **20**, submit.
4. You should see the red *"clinician has been notified"* notice (these values
   trigger an alert).
5. Sign out (profile menu, top right).

**As a Clinician** (`nurse` / `nurse12345`)
1. Sign in → you land on the **Dashboard**.
2. The **Critical alerts** KPI should be non-zero, and John Doe's new alert should
   appear in the **Unresolved alerts** table with reasons "High pain (9/10),
   Low mobility (20%)".
3. Click **View patient** on John Doe → check the **dual-axis chart** renders.
4. Go back to the dashboard and click **Resolve** on the alert → it disappears and
   the KPI drops.
5. Open a patient with no unresolved alerts (e.g. Mary Smith) → **Mark Completed**.
   The **Completed plans** KPI goes up by one.
6. Sidebar → **Patients** → register a brand-new patient.
7. Sidebar → **Reports** → check the numbers, click **Export CSV** and open it.

**As the Admin** (`admin` / `admin12345`)
1. Sign in, go to **http://127.0.0.1:8000/admin/**.
2. Add a new **Clinician** user and confirm they can sign in and reach the
   dashboard.

### 7.3 Acceptance checklist (the 5 official test cases)

| ID | Test | How to do it | Expected result |
|---|---|---|---|
| **UAT-01** | Access control | As a patient, type `http://127.0.0.1:8000/dashboard/` in the URL bar | **403 Access Denied** page |
| **UAT-02** | Input validation | As a patient, submit a log with pain = **12** | Rejected with an error message; form is not saved |
| **UAT-03** | Alert flagging | As a patient, submit pain **9**, mobility **20** | Log is flagged; appears on the clinician dashboard |
| **UAT-04** | Chart rendering | As a clinician, open a patient who has several logs | Dual-axis mobility/pain chart renders |
| **UAT-05** | Plan completion | As a clinician, mark an alert-free active plan **Completed** | Status becomes Completed; dashboard Completed KPI increases |

### 7.4 Quick things to verify
- Logging in as each role sends you to the correct landing page.
- The **left sidebar** only shows links your role is allowed to use.
- The **profile menu** (top right) signs you out and returns you to the home page.
- A patient can only submit **one log per day**.
- "Mark Completed" is blocked while a patient has unresolved alerts.

---

## 8. URL Reference

| URL | Who | Purpose |
|---|---|---|
| `/` | Everyone | Home / landing page |
| `/login/`, `/logout/` | Everyone | Sign in / out |
| `/admin/` | Admin | Manage users & records |
| `/dashboard/` | Clinician, Admin | KPIs, alerts, recent logs |
| `/clinician/patients/` | Clinician, Admin | Patient list + search |
| `/clinician/patients/new/` | Clinician, Admin | Register a patient |
| `/clinician/patients/<id>/` | Clinician, Admin | Patient detail + chart |
| `/clinician/patients/<id>/plan/new/` | Clinician, Admin | Assign a plan |
| `/clinician/reports/` | Clinician, Admin | Report + print |
| `/clinician/reports/csv/` | Clinician, Admin | CSV export |
| `/patient/` | Patient | My Recovery (care plan + chart) |
| `/patient/log/` | Patient | Submit daily log |

---

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| "That username is already taken" when registering | Pick a different username; usernames are unique. |
| Patient can't submit a log | They may have already logged today, or their plan is Completed/Readmitted (no active plan). |
| "Mark Completed" does nothing / shows an error | The patient still has unresolved alerts — resolve them first. |
| Chart says "Not enough data yet" | That plan has no logs yet. Submit at least one. |
| Images don't load | Make sure you run via `manage.py runserver` (it serves files from `static/`). |
| Want a fresh start | Re-run `venv\Scripts\python manage.py seed_demo`. |
