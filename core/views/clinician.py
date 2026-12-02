import csv

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core import ai
from core.charts import build_trajectory
from core.decorators import role_required
from core.forms import PatientRegistrationForm, TreatmentPlanForm
from core.models import Patient, RecoveryLog, TreatmentPlan

ACTIVE = TreatmentPlan.Status.ACTIVE
COMPLETED = TreatmentPlan.Status.COMPLETED
READMITTED = TreatmentPlan.Status.READMITTED
PAGE_SIZE = 10


def _querystring(request):
    """Current GET params minus 'page', so pagination links keep active filters."""
    params = request.GET.copy()
    params.pop("page", None)
    return params.urlencode()


@role_required("CLINICIAN", "ADMIN")
def dashboard(request):
    unresolved = (RecoveryLog.objects.filter(has_alert=True, alert_resolved=False)
                  .select_related("plan__patient").order_by("-log_date"))
    context = {
        "total_patients": Patient.objects.count(),
        "active_plans_count": TreatmentPlan.objects.filter(status=ACTIVE).count(),
        "critical_alerts": unresolved.count(),
        "completed_count": TreatmentPlan.objects.filter(status=COMPLETED).count(),
        "unresolved": unresolved,
        "recent_logs": RecoveryLog.objects.select_related("plan__patient").order_by("-log_date", "-id")[:10],
        "active_plans": TreatmentPlan.objects.filter(status=ACTIVE).select_related("patient"),
    }
    return render(request, "clinician/dashboard.html", context)


@role_required("CLINICIAN", "ADMIN")
@require_POST
def resolve_alert(request, log_id):
    log = get_object_or_404(RecoveryLog, id=log_id)
    log.alert_resolved = True
    log.resolved_by = request.user
    log.resolved_at = timezone.now()
    log.save()
    messages.success(request, "Alert resolved.")
    return redirect(request.META.get("HTTP_REFERER") or "dashboard")


@role_required("CLINICIAN", "ADMIN")
@require_POST
def set_plan_status(request, plan_id, new_status):
    plan = get_object_or_404(TreatmentPlan, id=plan_id)
    if plan.status != ACTIVE:
        messages.error(request, "Only an active plan can change state.")
    elif new_status == COMPLETED and plan.logs.filter(has_alert=True, alert_resolved=False).exists():
        messages.error(request, "Resolve all alerts before completing this plan.")
    else:
        plan.status = new_status
        if new_status == COMPLETED and not plan.end_date:
            plan.end_date = timezone.localdate()
        plan.save()
        messages.success(request, f"Plan marked {plan.get_status_display()}.")
    return redirect("patient_detail", patient_id=plan.patient_id)


def _current_plan(patient):
    return (patient.plans.filter(status=ACTIVE).first()
            or patient.plans.order_by("-created_at").first())


@role_required("CLINICIAN", "ADMIN")
def analyze_plan(request, patient_id):
    """Render the analysis page shell instantly; the result is fetched async."""
    patient = get_object_or_404(Patient, id=patient_id)
    plan = _current_plan(patient)
    if not plan:
        messages.error(request, "This patient has no treatment plan to analyse.")
        return redirect("patient_detail", patient_id=patient.id)
    return render(request, "clinician/analysis.html",
                  {"patient": patient, "plan": plan,
                   "configured": ai.is_configured(), "has_logs": plan.logs.exists()})


@role_required("CLINICIAN", "ADMIN")
def analyze_plan_result(request, patient_id):
    """Run the Claude analysis and return it as JSON (called by the page's spinner)."""
    patient = get_object_or_404(Patient, id=patient_id)
    plan = _current_plan(patient)
    if not plan or not plan.logs.exists():
        return JsonResponse({"error": "There are no recovery logs yet to analyse."}, status=400)
    if not ai.is_configured():
        return JsonResponse({"error": "AI analysis is not configured. Add your "
                                      "ANTHROPIC_API_KEY to the .env file."}, status=400)
    try:
        return JsonResponse({"analysis": ai.analyze_treatment_plan(plan)})
    except Exception as exc:
        return JsonResponse({"error": f"Could not generate the analysis: {exc}"}, status=502)


