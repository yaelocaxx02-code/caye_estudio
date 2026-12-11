
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_http_methods
from django.http import HttpResponseBadRequest
from django.db import transaction

from .decorators import administrador_requerido
from .utils import registrar_bitacora
from .forms import (
    RegistroUsuarioForm,
    EditarUsuarioForm,
    RestablecerPasswordForm
)


def bienvenida(request):
    return render(request, 'principal/bienvenida.html')


@login_required
def panel(request):

    es_administrador = (
        request.user.is_superuser
        or request.user.groups.filter(
            name='Administrador'
        ).exists()
    )

    es_operador = request.user.groups.filter(
        name='Operador'
    ).exists()

    contexto = {
        'es_administrador': es_administrador,
        'es_operador': es_operador,
    }

    return render(request, 'principal/panel.html', contexto)


@login_required
@administrador_requerido
def administracion(request):

    contexto = {
        'es_administrador': True,
        'es_operador': False,
    }

    return render(
        request,
        'principal/administracion.html',
        contexto
    )


@login_required
@administrador_requerido
def usuarios(request):

    Usuario = get_user_model()

    lista_usuarios = Usuario.objects.prefetch_related(
        'groups'
    ).order_by('id')

    contexto = {
        'usuarios': lista_usuarios,
        'es_administrador': True,
        'es_operador': False,
    }

    return render(
        request,
        'principal/usuarios.html',
        contexto
    )


@login_required
@administrador_requerido
def nuevo_usuario(request):

    if request.method == 'POST':

        formulario = RegistroUsuarioForm(request.POST)

        if formulario.is_valid():

            with transaction.atomic():

                usuario = formulario.save()

                rol = formulario.cleaned_data['rol'].name

                registrar_bitacora(
                    usuario=request.user,
                    accion='Registro de usuario',
                    modulo='M01',
                    registro_afectado=(
                        f'ID {usuario.id} - {usuario.username}'
                    ),
                    descripcion=(
                        f'Se registró al usuario '
                        f'{usuario.username} '
                        f'con el rol {rol}.'
                    )
                )

            return redirect('usuarios')

    else:

        formulario = RegistroUsuarioForm()

    contexto = {
        'formulario': formulario,
        'es_administrador': True,
        'es_operador': False,
    }

    return render(
        request,
        'principal/nuevo_usuario.html',
        contexto
    )


