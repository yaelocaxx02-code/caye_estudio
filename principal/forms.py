
from django import forms
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm, SetPasswordForm
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import (
    Colonia,
    ProcesoElectivo,
    Expediente,
    Planilla,
    Integrante,
    SustitucionIntegrante,
    DatosRecepcion,
    DatosEleccion,
    ResolucionPlanilla,
    ResultadoPlanilla,
    ResolucionEleccion,
    DocumentoGenerado,
)


# ==========================================
# M01 - GESTIÓN DE USUARIOS
# ==========================================

class RegistroUsuarioForm(UserCreationForm):

    rol = forms.ModelChoiceField(
        queryset=Group.objects.filter(
            name__in=['Administrador', 'Operador']
        ),
        label='Rol del usuario',
        empty_label='Selecciona un rol',
        required=True
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'rol',
            'password1',
            'password2',
        ]

        labels = {
            'username': 'Nombre de usuario',
            'first_name': 'Nombre',
            'last_name': 'Apellidos',
            'email': 'Correo electrónico',
        }

    @transaction.atomic
    def save(self, commit=True):

        usuario = super().save(commit=False)

        if commit:
            usuario.save()
            usuario.groups.add(self.cleaned_data['rol'])

        return usuario


class EditarUsuarioForm(forms.ModelForm):

    rol = forms.ModelChoiceField(
        queryset=Group.objects.filter(
            name__in=['Administrador', 'Operador']
        ),
        label='Rol del usuario',
        empty_label='Selecciona un rol',
        required=True
    )

    class Meta:

        model = User

        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'rol',
        ]

        labels = {
            'username': 'Nombre de usuario',
            'first_name': 'Nombre',
            'last_name': 'Apellidos',
            'email': 'Correo electrónico',
        }

    def __init__(self, *args, **kwargs):

        self.usuario_actual = kwargs.pop(
            'usuario_actual', None
        )

        super().__init__(*args, **kwargs)

        if self.instance.pk:

            self.fields['rol'].initial = (
                self.instance.groups.filter(
                    name__in=['Administrador', 'Operador']
                ).first()
            )

            if self.instance.is_superuser:

                self.fields['rol'].initial = (
                    Group.objects.filter(
                        name='Administrador'
                    ).first()
                )

                self.fields['rol'].disabled = True

            elif (
                self.usuario_actual
                and self.instance.pk == self.usuario_actual.pk
            ):

                self.fields['rol'].disabled = True

    @transaction.atomic
    def save(self, commit=True):

        usuario = super().save(commit=False)

        if commit:

            usuario.save()

            if not self.fields['rol'].disabled:

                roles_anteriores = usuario.groups.filter(
                    name__in=['Administrador', 'Operador']
                )

                usuario.groups.remove(*roles_anteriores)

                usuario.groups.add(
                    self.cleaned_data['rol']
                )

        return usuario


