from functools import wraps

from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from .models import Profile


def admin_profile(user):
    if user.is_authenticated and user.is_active and user.is_staff:
        phone = user.get_username()
        if settings.DEBUG and user.is_superuser and phone == "admin":
            phone = "+70000000001"
        return Profile.objects.filter(phone=phone, role=Profile.Role.ADMIN).first()
    return None


def catalog_permission(action="view"):
    def decorator(view):
        @wraps(view)
        def protected(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect_to_login(request.get_full_path(), reverse("shop:catalog_login"))
            actor = admin_profile(user)
            if actor is None or not user.has_perms(("shop.view_pizza", f"shop.{action}_pizza")):
                raise PermissionDenied
            return view(request, *args, actor=actor, **kwargs)

        return protected

    return decorator