@login_required
@administrador_requerido
def editar_usuario(request, usuario_id):

    Usuario = get_user_model()

    usuario = get_object_or_404(
        Usuario,
        id=usuario_id
    )

    if usuario.is_superuser and not request.user.is_superuser:

        raise PermissionDenied(
            'No tienes permisos para editar esta cuenta.'
        )

    if request.method == 'POST':

        nombre_anterior = usuario.username

        if usuario.is_superuser:

            rol_anterior = 'Administrador'

        else:

            rol_anterior = ', '.join(
                usuario.groups.filter(
                    name__in=['Administrador', 'Operador']
                ).order_by('name').values_list(
                    'name',
                    flat=True
                )
            ) or 'Sin rol'

        formulario = EditarUsuarioForm(
            request.POST,
            instance=usuario,
            usuario_actual=request.user
        )

        if formulario.is_valid():

            campos_modificados = [
                str(formulario.fields[campo].label)
                for campo in formulario.changed_data
                if campo != 'rol'
            ]

            with transaction.atomic():

                usuario = formulario.save()

                if usuario.is_superuser:

                    rol_nuevo = 'Administrador'

                else:

                    rol_nuevo = ', '.join(
                        usuario.groups.filter(
                            name__in=['Administrador', 'Operador']
                        ).order_by('name').values_list(
                            'name',
                            flat=True
                        )
                    ) or 'Sin rol'

                if campos_modificados:

                    registrar_bitacora(
                        usuario=request.user,
                        accion='Edición de usuario',
                        modulo='M01',
                        registro_afectado=(
                            f'ID {usuario.id} - {usuario.username}'
                        ),
                        descripcion=(
                            f'Se modificaron los datos del usuario '
                            f'{nombre_anterior}. '
                            f'Campos modificados: '
                            f'{", ".join(campos_modificados)}.'
                        )
                    )

                if rol_anterior != rol_nuevo:

                    registrar_bitacora(
                        usuario=request.user,
                        accion='Cambio de rol',
                        modulo='M01',
                        registro_afectado=(
                            f'ID {usuario.id} - {usuario.username}'
                        ),
                        descripcion=(
                            f'Se modificó el rol del usuario '
                            f'{usuario.username}. '
                            f'Rol anterior: {rol_anterior}. '
                            f'Rol nuevo: {rol_nuevo}.'
                        )
                    )

            return redirect('usuarios')

    else:

        formulario = EditarUsuarioForm(
            instance=usuario,
            usuario_actual=request.user
        )

    contexto = {
        'formulario': formulario,
        'usuario': usuario,
        'es_administrador': True,
        'es_operador': False,
    }

    return render(
        request,
        'principal/editar_usuario.html',
        contexto
    )


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
def cambiar_estado_usuario(request, usuario_id):

    Usuario = get_user_model()

    usuario = get_object_or_404(
        Usuario,
        id=usuario_id
    )

    if usuario.is_superuser:

        raise PermissionDenied(
            'No se puede cambiar el estado del superusuario.'
        )

    if usuario.id == request.user.id:

        raise PermissionDenied(
            'No puedes cambiar el estado de tu propia cuenta.'
        )

    if request.method == 'POST':

        accion = request.POST.get('accion')

        estado_anterior = usuario.is_active

        if accion == 'desactivar':

            usuario.is_active = False

            accion_bitacora = 'Desactivación de usuario'

            descripcion = (
                f'Se desactivó la cuenta del usuario '
                f'{usuario.username}.'
            )

        elif accion == 'activar':

            usuario.is_active = True

            accion_bitacora = 'Activación de usuario'

            descripcion = (
                f'Se activó la cuenta del usuario '
                f'{usuario.username}.'
            )

        else:

            return HttpResponseBadRequest(
                'La acción solicitada no es válida.'
            )

        if estado_anterior != usuario.is_active:

            with transaction.atomic():

                usuario.save(update_fields=['is_active'])

                registrar_bitacora(
                    usuario=request.user,
                    accion=accion_bitacora,
                    modulo='M01',
                    registro_afectado=(
                        f'ID {usuario.id} - {usuario.username}'
                    ),
                    descripcion=descripcion
                )

        return redirect('usuarios')

    accion = 'desactivar' if usuario.is_active else 'activar'

    contexto = {
        'usuario': usuario,
        'accion': accion,
        'es_administrador': True,
        'es_operador': False,
    }

    return render(
        request,
        'principal/confirmar_estado_usuario.html',
        contexto
    )


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
def restablecer_password(request, usuario_id):

    Usuario = get_user_model()

    usuario = get_object_or_404(
        Usuario,
        id=usuario_id
    )

    if usuario.is_superuser and not request.user.is_superuser:

        raise PermissionDenied(
            'No tienes permisos para restablecer '
            'la contraseña de esta cuenta.'
        )

    if request.method == 'POST':

        formulario = RestablecerPasswordForm(
            usuario,
            request.POST
        )

        if formulario.is_valid():

            with transaction.atomic():

                usuario = formulario.save()

                registrar_bitacora(
                    usuario=request.user,
                    accion='Restablecimiento de contraseña',
                    modulo='M01',
                    registro_afectado=(
                        f'ID {usuario.id} - {usuario.username}'
                    ),
                    descripcion=(
                        f'Se restableció la contraseña del usuario '
                        f'{usuario.username}.'
                    )
                )

            if usuario.id == request.user.id:

                update_session_auth_hash(
                    request,
                    usuario
                )

            return redirect('usuarios')

    else:

        formulario = RestablecerPasswordForm(
            usuario
        )

    contexto = {
        'formulario': formulario,
        'usuario': usuario,
        'es_administrador': True,
        'es_operador': False,
    }

    return render(
        request,
        'principal/restablecer_password.html',
        contexto
    )


@login_required
@administrador_requerido
@require_http_methods(['GET'])
def bitacora(request):

    from .models import Bitacora

    registros = Bitacora.objects.all().order_by(
        '-fecha_hora',
        '-id'
    )

    contexto = {
        'registros': registros,
        'total_registros': registros.count(),
        'es_administrador': True,
        'es_operador': False,
    }

    return render(
        request,
        'principal/bitacora.html',
        contexto
    )


# ==========================================
# M02 - GESTIÓN DE EXPEDIENTES
# ==========================================

from django.db.models import Q
from django import forms
from .models import Colonia, ProcesoElectivo, Expediente
from .forms import ColoniaForm, ProcesoElectivoForm, ExpedienteForm


def contexto_m02(request):

    es_administrador = (
        request.user.is_superuser
        or request.user.groups.filter(
            name='Administrador'
        ).exists()
    )

    es_operador = request.user.groups.filter(
        name='Operador'
    ).exists()

    if not (es_administrador or es_operador):

        raise PermissionDenied(
            'No tienes acceso a este módulo.'
        )

    return {
        'es_administrador': es_administrador,
        'es_operador': es_operador,
    }