class RestablecerPasswordForm(SetPasswordForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['new_password1'].label = (
            'Nueva contraseña'
        )

        self.fields['new_password2'].label = (
            'Confirmar nueva contraseña'
        )

        self.fields['new_password1'].widget.attrs.update({
            'placeholder': 'Introduce la nueva contraseña',
            'autocomplete': 'new-password',
        })

        self.fields['new_password2'].widget.attrs.update({
            'placeholder': 'Confirma la nueva contraseña',
            'autocomplete': 'new-password',
        })


# ==========================================
# M02 - CATÁLOGO DE COLONIAS
# ==========================================

class ColoniaForm(forms.ModelForm):

    class Meta:

        model = Colonia

        fields = [
            'nombre',
            'activa',
        ]

        widgets = {
            'nombre': forms.TextInput(attrs={
                'placeholder': 'Nombre de la colonia',
            }),
        }

    def clean_nombre(self):

        nombre = self.cleaned_data['nombre'].strip()

        colonias = Colonia.objects.filter(
            nombre__iexact=nombre
        )

        if self.instance.pk:
            colonias = colonias.exclude(
                pk=self.instance.pk
            )

        if colonias.exists():
            raise forms.ValidationError(
                'Ya existe una colonia con este nombre.'
            )

        return nombre


# ==========================================
# M02 - PROCESOS ELECTIVOS
# ==========================================

class ProcesoElectivoForm(forms.ModelForm):

    class Meta:

        model = ProcesoElectivo

        fields = [
            'nombre',
            'periodo_inicio',
            'periodo_fin',
            'fecha_inicio',
            'fecha_fin',
            'fecha_eleccion',
            'activo',
        ]

        widgets = {

            'nombre': forms.TextInput(attrs={
                'placeholder': 'Nombre del proceso electivo',
            }),

            'periodo_inicio': forms.NumberInput(attrs={
                'placeholder': 'Ejemplo: 2026',
                'min': 1900,
                'max': 9999,
                'step': 1,
            }),

            'periodo_fin': forms.NumberInput(attrs={
                'placeholder': 'Ejemplo: 2028',
                'min': 1900,
                'max': 9999,
                'step': 1,
            }),

            'fecha_inicio': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'}
            ),

            'fecha_fin': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'}
            ),

            'fecha_eleccion': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'}
            ),
        }

    def clean_nombre(self):

        nombre = self.cleaned_data['nombre'].strip()

        procesos = ProcesoElectivo.objects.filter(
            nombre__iexact=nombre
        )

        if self.instance.pk:
            procesos = procesos.exclude(
                pk=self.instance.pk
            )

        if procesos.exists():
            raise forms.ValidationError(
                'Ya existe un proceso electivo con este nombre.'
            )

        return nombre

    def clean(self):

        cleaned_data = super().clean()

        periodo_inicio = cleaned_data.get('periodo_inicio')
        periodo_fin = cleaned_data.get('periodo_fin')

        fecha_inicio = cleaned_data.get('fecha_inicio')
        fecha_fin = cleaned_data.get('fecha_fin')
        fecha_eleccion = cleaned_data.get('fecha_eleccion')

        if (
            periodo_inicio is not None
            and periodo_fin is None
            and 'periodo_fin' not in self.errors
        ):

            self.add_error(
                'periodo_fin',
                'Introduce el año final del periodo.'
            )

        if (
            periodo_fin is not None
            and periodo_inicio is None
            and 'periodo_inicio' not in self.errors
        ):

            self.add_error(
                'periodo_inicio',
                'Introduce el año inicial del periodo.'
            )

        if (
            periodo_inicio is not None
            and periodo_fin is not None
            and periodo_fin < periodo_inicio
        ):

            self.add_error(
                'periodo_fin',
                'El año final no puede ser anterior '
                'al año inicial del periodo.'
            )

        if (
            fecha_inicio
            and fecha_fin
            and fecha_fin < fecha_inicio
        ):

            self.add_error(
                'fecha_fin',
                'La fecha de finalización no puede ser '
                'anterior a la fecha de inicio.'
            )

        if (
            fecha_inicio
            and fecha_eleccion
            and fecha_eleccion < fecha_inicio
        ):

            self.add_error(
                'fecha_eleccion',
                'La fecha de elección no puede ser '
                'anterior al inicio del proceso electivo.'
            )

        elif (
            fecha_fin
            and fecha_eleccion
            and fecha_eleccion > fecha_fin
        ):

            self.add_error(
                'fecha_eleccion',
                'La fecha de elección no puede ser '
                'posterior al final del proceso electivo.'
            )

        if self.instance.pk and fecha_eleccion:

            expedientes_incompatibles = Expediente.objects.filter(
                proceso_electivo=self.instance,
                activo=True,
                fecha_recepcion__gt=fecha_eleccion
            ).exists()

            if expedientes_incompatibles:

                self.add_error(
                    'fecha_eleccion',
                    'Existen expedientes con una fecha de '
                    'recepción posterior a esta elección.'
                )

        return cleaned_data


# ==========================================
# M02 - REGISTRO Y EDICIÓN DE EXPEDIENTES
# ==========================================

