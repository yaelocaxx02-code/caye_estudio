
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out
)
from django.dispatch import receiver
from .utils import registrar_bitacora


@receiver(user_logged_in)
def registrar_inicio_sesion(sender, request, user, **kwargs):

    registrar_bitacora(
        usuario=user,
        accion='Inicio de sesión',
        modulo='M01',
        registro_afectado=(
            f'ID {user.id} - {user.get_username()}'
        ),
        descripcion=(
            f'El usuario {user.get_username()} '
            'inició sesión correctamente.'
        )
    )


@receiver(user_logged_out)
def registrar_cierre_sesion(sender, request, user, **kwargs):

    if user is not None and user.is_authenticated:

        registrar_bitacora(
            usuario=user,
            accion='Cierre de sesión',
            modulo='M01',
            registro_afectado=(
                f'ID {user.id} - {user.get_username()}'
            ),
            descripcion=(
                f'El usuario {user.get_username()} '
                'cerró sesión.'
            )
        )
