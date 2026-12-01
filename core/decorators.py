from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import render


def role_required(*roles):
    """Allow the view only for the given roles; otherwise render a 403 page."""
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                return render(request, "errors/403.html", status=403)
            return view(request, *args, **kwargs)
        return wrapper
    return decorator