class ExpedienteForm(forms.ModelForm):

    class Meta:

        model = Expediente

        fields = [
            'numero_expediente',
            'colonia',
            'proceso_electivo',
            'fecha_recepcion',
            'hora_recepcion',
            'observaciones',
        ]

        widgets = {

            'numero_expediente': forms.TextInput(attrs={
                'placeholder': 'Introduce el número de expediente',
            }),

            'fecha_recepcion': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'}
            ),

            'hora_recepcion': forms.TimeInput(
                format='%H:%M',
                attrs={'type': 'time'}
            ),

            'observaciones': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Observaciones adicionales',
            }),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        colonias = Colonia.objects.filter(
            activa=True
        )

        procesos = ProcesoElectivo.objects.filter(
            activo=True
        )

        if self.instance.pk:

            colonias = Colonia.objects.filter(
                Q(activa=True)
                | Q(pk=self.instance.colonia_id)
            )

            procesos = ProcesoElectivo.objects.filter(
                Q(activo=True)
                | Q(pk=self.instance.proceso_electivo_id)
            )

        self.fields['colonia'].queryset = (
            colonias.order_by('nombre')
        )

        self.fields['proceso_electivo'].queryset = (
            procesos.order_by('nombre')
        )

        self.fields['colonia'].empty_label = (
            'Selecciona una colonia'
        )

        self.fields['proceso_electivo'].empty_label = (
            'Selecciona un proceso electivo'
        )

    def clean_numero_expediente(self):

        numero = self.cleaned_data[
            'numero_expediente'
        ].strip()

        expedientes = Expediente.objects.filter(
            numero_expediente__iexact=numero
        )

        if self.instance.pk:
            expedientes = expedientes.exclude(
                pk=self.instance.pk
            )

        if expedientes.exists():
            raise forms.ValidationError(
                'Ya existe un expediente con este número.'
            )

        return numero

    def clean(self):

        cleaned_data = super().clean()

        proceso_electivo = cleaned_data.get(
            'proceso_electivo'
        )

        fecha_recepcion = cleaned_data.get(
            'fecha_recepcion'
        )

        hora_recepcion = cleaned_data.get(
            'hora_recepcion'
        )

        if (
            fecha_recepcion is not None
            and hora_recepcion is None
            and 'hora_recepcion' not in self.errors
        ):

            self.add_error(
                'hora_recepcion',
                'Introduce la hora de recepción.'
            )

        if (
            hora_recepcion is not None
            and fecha_recepcion is None
            and 'fecha_recepcion' not in self.errors
        ):

            self.add_error(
                'fecha_recepcion',
                'Introduce la fecha de recepción.'
            )

        if (
            proceso_electivo
            and proceso_electivo.fecha_eleccion
            and fecha_recepcion
            and fecha_recepcion > proceso_electivo.fecha_eleccion
        ):

            self.add_error(
                'fecha_recepcion',
                'La fecha de recepción no puede ser '
                'posterior a la fecha de elección.'
            )

        if self.instance.pk and not self.instance.activo:

            raise forms.ValidationError(
                'No se puede editar un expediente eliminado.'
            )

        if (
            self.instance.pk
            and self.instance.etapa == Expediente.Etapa.CONCLUIDO
            and self.has_changed()
        ):

            raise forms.ValidationError(
                'No se puede editar un expediente concluido.'
            )

        return cleaned_data


# ==========================================
# M02 - CAMBIO DE ETAPA
# ==========================================

class CambioEtapaForm(forms.Form):

    etapa = forms.ChoiceField(
        choices=Expediente.Etapa.choices,
        label='Nueva etapa del expediente'
    )

    motivo = forms.CharField(
        label='Motivo del cambio',
        max_length=2000,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Describe el motivo del cambio de etapa',
        })
    )

    def __init__(self, *args, expediente=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.expediente = expediente

        etapas = list(Expediente.Etapa.choices)

        valores = [valor for valor, etiqueta in etapas]

        permitidas = []

        if expediente and expediente.activo:

            etapa_actual = expediente.etapa

            if not etapa_actual:

                permitidas = [
                    Expediente.Etapa.RECEPCION
                ]

            elif etapa_actual in valores:

                posicion = valores.index(etapa_actual)

                if posicion + 1 < len(valores):

                    permitidas = [
                        valores[posicion + 1]
                    ]

        self.fields['etapa'].choices = [
            (valor, etiqueta)
            for valor, etiqueta in etapas
            if valor in permitidas
        ]

    def clean(self):

        cleaned_data = super().clean()

        if not self.expediente:

            raise forms.ValidationError(
                'No se identificó el expediente.'
            )

        if not self.expediente.activo:

            raise forms.ValidationError(
                'El expediente se encuentra eliminado.'
            )

        if (
            self.expediente.etapa
            == Expediente.Etapa.CONCLUIDO
        ):

            raise forms.ValidationError(
                'El expediente ya está concluido.'
            )

        return cleaned_data


# ==========================================
# M02 - ELIMINACIÓN CONTROLADA
# ==========================================

class EliminarExpedienteForm(forms.Form):

    motivo_eliminacion = forms.CharField(
        label='Motivo de eliminación',
        max_length=2000,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Describe el motivo de eliminación',
        })
    )

    referencia_autorizacion = forms.CharField(
        label='Referencia de autorización de la dirección',
        max_length=255,
        widget=forms.TextInput(attrs={
            'placeholder': 'Número de oficio o referencia',
        })
    )

    confirmar = forms.BooleanField(
        label=(
            'Confirmo que cuento con la autorización '
            'de la dirección para eliminar este expediente.'
        ),
        required=True
    )


