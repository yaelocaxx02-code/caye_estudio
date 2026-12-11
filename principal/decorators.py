
from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def administrador_requerido(view_func):

    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if (
            request.user.is_superuser
            or request.user.groups.filter(
                name='Administrador'
            ).exists()
        ):
            return view_func(request, *args, **kwargs)

        raise PermissionDenied

    return wrapper