def formulario_m02(
    request,
    clase_formulario,
    titulo,
    destino,
    instancia=None
):

    contexto = contexto_m02(request)

    formulario = clase_formulario(
        request.POST if request.method == 'POST' else None,
        instance=instancia
    )

    if request.method == 'POST' and formulario.is_valid():

        nuevo = instancia is None

        if nuevo or formulario.has_changed():

            try:
                with transaction.atomic():

                    registro = formulario.save(commit=False)

                    if nuevo and isinstance(registro, Expediente):

                        registro.creado_por = request.user

                    if isinstance(registro, Expediente):
                        colonia = Colonia.objects.select_for_update().get(pk=registro.colonia_id)
                        proceso = ProcesoElectivo.objects.select_for_update().get(pk=registro.proceso_electivo_id)
                        if nuevo and (not colonia.activa or not proceso.activo):
                            raise ValidationError('Los catálogos seleccionados deben estar activos.')
                        if registro.fecha_recepcion and proceso.fecha_eleccion and registro.fecha_recepcion > proceso.fecha_eleccion:
                            raise ValidationError('La recepción no puede ser posterior a la elección.')
                    registro.save()

                    formulario.save_m2m()

                    tipo = str(registro._meta.verbose_name)

                    registrar_bitacora(
                        usuario=request.user,
                        accion=(
                            f'{"Registro" if nuevo else "Edición"} '
                            f'de {tipo}'
                        ),
                        modulo='M02',
                        registro_afectado=(
                            f'ID {registro.pk} - {registro}'[:255]
                        ),
                        descripcion=(
                            f'Se registró {tipo}: {registro}.'
                            if nuevo else
                            'Campos modificados: '
                            + ', '.join(formulario.changed_data)
                        )
                    )
            except (IntegrityError, ValidationError) as exc:
                formulario.add_error(None, 'No se pudo guardar: ' + (
                    'registro duplicado o incompatible' if isinstance(exc, IntegrityError)
                    else '; '.join(exc.messages)))
            else:
                return redirect(destino)
        else:
            return redirect(destino)

    contexto.update(
        formulario=formulario,
        titulo_formulario=titulo,
        destino=destino,
        registro=instancia
    )

    return render(
        request,
        'principal/formulario_m02.html',
        contexto
    )


# ==========================================
# CATÁLOGO DE COLONIAS
# ==========================================


@login_required
@administrador_requerido
@require_http_methods(['GET'])
def colonias(request):

    contexto = contexto_m02(request)

    contexto['colonias'] = Colonia.objects.all()

    return render(
        request,
        'principal/colonias.html',
        contexto
    )


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
def nueva_colonia(request):

    return formulario_m02(
        request,
        ColoniaForm,
        'Nueva colonia',
        'colonias'
    )


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def editar_colonia(request, colonia_id):

    colonia = get_object_or_404(
        Colonia.objects.select_for_update() if request.method == 'POST' else Colonia,
        pk=colonia_id
    )

    return formulario_m02(
        request,
        ColoniaForm,
        'Editar colonia',
        'colonias',
        colonia
    )


# ==========================================
# PROCESOS ELECTIVOS
# ==========================================


@login_required
@administrador_requerido
@require_http_methods(['GET'])
def procesos_electivos(request):

    contexto = contexto_m02(request)

    contexto['procesos'] = ProcesoElectivo.objects.all()

    return render(
        request,
        'principal/procesos_electivos.html',
        contexto
    )


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
def nuevo_proceso_electivo(request):

    return formulario_m02(
        request,
        ProcesoElectivoForm,
        'Nuevo proceso electivo',
        'procesos_electivos'
    )


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def editar_proceso_electivo(request, proceso_id):

    proceso = get_object_or_404(
        ProcesoElectivo.objects.select_for_update() if request.method == 'POST' else ProcesoElectivo,
        pk=proceso_id
    )

    return formulario_m02(
        request,
        ProcesoElectivoForm,
        'Editar proceso electivo',
        'procesos_electivos',
        proceso
    )


# ==========================================
# FILTROS DE EXPEDIENTES
# ==========================================


class FiltroExpedientesForm(forms.Form):

    q = forms.CharField(
        required=False,
        label='Número, colonia o planilla'
    )

    fecha = forms.DateField(
        required=False,
        label='Fecha de recepción',
        widget=forms.DateInput(
            attrs={'type': 'date'},
            format='%Y-%m-%d'
        )
    )


# ==========================================
# GESTIÓN DE EXPEDIENTES
# ==========================================


@login_required
@require_http_methods(['GET'])
def expedientes(request):

    contexto = contexto_m02(request)

    lista = Expediente.objects.filter(activo=True).select_related(
        'colonia',
        'proceso_electivo',
        'creado_por'
    )

    filtros = FiltroExpedientesForm(request.GET)

    if filtros.is_valid():

        q = filtros.cleaned_data['q']

        fecha = filtros.cleaned_data['fecha']

        if q:

            lista = lista.filter(
                Q(numero_expediente__icontains=q)
                | Q(colonia__nombre__icontains=q)
                | Q(planillas__nombre__icontains=q, planillas__activa=True)
            ).distinct()

        if fecha:

            lista = lista.filter(
                fecha_recepcion=fecha
            )

    else:

        lista = lista.none()

    contexto.update(
        expedientes=lista,
        filtros=filtros,
        total_expedientes=lista.count()
    )

    return render(
        request,
        'principal/expedientes.html',
        contexto
    )


@login_required
@require_http_methods(['GET', 'POST'])
def nuevo_expediente(request):

    return formulario_m02(
        request,
        ExpedienteForm,
        'Nuevo expediente',
        'expedientes'
    )