@role_required("CLINICIAN", "ADMIN")
def reports(request):
    logs = RecoveryLog.objects.all()
    total_logs = logs.count()
    alert_count = logs.filter(has_alert=True).count()
    averages = logs.aggregate(pain=Avg("pain_score"), mobility=Avg("mobility_index"))
    plans_by_status = [
        {"label": label, "count": TreatmentPlan.objects.filter(status=value).count()}
        for value, label in TreatmentPlan.Status.choices
    ]
    return render(request, "clinician/reports.html", {
        "total_logs": total_logs,
        "alert_count": alert_count,
        "alert_rate": (alert_count / total_logs * 100) if total_logs else 0,
        "avg_pain": averages["pain"],
        "avg_mobility": averages["mobility"],
        "plans_by_status": plans_by_status,
    })


@role_required("CLINICIAN", "ADMIN")
def reports_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="recovery_logs.csv"'
    writer = csv.writer(response)
    writer.writerow(["Patient", "Diagnosis", "Date", "Pain", "Mobility",
                     "Medication taken", "Alert", "Resolved"])
    logs = RecoveryLog.objects.select_related("plan__patient").order_by("log_date")
    for log in logs:
        writer.writerow([
            log.plan.patient, log.plan.diagnosis, log.log_date, log.pain_score,
            log.mobility_index, "Yes" if log.medication_taken else "No",
            "Yes" if log.has_alert else "No", "Yes" if log.alert_resolved else "No",
        ])
    return response


@role_required("CLINICIAN", "ADMIN")
def patient_list(request):
    query = request.GET.get("q", "").strip()
    patients = Patient.objects.all().order_by("first_name", "last_name")
    if query:
        patients = patients.filter(
            Q(first_name__icontains=query) | Q(last_name__icontains=query))
    page_obj = Paginator(patients, PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "clinician/patient_list.html",
                  {"patients": page_obj, "page_obj": page_obj,
                   "query": query, "querystring": _querystring(request)})


@role_required("CLINICIAN", "ADMIN")
def patient_new(request):
    form = PatientRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        patient = form.save()
        messages.success(request, f"Patient {patient} registered.")
        return redirect("patient_detail", patient_id=patient.id)
    return render(request, "clinician/patient_form.html", {"form": form})


@role_required("CLINICIAN", "ADMIN")
def patient_detail(request, patient_id):
    patient = get_object_or_404(Patient, id=patient_id)
    show = request.GET.get("show")
    logs = (RecoveryLog.objects.filter(plan__patient=patient)
            .select_related("plan").order_by("-log_date"))
    if show == "alerts":
        logs = logs.filter(has_alert=True)
    page_obj = Paginator(logs, PAGE_SIZE).get_page(request.GET.get("page"))
    active_plan = patient.plans.filter(status=ACTIVE).first()
    chart_plan = active_plan or patient.plans.order_by("-created_at").first()
    data = build_trajectory(chart_plan)
    return render(request, "clinician/patient_detail.html",
                  {"patient": patient, "plans": patient.plans.all(),
                   "logs": page_obj, "page_obj": page_obj, "show": show,
                   "querystring": _querystring(request), "active_plan": active_plan,
                   "chart_labels": data["labels"], "chart_mobility": data["mobility"],
                   "chart_pain": data["pain"], "chart_alerts": data["alerts"]})


@role_required("CLINICIAN", "ADMIN")
def plan_new(request, patient_id):
    patient = get_object_or_404(Patient, id=patient_id)
    if patient.plans.filter(status=TreatmentPlan.Status.ACTIVE).exists():
        messages.error(request, "This patient already has an active plan.")
        return redirect("patient_detail", patient_id=patient.id)
    form = TreatmentPlanForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        plan = form.save(commit=False)
        plan.patient = patient
        plan.save()
        messages.success(request, "Treatment plan assigned.")
        return redirect("patient_detail", patient_id=patient.id)
    return render(request, "clinician/plan_form.html", {"form": form, "patient": patient})
