from django.urls import path

from core.views import auth, clinician, patient, public, staff

urlpatterns = [
    path("", public.home, name="home"),
    path("redirect/", auth.home_redirect, name="home_redirect"),
    path("dashboard/", clinician.dashboard, name="dashboard"),
    path("clinician/patients/", clinician.patient_list, name="patient_list"),
    path("clinician/patients/new/", clinician.patient_new, name="patient_new"),
    path("clinician/patients/<int:patient_id>/", clinician.patient_detail, name="patient_detail"),
    path("clinician/patients/<int:patient_id>/plan/new/", clinician.plan_new, name="plan_new"),
    path("clinician/patients/<int:patient_id>/analyze/", clinician.analyze_plan, name="analyze_plan"),
    path("clinician/patients/<int:patient_id>/analyze/result/", clinician.analyze_plan_result, name="analyze_plan_result"),
    path("clinician/alerts/<int:log_id>/resolve/", clinician.resolve_alert, name="resolve_alert"),
    path("clinician/plans/<int:plan_id>/complete/", clinician.set_plan_status,
         {"new_status": "COMPLETED"}, name="plan_complete"),
    path("clinician/plans/<int:plan_id>/readmit/", clinician.set_plan_status,
         {"new_status": "READMITTED"}, name="plan_readmit"),
    path("clinician/reports/", clinician.reports, name="reports"),
    path("clinician/reports/csv/", clinician.reports_csv, name="reports_csv"),
    path("admin-staff/", staff.staff_list, name="staff_list"),
    path("admin-staff/new/", staff.staff_new, name="staff_new"),
    path("patient/", patient.portal, name="patient_portal"),
    path("patient/log/", patient.log_submit, name="patient_log"),
]