# ==========================================
# M03 - REGISTRO Y EDICIÓN DE PLANILLAS
# ==========================================

class PlanillaForm(forms.ModelForm):

    class Meta:

        model = Planilla

        fields = [
            'expediente',
            'nombre',
            'solicitud_escrita',
            'observaciones',
        ]

        widgets = {

            'nombre': forms.TextInput(attrs={
                'placeholder': 'Nombre de la planilla',
            }),

            'observaciones': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Observaciones de la planilla',
            }),
        }

    def __init__(self, *args, expediente=None, **kwargs):

        super().__init__(*args, **kwargs)

        expedientes = Expediente.objects.filter(
            activo=True
        ).exclude(
            etapa=Expediente.Etapa.CONCLUIDO
        )

        if self.instance.pk:

            self.fields['expediente'].queryset = (
                Expediente.objects.filter(
                    pk=self.instance.expediente_id
                )
            )

            self.fields['expediente'].disabled = True

        elif expediente is not None:

            self.fields['expediente'].queryset = (
                expedientes.filter(pk=expediente.pk)
            )

            self.fields['expediente'].initial = expediente

            self.fields['expediente'].disabled = True

        else:

            self.fields['expediente'].queryset = (
                expedientes.order_by('numero_expediente')
            )

        self.fields['expediente'].empty_label = (
            'Selecciona un expediente'
        )

    def clean(self):

        cleaned_data = super().clean()

        expediente = cleaned_data.get('expediente')
        nombre = cleaned_data.get('nombre')

        if expediente:

            if not expediente.activo:

                self.add_error(
                    'expediente',
                    'El expediente se encuentra eliminado.'
                )

            elif expediente.etapa == Expediente.Etapa.CONCLUIDO:

                self.add_error(
                    'expediente',
                    'El expediente ya está concluido.'
                )

        if self.instance.pk and not self.instance.activa:

            raise forms.ValidationError(
                'La planilla se encuentra inactiva.'
            )

        if expediente and nombre:

            nombre = nombre.strip()

            cleaned_data['nombre'] = nombre

            planillas = Planilla.objects.filter(
                expediente=expediente,
                nombre__iexact=nombre
            )

            if self.instance.pk:

                planillas = planillas.exclude(
                    pk=self.instance.pk
                )

            if planillas.exists():

                self.add_error(
                    'nombre',
                    'Ya existe una planilla con este nombre '
                    'dentro del expediente.'
                )

        return cleaned_data


# ==========================================
# M03 - REGISTRO Y EDICIÓN DE INTEGRANTES
# ==========================================