@login_required
@require_http_methods(['GET'])
def detalle_expediente(request, expediente_id):

    contexto = contexto_m02(request)

    contexto['expediente'] = get_object_or_404(
        Expediente.objects.select_related(
            'colonia',
            'proceso_electivo',
            'creado_por'
        ),
        pk=expediente_id, activo=True
    )

    contexto['planillas'] = contexto['expediente'].planillas.filter(activa=True)
    contexto['historial'] = Bitacora.objects.filter(
        modulo='M02',
        registro_afectado__startswith=f'ID {expediente_id} - ',
        accion__in=['Registro de Expediente', 'Edición de Expediente',
                    'Registro de expediente', 'Edición de expediente',
                    'Cambio de etapa', 'Eliminación lógica']
    )
    return render(
        request,
        'principal/detalle_expediente.html',
        contexto
    )


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def editar_expediente(request, expediente_id):

    contexto_m02(request)

    expediente = get_object_or_404(
        Expediente.objects.select_for_update() if request.method == 'POST' else Expediente,
        pk=expediente_id, activo=True
    )

    return formulario_m02(
        request,
        ExpedienteForm,
        'Editar expediente',
        'expedientes',
        expediente
    )

# M02 y M03 - Operaciones adicionales
from django.db import IntegrityError
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Bitacora, Planilla, Integrante, SustitucionIntegrante
from .forms import (CambioEtapaForm, EliminarExpedienteForm, PlanillaForm,
                    IntegranteForm, SustitucionIntegranteForm, BuscarPlanillasForm)


def _auditar(request, modulo, accion, registro, descripcion):
    registrar_bitacora(request.user, accion, modulo, descripcion,
                       f'ID {registro.pk} - {registro}'[:255])


def _pantalla_form(request, formulario, titulo, destino, **extra):
    contexto = contexto_m02(request)
    contexto.update(formulario=formulario, titulo_formulario=titulo,
                    destino=destino, **extra)
    return render(request, 'principal/formulario_m02.html', contexto)


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def cambiar_etapa_expediente(request, expediente_id):
    contexto_m02(request)
    expediente = get_object_or_404(Expediente.objects.select_for_update(), pk=expediente_id, activo=True)
    formulario = CambioEtapaForm(request.POST if request.method == 'POST' else None, expediente=expediente)
    if request.method == 'POST' and formulario.is_valid():
        anterior = expediente.etapa
        expediente.etapa = formulario.cleaned_data['etapa']
        expediente.save()
        _auditar(request, 'M02', 'Cambio de etapa', expediente,
                 f'{anterior} -> {expediente.etapa}. Motivo: {formulario.cleaned_data["motivo"]}')
        return redirect('detalle_expediente', expediente_id=expediente.pk)
    return _pantalla_form(request, formulario, 'Cambiar etapa', 'expedientes', registro=expediente)


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def eliminar_expediente(request, expediente_id):
    expediente = get_object_or_404(Expediente.objects.select_for_update(), pk=expediente_id, activo=True)
    formulario = EliminarExpedienteForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and formulario.is_valid():
        expediente.activo = False
        expediente.motivo_eliminacion = formulario.cleaned_data['motivo_eliminacion']
        expediente.referencia_autorizacion = formulario.cleaned_data['referencia_autorizacion']
        expediente.eliminado_por = request.user
        expediente.fecha_eliminacion = timezone.now()
        expediente.save()
        _auditar(request, 'M02', 'Eliminación lógica', expediente,
                 f'{expediente.motivo_eliminacion}. Autorización: {expediente.referencia_autorizacion}')
        return redirect('expedientes')
    return _pantalla_form(request, formulario, 'Eliminar expediente', 'expedientes', registro=expediente)


@login_required
@require_http_methods(['GET'])
def planillas(request):
    contexto = contexto_m02(request)
    lista = Planilla.objects.filter(activa=True, expediente__activo=True).select_related('expediente__colonia')
    filtros = BuscarPlanillasForm(request.GET)
    if filtros.is_valid():
        q = filtros.cleaned_data['q']
        if q:
            lista = lista.filter(Q(nombre__icontains=q) | Q(expediente__numero_expediente__icontains=q) |
                Q(expediente__colonia__nombre__icontains=q) | Q(integrantes__activo=True, integrantes__nombre__icontains=q) |
                Q(integrantes__activo=True, integrantes__apellido_paterno__icontains=q) |
                Q(integrantes__activo=True, integrantes__apellido_materno__icontains=q)).distinct()
        if filtros.cleaned_data['expediente']:
            lista = lista.filter(expediente=filtros.cleaned_data['expediente'])
        estado = filtros.cleaned_data['estado']
        if estado:
            lista = [p for p in lista if p.completa == (estado == 'completa')]
    else:
        lista = lista.none()
    contexto.update(planillas=lista, filtros=filtros, total_planillas=len(lista))
    return render(request, 'principal/planillas.html', contexto)


def _guardar_m03(request, formulario, titulo, destino, registro=None):
    if request.method == 'POST' and formulario.is_valid():
        try:
            with transaction.atomic():
                objeto = formulario.save(commit=False)
                if isinstance(objeto, Planilla) and not objeto.pk:
                    objeto.creado_por = request.user
                if isinstance(objeto, Planilla):
                    padre = Expediente.objects.select_for_update().get(pk=objeto.expediente_id)
                    if not padre.activo or padre.etapa == Expediente.Etapa.CONCLUIDO:
                        raise ValidationError('El expediente no admite modificaciones.')
                    objeto.expediente = padre
                    if Planilla.objects.filter(expediente=padre, nombre__iexact=objeto.nombre).exclude(pk=objeto.pk).exists():
                        raise ValidationError('Ya existe una planilla con ese nombre.')
                objeto.full_clean()
                objeto.save()
                _auditar(request, 'M03', titulo, objeto, 'Campos: ' + ', '.join(formulario.changed_data))
            planilla = objeto if isinstance(objeto, Planilla) else objeto.planilla
            return redirect('detalle_planilla', planilla_id=planilla.pk)
        except (IntegrityError, ValidationError) as exc:
            formulario.add_error(None, 'No se pudo guardar: ' + ('registro duplicado o incompatible' if isinstance(exc, IntegrityError) else '; '.join(exc.messages)))
    return _pantalla_form(request, formulario, titulo, destino, registro=registro)


