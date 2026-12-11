"""Servicio M04. Las plantillas deben utilizar el contrato de contexto aquí definido."""
from io import BytesIO
from pathlib import Path
from datetime import date, time
from hashlib import sha256

from django.conf import settings
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.db.models import Max
from django.utils.text import slugify
from docxtpl import DocxTemplate
from docx import Document
from num2words import num2words
import re
from jinja2 import Environment, StrictUndefined

from ..models import (Expediente, Planilla, Integrante, DatosRecepcion,
                      DatosEleccion, ResolucionPlanilla, ResolucionEleccion,
                      DocumentoGenerado)
from ..utils import registrar_bitacora

T = DocumentoGenerado.Tipo
PLANTILLAS = {
    T.RECEPCION: '01_acta_recepcion.docx',
    T.PROCEDENCIA: '02_dictamen_procedencia.docx',
    T.CONSTANCIA: '03_constancia_procedencia.docx',
    T.PLANEACION: '04_convenio_planeacion.docx',
    T.COMPUTO: '05_acta_computo_final.docx',
    T.VALIDEZ: '06_dictamen_validez.docx',
    T.MAYORIA: '07_constancia_mayoria.docx',
}
TIPOS_PLANILLA = {T.RECEPCION, T.PROCEDENCIA, T.CONSTANCIA}
MESES = ('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre').split()


def letras(votos):
    return num2words(int(votos), lang='es').upper()


def preparar_plantilla(contenido, tipo):
    # Retirar la macro antigua solo en memoria, sin alterar el Word original.
    if tipo != T.COMPUTO:
        return BytesIO(contenido)
    documento = Document(BytesIO(contenido))
    for parrafo in documento.paragraphs:
        for run in parrafo.runs:
            if '{% macro letras(n) %}' in run.text:
                texto, cantidad = re.subn(
                    r'\{% macro letras\(n\) %\}.*?\{% endmacro %\}',
                    '', run.text, flags=re.DOTALL)
                if cantidad != 1:
                    raise ValidationError('No se pudo retirar la macro de votos en letra.')
                run.text = texto
    salida = BytesIO()
    documento.save(salida)
    salida.seek(0)
    return salida


def formato(valor):
    if isinstance(valor, date):
        return f'{valor.day} de {MESES[valor.month-1]} de {valor.year}'
    if isinstance(valor, time):
        return valor.strftime('%H:%M')
    return valor


def datos(objeto, campos):
    return {campo: formato(getattr(objeto, campo)) for campo in campos.split()}


def exigir(objeto, campos):
    faltantes = [campo.replace('_', ' ') for campo in campos.split()
                 if getattr(objeto, campo) is None or getattr(objeto, campo) == '']
    if faltantes:
        raise ValidationError('Completa los datos: ' + ', '.join(faltantes))


def integrantes(planilla):
    filas = []
    for cargo, etiqueta in Integrante.Cargo.choices:
        fila = {'cargo': etiqueta}
        for tipo, clave in [(Integrante.Tipo.PROPIETARIO, 'propietario'),
                            (Integrante.Tipo.SUPLENTE, 'suplente')]:
            persona = planilla.integrantes.filter(activo=True, tipo=tipo, cargo=cargo).first()
            if not persona:
                raise ValidationError(f'Falta {etiqueta} ({clave}) en {planilla.nombre}.')
            fila[clave] = {'nombre': persona.nombre_completo, **datos(persona, 'entrega_ine entrega_constancia_vecindad entrega_acta_nacimiento')}
        filas.append(fila)
    return filas


def obtener(modelo, **filtros):
    objeto = modelo.objects.filter(**filtros).first()
    if objeto is None:
        raise ValidationError(f'Falta registrar {modelo._meta.verbose_name}.')
    return objeto


