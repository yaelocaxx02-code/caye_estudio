
from .models import Bitacora


def registrar_bitacora(
    usuario,
    accion,
    modulo,
    descripcion,
    registro_afectado=''
):

    return Bitacora.objects.create(
        usuario=usuario,
        nombre_usuario=usuario.get_username(),
        accion=accion,
        modulo=modulo,
        registro_afectado=registro_afectado,
        descripcion=descripcion
    )
