def build_trajectory(plan):
    """Return chart-ready lists (oldest first) for a plan's recovery logs."""
    if not plan:
        return {"labels": [], "mobility": [], "pain": [], "alerts": []}
    logs = plan.logs.order_by("log_date")
    return {
        "labels": [log.log_date.strftime("%b %d") for log in logs],
        "mobility": [log.mobility_index for log in logs],
        "pain": [log.pain_score for log in logs],
        "alerts": [log.has_alert for log in logs],
    }
