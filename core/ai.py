"""Claude-powered decision support: summarise a treatment plan's recovery logs."""
import anthropic
from django.conf import settings

SYSTEM_PROMPT = """You are a clinical decision-support assistant for clinicians and \
nurses at Kabeza Health Center, which monitors patients recovering at home after \
discharge.

You are given one patient's treatment plan and their daily recovery logs: \
self-reported pain (0-10), mobility index (0-100%), and whether they took their \
medication. A log is auto-flagged as an ALERT when pain >= 8, mobility <= 25%, or \
medication was missed two days in a row.

Analyse the recovery trajectory and help the clinician decide what to do next. \
Respond in plain text (no markdown symbols such as # or *). Use exactly these three \
sections, each an UPPERCASE heading on its own line:

RECOVERY TRAJECTORY
(Is the patient improving, plateauing, or deteriorating? Reference the trend in pain \
and mobility.)

KEY CONCERNS
(Short lines starting with "- " for each risk or red flag: high pain, low mobility, \
missed medication, flagged alerts. If there are none, say so.)

SUGGESTED NEXT STEPS
(2-4 concrete, practical actions for the clinician, each starting with "- ".)

Be concise and specific to the data provided. Do not invent values. Finish with one \
final line, exactly:
Decision support only - the clinician makes the final clinical decision."""


def is_configured():
    return bool(settings.ANTHROPIC_API_KEY)


def _build_prompt(plan):
    patient = plan.patient
    lines = [
        f"Patient: {patient.first_name} {patient.last_name}",
        f"Date of birth: {patient.date_of_birth}",
        f"Diagnosis: {plan.diagnosis}",
        f"Plan status: {plan.get_status_display()}",
        f"Monitoring period: {plan.start_date} to {plan.end_date or 'ongoing'}",
        "",
        "Daily recovery logs (oldest first):",
        "date | pain(0-10) | mobility(%) | medication_taken | status",
    ]
    logs = plan.logs.order_by("log_date")
    for log in logs:
        lines.append(
            f"{log.log_date} | {log.pain_score} | {log.mobility_index} | "
            f"{'yes' if log.medication_taken else 'NO'} | "
            f"{'ALERT' if log.has_alert else 'ok'}")
    if not logs:
        lines.append("(no logs submitted yet)")
    return "\n".join(lines)


def analyze_treatment_plan(plan):
    """Return Claude's decision-support analysis for a plan, as plain text."""
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": _build_prompt(plan)}],
    )
    return "".join(block.text for block in response.content if block.type == "text")