def contexto_documento(expediente, tipo, planilla=None):
    proceso = expediente.proceso_electivo
    exigir(proceso, 'periodo_inicio periodo_fin fecha_eleccion')
    contexto = {'numero_expediente': expediente.numero_expediente,
                'colonia': expediente.colonia.nombre, 'periodo': proceso.periodo,
                **datos(proceso, 'periodo_inicio periodo_fin fecha_eleccion'),
                **datos(expediente, 'fecha_recepcion hora_recepcion')}
    if tipo in TIPOS_PLANILLA:
        exigir(expediente, 'fecha_recepcion hora_recepcion')
        recepcion = obtener(DatosRecepcion, planilla=planilla)
        exigir(recepcion, 'representante_propietario representante_suplente')
        contexto.update(planilla=planilla.nombre, integrantes=integrantes(planilla),
                        solicitud_escrita=planilla.solicitud_escrita,
                        recepcion=datos(recepcion, 'representante_propietario representante_suplente correo_notificaciones escrito_integrantes escrito_genero cantidad_escritos_genero entrega_logotipo escrito_notificaciones fotografias_integrantes solicitud_representantes ine_representantes declaracion_representantes fotografias_representantes observaciones_logotipo observaciones_fotografias observaciones_representantes funcionario_registro'))
        if tipo == T.RECEPCION:
            exigir(recepcion, 'correo_notificaciones funcionario_registro escrito_integrantes escrito_genero entrega_logotipo escrito_notificaciones fotografias_integrantes solicitud_representantes ine_representantes declaracion_representantes fotografias_representantes')
            if recepcion.escrito_genero:
                exigir(recepcion, 'cantidad_escritos_genero')
            return contexto
    eleccion = obtener(DatosEleccion, colonia=expediente.colonia, proceso_electivo=proceso)
    eleccion.clean()
    exigir(eleccion, 'fecha_convocatoria registro_inicio registro_fin')
    contexto['eleccion'] = datos(eleccion, 'fecha_convocatoria registro_inicio registro_fin fecha_planeacion hora_planeacion_inicio hora_planeacion_fin lugar_votacion boletas fecha_acreditacion funcionario_planeacion acuerdos hora_jornada_inicio hora_jornada_fin fecha_computo hora_computo_inicio hora_computo_fin funcionario_computo votos_nulos boletas_no_utilizadas')
    if tipo in {T.PROCEDENCIA, T.CONSTANCIA}:
        resolucion = obtener(ResolucionPlanilla, planilla=planilla)
        resolucion.clean()
        exigir(resolucion, 'fecha_dictamen procedente fundamento_resolucion director')
        # Los formatos disponibles expresan aceptación, no rechazo.
        if resolucion.procedente is not True:
            raise ValidationError('El formato de aceptación requiere procedencia registrada.')
        if tipo == T.CONSTANCIA:
            exigir(resolucion, 'fecha_constancia subsecretario')
        contexto['resolucion_planilla'] = datos(resolucion, 'fecha_dictamen procedente fundamento_resolucion director fecha_constancia subsecretario')
        return contexto
    participantes = list(Planilla.objects.filter(activa=True, expediente__activo=True,
        expediente__colonia=expediente.colonia, expediente__proceso_electivo=proceso,
        resolucion_registro__procedente=True).order_by('nombre', 'pk'))
    if not participantes:
        raise ValidationError('No existen planillas con procedencia registrada.')
    contexto['participantes'] = []
    for p in participantes:
        r = obtener(DatosRecepcion, planilla=p)
        exigir(r, 'representante_propietario representante_suplente')
        contexto['participantes'].append({'nombre': p.nombre, **datos(r, 'representante_propietario representante_suplente')})
    if tipo == T.PLANEACION:
        exigir(eleccion, 'fecha_planeacion hora_planeacion_inicio hora_planeacion_fin lugar_votacion boletas fecha_acreditacion funcionario_planeacion acuerdos hora_jornada_inicio hora_jornada_fin')
        return contexto
    exigir(eleccion, 'boletas hora_jornada_inicio hora_jornada_fin fecha_computo hora_computo_inicio hora_computo_fin funcionario_computo votos_nulos')
    resultados = list(eleccion.resultados.select_related('planilla').order_by('planilla__nombre'))
    if {r.planilla_id for r in resultados} != {p.pk for p in participantes}:
        raise ValidationError('Los resultados deben corresponder a todas las planillas participantes.')
    validos = sum(r.votos for r in resultados)
    total = validos + eleccion.votos_nulos
    if total + (eleccion.boletas_no_utilizadas or 0) > eleccion.boletas:
        raise ValidationError('Los votos y boletas no utilizadas superan las boletas disponibles.')
    contexto.update(resultados=[{'planilla': r.planilla.nombre, 'votos': r.votos} for r in resultados], votos_validos=validos, votos_totales=total)
    if tipo == T.COMPUTO:
        return contexto
    exigir(eleccion, 'boletas_no_utilizadas')
    if total + eleccion.boletas_no_utilizadas != eleccion.boletas:
        raise ValidationError('Revisa la conciliación de votos y boletas antes de generar la resolución.')
    resolucion = obtener(ResolucionEleccion, eleccion=eleccion)
    resolucion.clean()
    exigir(resolucion, 'planilla_reconocida valida inconformidades fundamento_resolucion fecha_dictamen hora_dictamen vigencia_inicio vigencia_fin director')
    if resolucion.valida is not True or resolucion.planilla_reconocida_id not in {p.pk for p in participantes}:
        raise ValidationError('Se requiere una resolución válida y una planilla reconocida participante.')
    contexto.update(planilla=resolucion.planilla_reconocida.nombre, integrantes=integrantes(resolucion.planilla_reconocida),
        resolucion_eleccion=datos(resolucion, 'valida inconformidades fundamento_resolucion fecha_dictamen hora_dictamen vigencia_inicio vigencia_fin director fecha_mayoria secretario subsecretario'))
    if tipo == T.MAYORIA:
        exigir(resolucion, 'fecha_mayoria secretario subsecretario')
    return contexto