class IntegranteForm(forms.ModelForm):

    class Meta:

        model = Integrante

        fields = [
            'nombre',
            'apellido_paterno',
            'apellido_materno',
            'tipo',
            'cargo',
            'fecha_nacimiento',
            'genero',
            'escolaridad',
            'entrega_ine',
            'entrega_constancia_vecindad',
            'entrega_acta_nacimiento',
            'observaciones',
        ]

        widgets = {

            'nombre': forms.TextInput(attrs={
                'placeholder': 'Nombre o nombres',
            }),

            'apellido_paterno': forms.TextInput(attrs={
                'placeholder': 'Apellido paterno',
            }),

            'apellido_materno': forms.TextInput(attrs={
                'placeholder': 'Apellido materno',
            }),

            'fecha_nacimiento': forms.DateInput(
                format='%Y-%m-%d',
                attrs={
                    'type': 'date',
                }
            ),

            'observaciones': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Observaciones del integrante',
            }),
        }

    def __init__(self, *args, planilla=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.planilla = planilla

        if self.instance.pk:

            self.planilla = self.instance.planilla

            self.fields['tipo'].disabled = True

            self.fields['cargo'].disabled = True

        elif self.planilla is not None:

            self.instance.planilla = self.planilla

        self.fields['fecha_nacimiento'].widget.attrs[
            'max'
        ] = timezone.localdate().isoformat()

    def clean(self):

        cleaned_data = super().clean()

        if not self.planilla:

            raise forms.ValidationError(
                'No se identificó la planilla.'
            )

        if not self.planilla.activa:

            raise forms.ValidationError(
                'La planilla se encuentra inactiva.'
            )

        if not self.planilla.expediente.activo:

            raise forms.ValidationError(
                'El expediente se encuentra eliminado.'
            )

        if (
            self.planilla.expediente.etapa
            == Expediente.Etapa.CONCLUIDO
        ):

            raise forms.ValidationError(
                'El expediente ya está concluido.'
            )

        if self.instance.pk and not self.instance.activo:

            raise forms.ValidationError(
                'No se puede editar un integrante sustituido.'
            )

        fecha_nacimiento = cleaned_data.get(
            'fecha_nacimiento'
        )

        if (
            fecha_nacimiento
            and fecha_nacimiento > timezone.localdate()
        ):

            self.add_error(
                'fecha_nacimiento',
                'La fecha de nacimiento no puede ser futura.'
            )

        return cleaned_data


# ==========================================
# M03 - SUSTITUCIÓN CONTROLADA
# ==========================================

class SustitucionIntegranteForm(forms.Form):

    nombre = forms.CharField(
        label='Nombre o nombres del nuevo integrante',
        max_length=150
    )

    apellido_paterno = forms.CharField(
        label='Apellido paterno',
        max_length=100
    )

    apellido_materno = forms.CharField(
        label='Apellido materno',
        max_length=100,
        required=False
    )

    fecha_nacimiento = forms.DateField(
        label='Fecha de nacimiento',
        required=False,
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date'}
        )
    )

    genero = forms.ChoiceField(
        label='Género',
        choices=[
            ('', 'Selecciona una opción'),
            *Integrante.Genero.choices
        ],
        required=False
    )

    escolaridad = forms.ChoiceField(
        label='Escolaridad',
        choices=[
            ('', 'Selecciona una opción'),
            *Integrante.Escolaridad.choices
        ],
        required=False
    )

    entrega_ine = forms.BooleanField(
        label='Entregó identificación INE',
        required=False
    )

    entrega_constancia_vecindad = forms.BooleanField(
        label='Entregó constancia de vecindad',
        required=False
    )

    entrega_acta_nacimiento = forms.BooleanField(
        label='Entregó acta de nacimiento',
        required=False
    )

    observaciones = forms.CharField(
        label='Observaciones del nuevo integrante',
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
        })
    )

    motivo = forms.CharField(
        label='Motivo de sustitución',
        max_length=2000,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Describe el motivo de la sustitución',
        })
    )

    referencia_autorizacion = forms.CharField(
        label='Referencia de autorización',
        max_length=255,
        widget=forms.TextInput(attrs={
            'placeholder': 'Número de oficio o referencia',
        })
    )

    confirmar = forms.BooleanField(
        label='Confirmo la sustitución del integrante.',
        required=True
    )

    def __init__(self, *args, integrante=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.integrante = integrante

        self.fields['fecha_nacimiento'].widget.attrs[
            'max'
        ] = timezone.localdate().isoformat()

    def clean_fecha_nacimiento(self):

        fecha = self.cleaned_data.get(
            'fecha_nacimiento'
        )

        if fecha and fecha > timezone.localdate():

            raise forms.ValidationError(
                'La fecha de nacimiento no puede ser futura.'
            )

        return fecha

    def clean(self):

        cleaned_data = super().clean()

        if not self.integrante:

            raise forms.ValidationError(
                'No se identificó el integrante.'
            )

        if not self.integrante.activo:

            raise forms.ValidationError(
                'El integrante ya fue sustituido.'
            )

        if not self.integrante.planilla.activa:

            raise forms.ValidationError(
                'La planilla se encuentra inactiva.'
            )

        expediente = self.integrante.planilla.expediente

        if not expediente.activo:

            raise forms.ValidationError(
                'El expediente se encuentra eliminado.'
            )

        if expediente.etapa == Expediente.Etapa.CONCLUIDO:

            raise forms.ValidationError(
                'El expediente ya está concluido.'
            )

        return cleaned_data


# ==========================================
# M03 - BÚSQUEDA DE PLANILLAS E INTEGRANTES
# ==========================================

class BuscarPlanillasForm(forms.Form):

    q = forms.CharField(
        label='Buscar planilla o integrante',
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': (
                'Planilla, integrante, colonia o expediente'
            ),
        })
    )

    expediente = forms.ModelChoiceField(
        queryset=Expediente.objects.none(),
        label='Expediente',
        required=False,
        empty_label='Todos los expedientes'
    )

    estado = forms.ChoiceField(
        label='Estado de la planilla',
        required=False,
        choices=[
            ('', 'Todas las planillas'),
            ('completa', 'Completa'),
            ('incompleta', 'Incompleta'),
        ]
    )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['expediente'].queryset = (
            Expediente.objects.filter(
                activo=True
            ).order_by('numero_expediente')
        )


# ==========================================
# M04 - AUTOMATIZACIÓN DOCUMENTAL
# ==========================================