def _planilla_bloqueada(planilla_id):
    referencia = get_object_or_404(Planilla, pk=planilla_id)
    expediente = get_object_or_404(Expediente.objects.select_for_update(),
                                   pk=referencia.expediente_id, activo=True)
    planilla = get_object_or_404(Planilla.objects.select_for_update(),
                                pk=planilla_id, expediente=expediente, activa=True)
    return planilla


def _integrante_bloqueado(integrante_id):
    referencia = get_object_or_404(Integrante, pk=integrante_id)
    planilla = _planilla_bloqueada(referencia.planilla_id)
    return get_object_or_404(Integrante.objects.select_for_update(),
                             pk=integrante_id, planilla=planilla, activo=True)


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def nueva_planilla(request, expediente_id=None):
    contexto_m02(request)
    expediente = None
    if expediente_id is not None:
        expediente = get_object_or_404(Expediente.objects.select_for_update(), pk=expediente_id, activo=True)
    formulario = PlanillaForm(request.POST if request.method == 'POST' else None, expediente=expediente)
    return _guardar_m03(request, formulario, 'Registrar planilla', 'planillas')


@login_required
@require_http_methods(['GET'])
def detalle_planilla(request, planilla_id):
    contexto = contexto_m02(request)
    planilla = get_object_or_404(Planilla, pk=planilla_id, activa=True, expediente__activo=True)
    contexto.update(planilla=planilla, integrantes=planilla.integrantes.filter(activo=True),
                    propietarios=planilla.integrantes.filter(activo=True, tipo=Integrante.Tipo.PROPIETARIO),
                    suplentes=planilla.integrantes.filter(activo=True, tipo=Integrante.Tipo.SUPLENTE),
                    sustituciones=planilla.sustituciones.all())
    return render(request, 'principal/detalle_planilla.html', contexto)


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def editar_planilla(request, planilla_id):
    contexto_m02(request)
    planilla = _planilla_bloqueada(planilla_id)
    formulario = PlanillaForm(request.POST if request.method == 'POST' else None, instance=planilla)
    return _guardar_m03(request, formulario, 'Editar planilla', 'planillas', planilla)


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def nuevo_integrante(request, planilla_id):
    contexto_m02(request)
    planilla = _planilla_bloqueada(planilla_id)
    formulario = IntegranteForm(request.POST if request.method == 'POST' else None, planilla=planilla)
    return _guardar_m03(request, formulario, 'Registrar integrante', 'planillas', planilla)


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def editar_integrante(request, integrante_id):
    contexto_m02(request)
    integrante = _integrante_bloqueado(integrante_id)
    formulario = IntegranteForm(request.POST if request.method == 'POST' else None, instance=integrante)
    return _guardar_m03(request, formulario, 'Editar integrante', 'planillas', integrante)


@login_required
@administrador_requerido
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def sustituir_integrante(request, integrante_id):
    contexto_m02(request)
    anterior = _integrante_bloqueado(integrante_id)
    formulario = SustitucionIntegranteForm(request.POST if request.method == 'POST' else None, integrante=anterior)
    if request.method == 'POST' and formulario.is_valid():
        datos = formulario.cleaned_data
        campos = ['nombre', 'apellido_paterno', 'apellido_materno', 'fecha_nacimiento', 'genero', 'escolaridad', 'entrega_ine', 'entrega_constancia_vecindad', 'entrega_acta_nacimiento', 'observaciones']
        try:
            with transaction.atomic():
                anterior.activo = False
                anterior.save()
                nuevo = Integrante(planilla=anterior.planilla, tipo=anterior.tipo, cargo=anterior.cargo, **{c: datos[c] for c in campos})
                nuevo.full_clean()
                nuevo.save()
                historial = SustitucionIntegrante(planilla=anterior.planilla, integrante_anterior=anterior, integrante_nuevo=nuevo, motivo=datos['motivo'], referencia_autorizacion=datos['referencia_autorizacion'], realizado_por=request.user)
                historial.full_clean()
                historial.save()
                _auditar(request, 'M03', 'Sustitución de integrante', anterior.planilla, f'Integrante {anterior.pk} sustituido por {nuevo.pk}. Autorización: {datos["referencia_autorizacion"]}')
            return redirect('detalle_planilla', planilla_id=anterior.planilla_id)
        except (IntegrityError, ValidationError):
            formulario.add_error(None, 'No se pudo realizar la sustitución. Verifica los datos.')
    return _pantalla_form(request, formulario, 'Sustituir integrante', 'planillas', registro=anterior)

