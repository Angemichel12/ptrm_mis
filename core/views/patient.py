from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from core.charts import build_trajectory
from core.decorators import role_required
from core.forms import RecoveryLogForm
from core.models import TreatmentPlan


def _active_plan(user):
    patient = getattr(user, "patient", None)
    if not patient:
        return None
    return patient.plans.filter(status=TreatmentPlan.Status.ACTIVE).first()


@role_required("PATIENT")
def portal(request):
    plan = _active_plan(request.user)
    today = timezone.localdate()
    context = {"plan": plan, "logs": [], "days_remaining": None, "logged_today": False}
    if plan:
        context["logs"] = plan.logs.order_by("-log_date")[:7]
        context["logged_today"] = plan.logs.filter(log_date=today).exists()
        if plan.end_date:
            context["days_remaining"] = (plan.end_date - today).days
    data = build_trajectory(plan)
    context.update(chart_labels=data["labels"], chart_mobility=data["mobility"],
                   chart_pain=data["pain"], chart_alerts=data["alerts"])
    return render(request, "patient/portal.html", context)


@role_required("PATIENT")
def log_submit(request):
    plan = _active_plan(request.user)
    if not plan:
        messages.error(request, "You have no active treatment plan.")
        return redirect("patient_portal")

    today = timezone.localdate()
    if plan.logs.filter(log_date=today).exists():
        messages.info(request, "You have already submitted today's log.")
        return redirect("patient_portal")

    form = RecoveryLogForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        log = form.save(commit=False)
        log.plan = plan
        log.log_date = today
        log.save()
        if log.has_alert:
            messages.error(request, "Alert: your recent values need attention. "
                                    "Your clinician has been notified.")
        else:
            messages.success(request, "Daily log submitted.")
        return redirect("patient_portal")
    return render(request, "patient/log_form.html", {"form": form, "plan": plan})
