"""M06: respaldos privados y restauración únicamente en una base de pruebas vacía."""
import hashlib
import json
import os
import subprocess
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, connections
from django.utils import timezone

from principal.models import RespaldoBaseDatos, Bitacora


def _autorizar(usuario):
    if not usuario or not usuario.is_active or not (
        usuario.is_superuser or usuario.groups.filter(name='Administrador').exists()
    ):
        raise PermissionDenied('Operación exclusiva de administradores.')


def directorio_respaldos():
    ruta = Path(getattr(settings, 'CAYE_BACKUP_DIR', Path(settings.BASE_DIR).parent / 'CAYE_Respaldos')).resolve()
    ruta.mkdir(parents=True, exist_ok=True, mode=0o700)
    return ruta


def _herramienta(nombre):
    carpeta = Path(getattr(settings, 'CAYE_PG_BIN', r'C:\Program Files\PostgreSQL\19\bin'))
    ruta = carpeta / (nombre + '.exe' if os.name == 'nt' else nombre)
    if not ruta.is_file():
        raise ValidationError('No se encontró la herramienta PostgreSQL: ' + nombre)
    return str(ruta)


def _conexion():
    db = settings.DATABASES['default']
    if 'postgresql' not in db['ENGINE']:
        raise ValidationError('Se requiere PostgreSQL.')
    env = os.environ.copy()
    env['PGPASSWORD'] = str(db.get('PASSWORD') or '')
    args = ['--host', str(db.get('HOST') or 'localhost'), '--port', str(db.get('PORT') or 5432), '--username', str(db['USER']), '--no-password']
    return db, args, env


def _ejecutar(args, env):
    try:
        subprocess.run(args, env=env, check=True, capture_output=True, timeout=1800)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValidationError('La operación PostgreSQL falló. Revisa permisos, conexión y herramientas.') from exc


def _sha256(ruta):
    h = hashlib.sha256()
    with ruta.open('rb') as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b''):
            h.update(bloque)
    return h.hexdigest()


def _evento(datos):
    # Archivo externo a la BD: no desaparece al restaurar una copia.
    ruta = directorio_respaldos() / 'eventos.jsonl'
    with ruta.open('a', encoding='utf-8') as archivo:
        archivo.write(json.dumps({'fecha': timezone.now().isoformat(), **datos}, ensure_ascii=False) + '\n')


def generar_respaldo(usuario=None, *, tipo=RespaldoBaseDatos.Tipo.MANUAL, automatico=False):
    if automatico:
        if usuario is not None or tipo != RespaldoBaseDatos.Tipo.MENSUAL:
            raise ValidationError('Operación automática inválida.')
    else:
        _autorizar(usuario)
    if tipo not in RespaldoBaseDatos.Tipo.values:
        raise ValidationError('Tipo de respaldo inválido.')
    db, args, env = _conexion()
    carpeta = directorio_respaldos()
    periodo = timezone.localdate().replace(day=1) if tipo == RespaldoBaseDatos.Tipo.MENSUAL else None
    nombre = f'caye_{timezone.now():%Y%m%d_%H%M%S}_{uuid4().hex}.dump'
    ruta = carpeta / nombre
    parcial = carpeta / (nombre + '.partial')
    actor = usuario.get_username() if usuario else 'Sistema'
    try:
        respaldo = RespaldoBaseDatos.objects.create(tipo=tipo, nombre_archivo=nombre, nombre_base_datos=db['NAME'], realizado_por=usuario, nombre_usuario=actor, periodo_mensual=periodo)
    except IntegrityError:
        if periodo and RespaldoBaseDatos.objects.filter(periodo_mensual=periodo, tipo=tipo, estado__in=['PROCESANDO', 'COMPLETADO']).exists():
            raise ValidationError('Ya existe un respaldo mensual completado o en proceso.')
        raise
    try:
        _ejecutar([_herramienta('pg_dump'), *args, '--format=custom', '--file', str(parcial), '--dbname', str(db['NAME'])], env)
        _ejecutar([_herramienta('pg_restore'), '--list', str(parcial)], env)
        if parcial.stat().st_size == 0:
            raise ValidationError('El respaldo está vacío.')
        respaldo.sha256 = _sha256(parcial)
        respaldo.tamano_bytes = parcial.stat().st_size
        parcial.replace(ruta)
        respaldo.estado = RespaldoBaseDatos.Estado.COMPLETADO
        respaldo.mensaje = 'Archivo generado y catálogo del respaldo verificado.'
    except Exception:
        parcial.unlink(missing_ok=True)
        respaldo.estado = RespaldoBaseDatos.Estado.FALLIDO
        respaldo.mensaje = 'No se pudo completar el respaldo.'
    respaldo.fecha_fin = timezone.now()
    respaldo.save(update_fields=['sha256', 'tamano_bytes', 'estado', 'mensaje', 'fecha_fin'])
    _evento({'accion': 'respaldo', 'archivo': nombre, 'estado': respaldo.estado, 'sha256': respaldo.sha256, 'usuario': actor})
    Bitacora.objects.create(usuario=usuario, nombre_usuario=actor, accion='Generación de respaldo', modulo='M06', registro_afectado=nombre, descripcion=respaldo.mensaje)
    return respaldo


def verificar_respaldo(respaldo):
    if respaldo.estado != RespaldoBaseDatos.Estado.COMPLETADO or not respaldo.sha256:
        raise ValidationError('El respaldo no está completado.')
    carpeta = directorio_respaldos()
    ruta = (carpeta / respaldo.nombre_archivo).resolve()
    if ruta.parent != carpeta or not ruta.is_file() or ruta.stat().st_size != respaldo.tamano_bytes or _sha256(ruta) != respaldo.sha256:
        raise ValidationError('El archivo no existe o su integridad no coincide.')
    return ruta


def restaurar_en_pruebas(respaldo, usuario, *, confirmacion):
    """No modifica la BD operativa. Requiere una BD de pruebas previamente creada y vacía."""
    _autorizar(usuario)
    db, args, env = _conexion()
    destino = getattr(settings, 'CAYE_RESTORE_TEST_DB', '')
    if not destino or destino == db['NAME'] or not destino.endswith('_restauracion_prueba'):
        raise ValidationError('Configura una base de pruebas independiente con sufijo _restauracion_prueba.')
    if confirmacion != destino:
        raise ValidationError('La confirmación debe coincidir con la base de pruebas.')
    ruta = verificar_respaldo(respaldo)
    # Sin --clean ni --create: jamás borrar objetos existentes; los conflictos revierten la transacción.
    _evento({'accion': 'inicio_restauracion_prueba', 'archivo': respaldo.nombre_archivo, 'destino': destino, 'usuario': usuario.get_username()})
    try:
        _ejecutar([_herramienta('pg_restore'), *args, '--dbname', destino, '--single-transaction', '--exit-on-error', '--no-owner', '--no-privileges', str(ruta)], env)
    except ValidationError:
        _evento({'accion': 'restauracion_prueba_fallida', 'archivo': respaldo.nombre_archivo, 'destino': destino})
        raise
    _evento({'accion': 'restauracion_prueba_completada', 'archivo': respaldo.nombre_archivo, 'destino': destino, 'usuario': usuario.get_username()})
    Bitacora.objects.create(usuario=usuario, nombre_usuario=usuario.get_username(), accion='Restauración de prueba', modulo='M06', registro_afectado=respaldo.nombre_archivo, descripcion='Restauración en base independiente: ' + destino)