@transaction.atomic
def generar_documento(*, expediente_id, tipo, usuario, planilla_id=None):
    if not usuario.is_authenticated or not usuario.is_active or not (usuario.is_superuser or usuario.groups.filter(name__in=['Administrador', 'Operador']).exists()):
        raise PermissionDenied('No tienes permiso para generar documentos.')
    if tipo not in PLANTILLAS:
        raise ValidationError('Tipo de documento desconocido.')
    expediente = Expediente.objects.select_for_update().filter(pk=expediente_id, activo=True).first()
    if expediente is None:
        raise ValidationError('No existe un expediente activo.')
    etapas = list(Expediente.Etapa.values)
    actual = expediente.etapa or Expediente.Etapa.RECEPCION
    if actual not in etapas or etapas.index(actual) < list(PLANTILLAS).index(tipo):
        raise ValidationError('El documento corresponde a una etapa posterior.')
    planilla = None
    if tipo in TIPOS_PLANILLA:
        planilla = expediente.planillas.select_for_update().filter(pk=planilla_id, activa=True).first()
        if planilla is None:
            raise ValidationError('Selecciona una planilla activa del expediente.')
    elif planilla_id is not None:
        raise ValidationError('Este formato corresponde al expediente.')
    ruta = Path(settings.BASE_DIR) / 'principal' / 'plantillas_word' / PLANTILLAS[tipo]
    if not ruta.is_file():
        raise ValidationError('La plantilla Word todavía no está disponible.')
    contexto = contexto_documento(expediente, tipo, planilla)
    plantilla_bytes = ruta.read_bytes()
    salida = BytesIO()
    try:
        plantilla = DocxTemplate(preparar_plantilla(plantilla_bytes, tipo))
        entorno = Environment(undefined=StrictUndefined, autoescape=True, finalize=lambda v: '' if v is None else v)
        entorno.globals['letras'] = letras
        variables = plantilla.get_undeclared_template_variables(jinja_env=entorno)
        faltantes = variables - contexto.keys() - entorno.globals.keys()
        if faltantes:
            raise ValidationError('Variables faltantes: ' + ', '.join(sorted(faltantes)))
        if not variables:
            raise ValidationError('La plantilla no contiene variables de automatización.')
        plantilla.render(contexto, jinja_env=entorno, autoescape=True)
        plantilla.save(salida)
    except ValidationError:
        raise
    except Exception as error:
        raise ValidationError('No se pudo procesar la plantilla Word. Revisa sus variables y estructura.') from error
    version = (DocumentoGenerado.objects.filter(expediente=expediente, planilla=planilla, tipo=tipo).aggregate(maximo=Max('version'))['maximo'] or 0) + 1
    nombre = f'{slugify(expediente.numero_expediente)[:100]}-{tipo.lower()}-{planilla.pk if planilla else "general"}-v{version}.docx'
    documento = DocumentoGenerado(expediente=expediente, planilla=planilla, tipo=tipo, version=version,
        nombre_archivo=nombre, contenido=salida.getvalue(), datos_generacion={'contexto': contexto, 'plantilla': ruta.name, 'sha256_plantilla': sha256(plantilla_bytes).hexdigest()},
        generado_por=usuario, nombre_usuario=usuario.get_username())
    documento.full_clean()
    documento.save()
    registrar_bitacora(usuario, 'Generación documental', 'M04', f'{documento.get_tipo_display()} - versión {version}', f'ID {documento.pk} - {expediente.numero_expediente}'[:255])
    return documento
