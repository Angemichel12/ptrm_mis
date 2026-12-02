from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import redirect, render

from core.decorators import role_required
from core.forms import StaffRegistrationForm
from core.models import User

PAGE_SIZE = 10


@role_required("ADMIN")
def staff_list(request):
    staff = (User.objects.filter(role__in=[User.Role.ADMIN, User.Role.CLINICIAN])
             .order_by("role", "username"))
    page_obj = Paginator(staff, PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "clinician/staff_list.html",
                  {"staff": page_obj, "page_obj": page_obj})


@role_required("ADMIN")
def staff_new(request):
    form = StaffRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(
            request, f"{user.get_role_display()} account '{user.username}' created.")
        return redirect("staff_list")
    return render(request, "clinician/staff_form.html", {"form": form})