class FormularioDocumental(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            if isinstance(campo, forms.DateField):
                campo.widget = forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})
            elif isinstance(campo, forms.TimeField):
                campo.widget = forms.TimeInput(format='%H:%M:%S', attrs={'type': 'time', 'step': 1})
            elif isinstance(campo.widget, forms.Textarea):
                campo.widget.attrs['rows'] = 3


class FormularioDatosPlanilla(FormularioDocumental):
    def __init__(self, *args, planilla=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.planilla = planilla or (self.instance.planilla if self.instance.planilla_id else None)
        if self.planilla and not self.instance.planilla_id:
            self.instance.planilla = self.planilla

    def clean(self):
        datos = super().clean()
        if not self.planilla or self.instance.planilla_id != self.planilla.pk:
            raise forms.ValidationError('No se identificó la planilla correspondiente.')
        if not self.planilla.activa or not self.planilla.expediente.activo:
            raise forms.ValidationError('La planilla o el expediente se encuentra inactivo.')
        if self.planilla.expediente.etapa == Expediente.Etapa.CONCLUIDO:
            raise forms.ValidationError('El expediente está concluido.')
        return datos


class DatosRecepcionForm(FormularioDatosPlanilla):
    class Meta:
        model = DatosRecepcion
        fields = [
            'representante_propietario', 'representante_suplente',
            'correo_notificaciones', 'escrito_integrantes', 'escrito_genero',
            'cantidad_escritos_genero', 'entrega_logotipo', 'escrito_notificaciones',
            'fotografias_integrantes', 'solicitud_representantes', 'ine_representantes',
            'declaracion_representantes', 'fotografias_representantes',
            'observaciones_logotipo', 'observaciones_fotografias',
            'observaciones_representantes', 'funcionario_registro',
        ]


class DatosEleccionForm(FormularioDocumental):
    class Meta:
        model = DatosEleccion
        fields = [
            'fecha_convocatoria', 'registro_inicio', 'registro_fin',
            'fecha_planeacion', 'hora_planeacion_inicio', 'hora_planeacion_fin',
            'lugar_votacion', 'boletas', 'fecha_acreditacion',
            'funcionario_planeacion', 'acuerdos', 'hora_jornada_inicio',
            'hora_jornada_fin', 'fecha_computo', 'hora_computo_inicio',
            'hora_computo_fin', 'funcionario_computo', 'votos_nulos',
            'boletas_no_utilizadas',
        ]

    def __init__(self, *args, expediente=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.expediente = expediente
        if expediente and not self.instance.pk:
            self.instance.colonia = expediente.colonia
            self.instance.proceso_electivo = expediente.proceso_electivo

    def clean(self):
        datos = super().clean()
        e = self.expediente
        if not e or not e.activo or e.etapa == Expediente.Etapa.CONCLUIDO:
            raise forms.ValidationError('Se requiere un expediente activo y no concluido.')
        if (self.instance.colonia_id, self.instance.proceso_electivo_id) != (e.colonia_id, e.proceso_electivo_id):
            raise forms.ValidationError('Los datos no corresponden a esta elección.')
        convocatoria = datos.get('fecha_convocatoria')
        inicio = datos.get('registro_inicio')
        if convocatoria and inicio and inicio < convocatoria:
            self.add_error('registro_inicio', 'El registro no puede comenzar antes de la convocatoria.')
        boletas = datos.get('boletas')
        nulos = datos.get('votos_nulos')
        sobrantes = datos.get('boletas_no_utilizadas')
        validos = self.instance.votos_validos if self.instance.pk else 0
        if boletas is not None and validos + (nulos or 0) + (sobrantes or 0) > boletas:
            self.add_error('boletas', 'Los votos registrados y las boletas no utilizadas superan las boletas disponibles.')
        return datos


class ResolucionPlanillaForm(FormularioDatosPlanilla):
    class Meta:
        model = ResolucionPlanilla
        fields = ['fecha_dictamen', 'procedente', 'fundamento_resolucion', 'director', 'fecha_constancia', 'subsecretario']

    def clean(self):
        datos = super().clean()
        if datos.get('fecha_constancia') and datos.get('procedente') is not True:
            self.add_error('fecha_constancia', 'La constancia requiere una resolución procedente.')
        return datos


class ResultadoPlanillaForm(FormularioDocumental):
    class Meta:
        model = ResultadoPlanilla
        fields = ['planilla', 'votos']

    def __init__(self, *args, eleccion=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.eleccion = eleccion or (self.instance.eleccion if self.instance.eleccion_id else None)
        self.fields['planilla'].queryset = Planilla.objects.none()
        if self.eleccion:
            if not self.instance.eleccion_id:
                self.instance.eleccion = self.eleccion
            self.fields['planilla'].queryset = Planilla.objects.filter(
                activa=True, expediente__activo=True,
                expediente__colonia_id=self.eleccion.colonia_id,
                expediente__proceso_electivo_id=self.eleccion.proceso_electivo_id,
            ).exclude(expediente__etapa=Expediente.Etapa.CONCLUIDO).order_by('nombre')
        if self.instance.pk:
            self.fields['planilla'].disabled = True

    def clean(self):
        datos = super().clean()
        if not self.eleccion or not self.eleccion.pk or self.instance.eleccion_id != self.eleccion.pk:
            raise forms.ValidationError('No se identificó la elección correspondiente.')
        planilla, votos = datos.get('planilla'), datos.get('votos')
        if planilla:
            otros = self.eleccion.resultados.exclude(pk=self.instance.pk)
            if otros.filter(planilla=planilla).exists():
                self.add_error('planilla', 'Ya existe un resultado para esta planilla.')
            if votos is not None and self.eleccion.boletas is not None:
                total = sum(otros.values_list('votos', flat=True)) + votos + (self.eleccion.votos_nulos or 0) + (self.eleccion.boletas_no_utilizadas or 0)
                if total > self.eleccion.boletas:
                    self.add_error('votos', 'El total supera las boletas disponibles.')
        return datos


class ResolucionEleccionForm(FormularioDocumental):
    class Meta:
        model = ResolucionEleccion
        fields = ['planilla_reconocida', 'valida', 'inconformidades', 'fundamento_resolucion', 'fecha_dictamen', 'hora_dictamen', 'vigencia_inicio', 'vigencia_fin', 'director', 'fecha_mayoria', 'secretario', 'subsecretario']

    def __init__(self, *args, eleccion=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.eleccion = eleccion or (self.instance.eleccion if self.instance.eleccion_id else None)
        self.fields['planilla_reconocida'].queryset = Planilla.objects.none()
        if self.eleccion:
            if not self.instance.eleccion_id:
                self.instance.eleccion = self.eleccion
            self.fields['planilla_reconocida'].queryset = Planilla.objects.filter(
                activa=True, expediente__activo=True,
                expediente__colonia_id=self.eleccion.colonia_id,
                expediente__proceso_electivo_id=self.eleccion.proceso_electivo_id,
            ).order_by('nombre')

    def clean(self):
        datos = super().clean()
        if not self.eleccion or not self.eleccion.pk or self.instance.eleccion_id != self.eleccion.pk:
            raise forms.ValidationError('No se identificó la elección correspondiente.')
        if datos.get('fecha_mayoria') and (datos.get('valida') is not True or not datos.get('planilla_reconocida')):
            self.add_error('fecha_mayoria', 'Se requiere una resolución válida y una planilla reconocida.')
        return datos


class GenerarDocumentoForm(forms.Form):
    tipo = forms.ChoiceField(choices=DocumentoGenerado.Tipo.choices, label='Tipo de documento')
    planilla = forms.ModelChoiceField(queryset=Planilla.objects.none(), required=False, label='Planilla', empty_label='Selecciona una planilla si corresponde')

    def __init__(self, *args, expediente=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.expediente = expediente
        if expediente and expediente.activo:
            self.fields['planilla'].queryset = expediente.planillas.filter(activa=True).order_by('nombre')

    def clean(self):
        datos = super().clean()
        if not self.expediente or not self.expediente.activo:
            raise forms.ValidationError('Se requiere un expediente activo.')
        tipo = datos.get('tipo')
        planilla = datos.get('planilla')
        tipos_planilla = {DocumentoGenerado.Tipo.RECEPCION, DocumentoGenerado.Tipo.PROCEDENCIA, DocumentoGenerado.Tipo.CONSTANCIA}
        if tipo in tipos_planilla and not planilla:
            self.add_error('planilla', 'Selecciona la planilla correspondiente.')
        elif tipo and tipo not in tipos_planilla and planilla:
            self.add_error('planilla', 'Este documento se genera a nivel de expediente; deja la planilla sin seleccionar.')
        return datos

# ==========================================
# M05 - CONSULTAS Y FILTROS
# ==========================================

class ConsultaGeneralForm(forms.Form):
    numero_expediente = forms.CharField(
        label='Número de expediente', required=False, max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Buscar expediente...'}),
    )
    colonia = forms.ModelChoiceField(
        queryset=Colonia.objects.none(), required=False,
        label='Colonia', empty_label='Todas las colonias',
    )
    planilla = forms.CharField(
        label='Planilla', required=False, max_length=200,
        widget=forms.TextInput(attrs={'placeholder': 'Buscar planilla...'}),
    )
    proceso_electivo = forms.ModelChoiceField(
        queryset=ProcesoElectivo.objects.none(), required=False,
        label='Proceso electivo', empty_label='Todos los procesos',
    )
    fecha_desde = forms.DateField(
        label='Fecha de recepción desde', required=False,
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
    )
    fecha_hasta = forms.DateField(
        label='Fecha de recepción hasta', required=False,
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
    )
    edad_minima = forms.IntegerField(
        label='Edad mínima', required=False, min_value=0,
        max_value=150, widget=forms.NumberInput(attrs={'placeholder': 'Sin límite'}),
    )
    edad_maxima = forms.IntegerField(
        label='Edad máxima', required=False, min_value=0,
        max_value=150, widget=forms.NumberInput(attrs={'placeholder': 'Sin límite'}),
    )
    genero = forms.ChoiceField(
        label='Género', required=False,
        choices=[('', 'Todos'), *Integrante.Genero.choices],
    )
    escolaridad = forms.ChoiceField(
        label='Escolaridad', required=False,
        choices=[('', 'Todas'), *Integrante.Escolaridad.choices],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Incluye catálogos históricos vinculados a expedientes activos.
        self.fields['colonia'].queryset = Colonia.objects.filter(
            expedientes__activo=True
        ).distinct().order_by('nombre')
        self.fields['proceso_electivo'].queryset = ProcesoElectivo.objects.filter(
            expedientes__activo=True
        ).distinct().order_by('nombre')

    def clean(self):
        datos = super().clean()
        desde = datos.get('fecha_desde')
        hasta = datos.get('fecha_hasta')
        minima = datos.get('edad_minima')
        maxima = datos.get('edad_maxima')

        if desde is not None and hasta is not None and hasta < desde:
            self.add_error('fecha_hasta', 'La fecha final no puede ser anterior a la inicial.')

        if minima is not None and maxima is not None and maxima < minima:
            self.add_error('edad_maxima', 'La edad máxima no puede ser menor que la mínima.')

        return datos


# ==========================================
# M06 - IMPORTACIONES Y RESPALDOS
# ==========================================

class ImportacionHistoricaForm(forms.Form):
    archivo = forms.FileField(
        label='Archivo histórico',
        help_text='Formato CSV o XLSX. Tamaño máximo: 10 MB.',
        widget=forms.ClearableFileInput(attrs={'accept': '.csv,.xlsx'}),
    )

    def clean_archivo(self):
        from pathlib import Path
        archivo = self.cleaned_data['archivo']
        if Path(archivo.name).suffix.lower() not in {'.csv', '.xlsx'}:
            raise forms.ValidationError('Selecciona un archivo CSV o XLSX.')
        if not archivo.size or archivo.size > 10 * 1024 * 1024:
            raise forms.ValidationError('El archivo debe contener datos y no superar 10 MB.')
        return archivo


class ConfirmarImportacionForm(forms.Form):
    token = forms.CharField(max_length=128, widget=forms.HiddenInput())
    confirmar = forms.BooleanField(
        label='He revisado los resultados y confirmo la importación de los registros válidos.',
    )


class GenerarRespaldoForm(forms.Form):
    confirmar = forms.BooleanField(label='Confirmo la generación del respaldo de la base de datos.')


class RestaurarRespaldoForm(forms.Form):
    motivo = forms.CharField(
        label='Motivo de restauración', max_length=2000,
        widget=forms.Textarea(attrs={'rows': 4}),
    )
    palabra_confirmacion = forms.CharField(
        label='Escribe RESTAURAR para confirmar', max_length=20,
    )
    password = forms.CharField(
        label='Tu contraseña de administrador', strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )
    confirmar = forms.BooleanField(
        label='Comprendo que una restauración puede reemplazar información posterior al respaldo.',
    )

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario

    def clean_palabra_confirmacion(self):
        valor = self.cleaned_data['palabra_confirmacion']
        if valor != 'RESTAURAR':
            raise forms.ValidationError('Escribe exactamente RESTAURAR.')
        return valor

    def clean_password(self):
        password = self.cleaned_data['password']
        usuario = self.usuario
        if not usuario or not usuario.is_authenticated or not usuario.is_active or not (usuario.is_superuser or usuario.groups.filter(name='Administrador').exists()):
            raise forms.ValidationError('Se requiere un administrador activo.')
        if not usuario.check_password(password):
            raise forms.ValidationError('La contraseña no es correcta.')
        return password
