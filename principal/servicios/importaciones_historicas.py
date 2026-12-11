"""M06: importación académica de expedientes históricos, sin sobrescritura."""
import csv
import io
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction, connection
from django.utils import timezone
from openpyxl import load_workbook
from ..models import Colonia, ProcesoElectivo, Expediente, ImportacionHistorica, DetalleImportacion
from ..forms import ExpedienteForm
from ..utils import registrar_bitacora

COLUMNAS = ('numero_expediente', 'colonia', 'proceso_electivo', 'fecha_recepcion', 'hora_recepcion', 'observaciones')
MAX_FILAS = 5000
MAX_BYTES = 10 * 1024 * 1024


def _autorizar(usuario):
    if not usuario.is_authenticated or not usuario.is_active or not (usuario.is_superuser or usuario.groups.filter(name='Administrador').exists()):
        raise PermissionDenied


def _texto(valor):
    if valor is None:
        return ''
    if hasattr(valor, 'isoformat'):
        from datetime import datetime
        if isinstance(valor, datetime):
            return valor.date().isoformat()
        return valor.isoformat()
    return str(valor).strip()


def leer_archivo(archivo):
    archivo.seek(0)
    contenido = archivo.read(MAX_BYTES + 1)
    if not contenido or len(contenido) > MAX_BYTES:
        raise ValidationError('Archivo vacío o superior a 10 MB.')
    extension = Path(archivo.name).suffix.lower()
    libro = None
    try:
        if extension == '.csv':
            filas = csv.reader(io.StringIO(contenido.decode('utf-8-sig')), strict=True)
        elif extension == '.xlsx':
            with ZipFile(io.BytesIO(contenido)) as z:
                if sum(i.file_size for i in z.infolist()) > 50 * 1024 * 1024:
                    raise ValidationError('El Excel descomprimido supera el límite permitido.')
            libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=False, keep_links=False)
            if len(libro.worksheets) != 1:
                raise ValidationError('Utiliza un archivo con una sola hoja.')
            hoja = libro.worksheets[0]
            if hoja.max_column and hoja.max_column > len(COLUMNAS):
                raise ValidationError('El archivo contiene columnas adicionales.')
            filas = hoja.iter_rows(values_only=True)
        else:
            raise ValidationError('Formato no permitido.')
        encabezado = tuple(_texto(v) for v in next(filas, ()))
        if encabezado != COLUMNAS:
            raise ValidationError('Los encabezados deben coincidir con la plantilla de importación.')
        registros = []
        for numero, fila in enumerate(filas, 2):
            if numero > MAX_FILAS + 1:
                raise ValidationError('Máximo 5000 filas por archivo.')
            valores = [_texto(v) for v in fila]
            if not any(valores):
                continue
            if len(valores) != len(COLUMNAS) or any(len(v) > 2000 or v.startswith('=') for v in valores):
                registros.append({'fila': numero, 'datos': {}, 'error': 'Columnas incorrectas, fórmula o texto demasiado largo.'})
            else:
                registros.append({'fila': numero, 'datos': dict(zip(COLUMNAS, valores)), 'error': ''})
        if not registros:
            raise ValidationError('No hay registros para importar.')
        return {'nombre_archivo': Path(archivo.name).name[:255], 'sha256': sha256(contenido).hexdigest(), 'registros': registros}
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError('No se pudo leer el archivo. Revisa su formato.') from exc
    finally:
        if libro is not None:
            libro.close()


def _evaluar(registro, vistos):
    datos = registro['datos']
    referencia = datos.get('numero_expediente', '')
    resultado = {'fila': registro['fila'], 'referencia': referencia[:255], 'estado': 'RECHAZADO', 'mensaje': registro['error'], 'expediente': None}
    if registro['error']:
        return resultado, None
    clave = referencia.casefold()
    if clave and (clave in vistos or Expediente.objects.filter(numero_expediente__iexact=referencia).exists()):
        resultado.update(estado='DUPLICADO', mensaje='Número de expediente repetido en el archivo o en la base de datos.')
        return resultado, None
    if clave:
        vistos.add(clave)
    colonias = list(Colonia.objects.filter(nombre__iexact=datos['colonia'], activa=True)[:2])
    procesos = list(ProcesoElectivo.objects.filter(nombre__iexact=datos['proceso_electivo'], activo=True)[:2])
    if len(colonias) != 1 or len(procesos) != 1:
        resultado['mensaje'] = 'La colonia y el proceso deben existir, estar activos y ser inequívocos.'
        return resultado, None
    formulario = ExpedienteForm({**datos, 'colonia': colonias[0].pk, 'proceso_electivo': procesos[0].pk})
    if not formulario.is_valid():
        resultado['mensaje'] = '; '.join(f'{campo}: {", ".join(errores)}' for campo, errores in formulario.errors.items())
        return resultado, None
    resultado.update(estado='VALIDO', mensaje='Registro listo para importar.')
    return resultado, formulario


def previsualizar_importacion(archivo, usuario):
    _autorizar(usuario)
    lote = leer_archivo(archivo)
    vistos = set()
    resultados = [_evaluar(r, vistos)[0] for r in lote['registros']]
    return lote, resultados


@transaction.atomic
def confirmar_importacion(lote, usuario):
    _autorizar(usuario)
    # Serializa escrituras sobre expedientes y catálogos durante la importación.
    with connection.cursor() as cursor:
        cursor.execute('LOCK TABLE colonias, procesos_electivos, expedientes IN SHARE ROW EXCLUSIVE MODE')
    importacion = ImportacionHistorica.objects.create(nombre_archivo=lote['nombre_archivo'], sha256=lote['sha256'], realizado_por=usuario, nombre_usuario=usuario.get_username())
    vistos = set()
    conteos = {'IMPORTADO': 0, 'DUPLICADO': 0, 'RECHAZADO': 0}
    for registro in lote['registros']:
        resultado, formulario = _evaluar(registro, vistos)
        expediente = None
        if formulario is not None:
            expediente = formulario.save(commit=False)
            expediente.creado_por = usuario
            # No se infiere una etapa jurídica a partir del archivo.
            expediente.etapa = ''
            expediente.full_clean()
            expediente.save()
            resultado.update(estado='IMPORTADO', mensaje='Expediente registrado.')
        estado = resultado['estado']
        conteos[estado] += 1
        DetalleImportacion.objects.create(importacion=importacion, numero_fila=resultado['fila'], estado=estado, referencia=resultado['referencia'], mensaje=resultado['mensaje'], expediente=expediente)
    importacion.total_registros = sum(conteos.values())
    importacion.registros_importados = conteos['IMPORTADO']
    importacion.registros_duplicados = conteos['DUPLICADO']
    importacion.registros_rechazados = conteos['RECHAZADO']
    importacion.estado = ImportacionHistorica.Estado.COMPLETADA
    importacion.fecha_fin = timezone.now()
    importacion.save()
    registrar_bitacora(usuario, 'Importación histórica', 'M06', f'Resultados: {conteos}', str(importacion.pk))
    return importacion
