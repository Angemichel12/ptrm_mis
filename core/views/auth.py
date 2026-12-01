from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


@login_required
def home_redirect(request):
    """Send each role to its landing page after login."""
    if request.user.role == "PATIENT":
        return redirect("patient_portal")
    return redirect("dashboard")