# M04 - Automatización documental
from django.http import FileResponse
from io import BytesIO
from .models import (DatosRecepcion, DatosEleccion, ResolucionPlanilla,
                     ResultadoPlanilla, ResolucionEleccion, DocumentoGenerado)
from .forms import (DatosRecepcionForm, DatosEleccionForm, ResolucionPlanillaForm,
                    ResultadoPlanillaForm, ResolucionEleccionForm, GenerarDocumentoForm)
from .servicios.generador_documentos import generar_documento


@login_required
@require_http_methods(['GET'])
def documentos(request):
    contexto = contexto_m02(request)
    contexto['expedientes'] = Expediente.objects.filter(activo=True).select_related('colonia', 'proceso_electivo')
    return render(request, 'principal/documentos.html', contexto)


@login_required
@require_http_methods(['GET', 'POST'])
def documentos_expediente(request, expediente_id):
    contexto = contexto_m02(request)
    expediente = get_object_or_404(Expediente, pk=expediente_id, activo=True)
    formulario = GenerarDocumentoForm(request.POST if request.method == 'POST' else None, expediente=expediente)
    if request.method == 'POST' and formulario.is_valid():
        try:
            planilla = formulario.cleaned_data['planilla']
            documento = generar_documento(expediente_id=expediente.pk, tipo=formulario.cleaned_data['tipo'],
                                          usuario=request.user, planilla_id=planilla.pk if planilla else None)
        except ValidationError as exc:
            formulario.add_error(None, '; '.join(exc.messages))
        except IntegrityError:
            formulario.add_error(None, 'No se pudo guardar la versión. Intenta nuevamente.')
        else:
            return redirect('documentos_expediente', expediente_id=expediente.pk)
    eleccion = DatosEleccion.objects.filter(colonia_id=expediente.colonia_id, proceso_electivo_id=expediente.proceso_electivo_id).first()
    contexto.update(expediente=expediente, formulario=formulario, eleccion=eleccion,
                    planillas=expediente.planillas.filter(activa=True),
                    resultados=eleccion.resultados.select_related('planilla') if eleccion else [],
                    documentos=expediente.documentos_generados.select_related('planilla').defer('contenido', 'datos_generacion'))
    return render(request, 'principal/documentos_expediente.html', contexto)


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def captura_documental(request, expediente_id, seccion, planilla_id=None, resultado_id=None):
    contexto = contexto_m02(request)
    expediente = get_object_or_404(Expediente.objects.select_for_update(), pk=expediente_id, activo=True)
    if expediente.etapa == Expediente.Etapa.CONCLUIDO:
        raise PermissionDenied('El expediente está concluido.')
    # Serializar capturas compartidas por colonia y proceso, incluso antes de crear la elección.
    Colonia.objects.select_for_update().get(pk=expediente.colonia_id)
    eleccion = DatosEleccion.objects.select_for_update().filter(colonia_id=expediente.colonia_id, proceso_electivo_id=expediente.proceso_electivo_id).first()
    if seccion in ('recepcion', 'procedencia'):
        planilla = get_object_or_404(Planilla.objects.select_for_update(), pk=planilla_id, expediente=expediente, activa=True)
        modelo, clase, titulo = (DatosRecepcion, DatosRecepcionForm, 'Datos de recepción') if seccion == 'recepcion' else (ResolucionPlanilla, ResolucionPlanillaForm, 'Resolución de procedencia')
        instancia = modelo.objects.filter(planilla=planilla).first() or modelo(planilla=planilla)
        extra = {'planilla': planilla}
    elif seccion == 'eleccion':
        clase, titulo = DatosEleccionForm, 'Datos de la elección'
        instancia = eleccion or DatosEleccion(colonia=expediente.colonia, proceso_electivo=expediente.proceso_electivo)
        extra = {'expediente': expediente}
    elif seccion in ('resultado', 'validez'):
        if eleccion is None:
            return redirect('captura_documental', expediente_id=expediente.pk, seccion='eleccion')
        if seccion == 'resultado':
            clase, titulo = ResultadoPlanillaForm, 'Resultado de planilla'
            instancia = get_object_or_404(eleccion.resultados, pk=resultado_id) if resultado_id is not None else ResultadoPlanilla(eleccion=eleccion)
        else:
            clase, titulo = ResolucionEleccionForm, 'Resolución de validez'
            instancia = ResolucionEleccion.objects.filter(eleccion=eleccion).first() or ResolucionEleccion(eleccion=eleccion)
        extra = {'eleccion': eleccion}
    else:
        from django.http import Http404
        raise Http404('Sección desconocida.')
    formulario = clase(request.POST if request.method == 'POST' else None, instance=instancia, **extra)
    if request.method == 'POST' and formulario.is_valid():
        try:
            with transaction.atomic():
                objeto = formulario.save(commit=False)
                objeto.full_clean()
                objeto.save()
                formulario.save_m2m()
                _auditar(request, 'M04', titulo, objeto, 'Campos modificados: ' + ', '.join(formulario.changed_data))
        except (ValidationError, IntegrityError) as exc:
            formulario.add_error(None, '; '.join(exc.messages) if isinstance(exc, ValidationError) else 'Registro duplicado o incompatible.')
        else:
            return redirect('documentos_expediente', expediente_id=expediente.pk)
    contexto.update(expediente=expediente, formulario=formulario, titulo_formulario=titulo)
    return render(request, 'principal/formulario_m04.html', contexto)


@login_required
@require_http_methods(['GET'])
def descargar_documento(request, documento_id):
    contexto_m02(request)
    documento = get_object_or_404(DocumentoGenerado, pk=documento_id, expediente__activo=True)
    _auditar(request, 'M04', 'Descarga documental', documento, f'Descarga de versión {documento.version}')
    respuesta = FileResponse(BytesIO(bytes(documento.contenido)), as_attachment=True,
                             filename=documento.nombre_archivo,
                             content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta

# ==========================================
# M05 - CONSULTAS Y FILTROS
# ==========================================
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Prefetch
from datetime import date
from .forms import ConsultaGeneralForm


def _limite_nacimiento(hoy, anios):
    """Fecha límite coherente con la propiedad Integrante.edad."""
    try:
        return hoy.replace(year=hoy.year - anios)
    except ValueError:
        return date(hoy.year - anios, 2, 28)


@login_required
@require_http_methods(['GET'])
def consultas(request):
    contexto = contexto_m02(request)
    formulario = ConsultaGeneralForm(request.GET)
    expedientes = Expediente.objects.filter(activo=True).select_related(
        'colonia', 'proceso_electivo'
    )
    planillas = Planilla.objects.filter(activa=True).order_by('nombre', 'pk')
    integrantes = Integrante.objects.filter(activo=True).order_by('tipo', 'cargo', 'pk')
    filtro_demografico = False

    if formulario.is_valid():
        datos = formulario.cleaned_data
        if datos['numero_expediente']:
            expedientes = expedientes.filter(numero_expediente__icontains=datos['numero_expediente'])
        if datos['colonia']:
            expedientes = expedientes.filter(colonia=datos['colonia'])
        if datos['proceso_electivo']:
            expedientes = expedientes.filter(proceso_electivo=datos['proceso_electivo'])
        if datos['fecha_desde']:
            expedientes = expedientes.filter(fecha_recepcion__gte=datos['fecha_desde'])
        if datos['fecha_hasta']:
            expedientes = expedientes.filter(fecha_recepcion__lte=datos['fecha_hasta'])
        if datos['planilla']:
            planillas = planillas.filter(nombre__icontains=datos['planilla'])

        minima, maxima = datos['edad_minima'], datos['edad_maxima']
        filtro_demografico = (minima is not None or maxima is not None
                              or bool(datos['genero']) or bool(datos['escolaridad']))
        hoy = timezone.localdate()
        if minima is not None:
            integrantes = integrantes.filter(fecha_nacimiento__lte=_limite_nacimiento(hoy, minima))
        if maxima is not None:
            integrantes = integrantes.filter(fecha_nacimiento__gt=_limite_nacimiento(hoy, maxima + 1), fecha_nacimiento__lte=hoy)
        if datos['genero']:
            integrantes = integrantes.filter(genero=datos['genero'])
        if datos['escolaridad']:
            integrantes = integrantes.filter(escolaridad=datos['escolaridad'])
        if filtro_demografico:
            planillas = planillas.filter(Exists(integrantes.filter(planilla_id=OuterRef('pk'))))
        if datos['planilla'] or filtro_demografico:
            expedientes = expedientes.filter(Exists(planillas.filter(expediente_id=OuterRef('pk'))))
    else:
        expedientes = expedientes.none()

    expedientes = expedientes.order_by('-fecha_registro', '-pk').prefetch_related(
        Prefetch('planillas', queryset=planillas.prefetch_related(
            Prefetch('integrantes', queryset=integrantes, to_attr='integrantes_consulta')
        ), to_attr='planillas_consulta')
    )
    paginador = Paginator(expedientes, 20)
    pagina = paginador.get_page(request.GET.get('page'))
    parametros = request.GET.copy()
    parametros.pop('page', None)
    contexto.update(
        formulario=formulario,
        pagina=pagina,
        expedientes=pagina.object_list,
        total_resultados=paginador.count,
        filtro_demografico=filtro_demografico,
        parametros_filtros=parametros.urlencode(),
    )
    respuesta = render(request, 'principal/consultas.html', contexto)
    respuesta['Cache-Control'] = 'private, no-store'
    return respuesta

# M06 - Importaciones históricas y respaldos
import csv
import logging
from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from uuid import uuid4
from .models import ImportacionHistorica, RespaldoBaseDatos
from .forms import (ImportacionHistoricaForm, ConfirmarImportacionForm,
                    GenerarRespaldoForm, RestaurarRespaldoForm)
from .servicios.importaciones_historicas import (
    COLUMNAS, previsualizar_importacion, confirmar_importacion)
from .servicios.respaldos import generar_respaldo, restaurar_en_pruebas

_logger_m06 = logging.getLogger(__name__)


def _contexto_m06(request, **datos):
    if not request.user.is_active:
        raise PermissionDenied
    return {'es_administrador': True, 'es_operador': False, **datos}


@login_required
@administrador_requerido
@never_cache
@csrf_protect
@require_http_methods(['GET', 'POST'])
def importaciones(request):
    contexto = _contexto_m06(request)
    formulario = ImportacionHistoricaForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and formulario.is_valid():
        try:
            lote, resultados = previsualizar_importacion(formulario.cleaned_data['archivo'], request.user)
            token = uuid4().hex
            cache.set('m06:' + token, (request.user.pk, request.session.session_key, lote), 900)
            contexto.update(resultados=resultados, nombre_archivo=lote['nombre_archivo'],
                            confirmacion=ConfirmarImportacionForm(initial={'token': token}),
                            total_validos=sum(r['estado'] == 'VALIDO' for r in resultados))
        except ValidationError as exc:
            formulario.add_error('archivo', '; '.join(exc.messages))
    contexto.update(formulario=formulario, importaciones=ImportacionHistorica.objects.all()[:100])
    return render(request, 'principal/importaciones.html', contexto)


@login_required
@administrador_requerido
@never_cache
@csrf_protect
@require_http_methods(['POST'])
def ejecutar_importacion(request):
    contexto = _contexto_m06(request)
    formulario = ConfirmarImportacionForm(request.POST)
    error = 'Confirma la importación o vuelve a cargar el archivo.'
    if formulario.is_valid():
        clave = 'm06:' + formulario.cleaned_data['token']
        guardado = cache.get(clave)
        if guardado and guardado[:2] == (request.user.pk, request.session.session_key):
            if cache.add(clave + ':usado', True, 900):
                cache.delete(clave)
                try:
                    registro = confirmar_importacion(guardado[2], request.user)
                    return redirect('detalle_importacion', importacion_id=registro.pk)
                except Exception:
                    _logger_m06.exception('Error al confirmar importación M06')
                    error = 'No se completó la importación. Vuelve a cargar el archivo.'
            else:
                error = 'La confirmación ya fue utilizada.'
        else:
            error = 'La vista previa expiró. Vuelve a cargar el archivo.'
    contexto.update(formulario=ImportacionHistoricaForm(), error=error,
                    importaciones=ImportacionHistorica.objects.all()[:100])
    return render(request, 'principal/importaciones.html', contexto, status=400)


@login_required
@administrador_requerido
@never_cache
@require_http_methods(['GET'])
def detalle_importacion(request, importacion_id):
    registro = get_object_or_404(ImportacionHistorica, pk=importacion_id)
    pagina = Paginator(registro.detalles.select_related('expediente'), 100).get_page(request.GET.get('page'))
    return render(request, 'principal/detalle_importacion.html',
                  _contexto_m06(request, importacion=registro, detalles=pagina.object_list, pagina=pagina))


@login_required
@administrador_requerido
@never_cache
@require_http_methods(['GET'])
def plantilla_importacion(request):
    _contexto_m06(request)
    respuesta = HttpResponse(content_type='text/csv; charset=utf-8')
    respuesta['Content-Disposition'] = 'attachment; filename="plantilla_importacion.csv"'
    respuesta.write('\ufeff')
    csv.writer(respuesta).writerow(COLUMNAS)
    return respuesta


@login_required
@administrador_requerido
@never_cache
@csrf_protect
@require_http_methods(['GET', 'POST'])
def respaldos(request):
    contexto = _contexto_m06(request)
    formulario = GenerarRespaldoForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and formulario.is_valid():
        try:
            registro = generar_respaldo(usuario=request.user)
            if registro.estado == RespaldoBaseDatos.Estado.COMPLETADO:
                return redirect('respaldos')
            formulario.add_error(None, 'No se completó el respaldo. Consulta el historial.')
        except Exception:
            _logger_m06.exception('Error al generar respaldo M06')
            formulario.add_error(None, 'No se pudo completar la operación. Consulta el historial.')
    contexto.update(formulario=formulario, respaldos=RespaldoBaseDatos.objects.all()[:100])
    return render(request, 'principal/respaldos.html', contexto)


@login_required
@administrador_requerido
@never_cache
@csrf_protect
@require_http_methods(['GET', 'POST'])
def restaurar_respaldo(request, respaldo_id):
    contexto = _contexto_m06(request)
    respaldo = get_object_or_404(RespaldoBaseDatos, pk=respaldo_id, estado=RespaldoBaseDatos.Estado.COMPLETADO)
    formulario = RestaurarRespaldoForm(request.POST if request.method == 'POST' else None, usuario=request.user)
    destino = getattr(settings, 'CAYE_RESTORE_TEST_DB', '')
    if request.method == 'POST' and formulario.is_valid():
        try:
            registrar_bitacora(request.user, 'Solicitud de restauración de prueba', 'M06',
                               formulario.cleaned_data['motivo'], respaldo.nombre_archivo)
            restaurar_en_pruebas(respaldo, request.user, confirmacion=destino)
            return redirect('respaldos')
        except ValidationError as exc:
            formulario.add_error(None, '; '.join(exc.messages))
        except Exception:
            _logger_m06.exception('Error al restaurar respaldo M06')
            formulario.add_error(None, 'No se pudo confirmar el resultado de la restauración.')
    contexto.update(formulario=formulario, respaldo=respaldo, destino=destino)
    return render(request, 'principal/restaurar_respaldo.html', contexto)
