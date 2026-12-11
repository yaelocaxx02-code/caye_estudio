
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError


# ==========================================
# M01 - BITÁCORA DE ACCIONES
# ==========================================

class Bitacora(models.Model):

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registros_bitacora',
        verbose_name='Usuario responsable'
    )

    nombre_usuario = models.CharField(
        max_length=150,
        verbose_name='Nombre del usuario'
    )

    accion = models.CharField(
        max_length=100,
        verbose_name='Acción realizada'
    )

    modulo = models.CharField(
        max_length=100,
        verbose_name='Módulo'
    )

    registro_afectado = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Registro afectado'
    )

    descripcion = models.TextField(
        verbose_name='Descripción de la acción'
    )

    fecha_hora = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name='Fecha y hora'
    )

    class Meta:
        db_table = 'bitacora'
        verbose_name = 'Registro de bitácora'
        verbose_name_plural = 'Registros de bitácora'
        ordering = ['-fecha_hora', '-id']

    def __str__(self):
        return f'{self.nombre_usuario} - {self.accion}'


# ==========================================
# M02 - CATÁLOGO DE COLONIAS
# ==========================================

class Colonia(models.Model):

    nombre = models.CharField(
        max_length=200,
        unique=True,
        verbose_name='Nombre de la colonia'
    )

    activa = models.BooleanField(
        default=True,
        verbose_name='Colonia activa'
    )

    class Meta:
        db_table = 'colonias'
        verbose_name = 'Colonia'
        verbose_name_plural = 'Colonias'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


# ==========================================
# M02 - PROCESOS ELECTIVOS
# ==========================================

class ProcesoElectivo(models.Model):

    nombre = models.CharField(
        max_length=200,
        unique=True,
        verbose_name='Nombre del proceso electivo'
    )

    periodo_inicio = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1900),
            MaxValueValidator(9999)
        ],
        verbose_name='Año inicial del periodo'
    )

    periodo_fin = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1900),
            MaxValueValidator(9999)
        ],
        verbose_name='Año final del periodo'
    )

    fecha_inicio = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de inicio'
    )

    fecha_fin = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de finalización'
    )

    fecha_eleccion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de la elección'
    )

    activo = models.BooleanField(
        default=True,
        verbose_name='Proceso activo'
    )

    @property
    def periodo(self):

        if (
            self.periodo_inicio is not None
            and self.periodo_fin is not None
        ):
            return (
                f'{self.periodo_inicio}-'
                f'{self.periodo_fin}'
            )

        return ''

    class Meta:
        db_table = 'procesos_electivos'
        verbose_name = 'Proceso electivo'
        verbose_name_plural = 'Procesos electivos'
        ordering = ['-id']

    def __str__(self):
        return self.nombre


# ==========================================
# M02 - GESTIÓN DE EXPEDIENTES
# ==========================================

class Expediente(models.Model):

    class Etapa(models.TextChoices):

        RECEPCION = 'Recepción de solicitud', 'Recepción de solicitud'

        DICTAMEN = 'Dictamen de procedencia', 'Dictamen de procedencia'

        CONSTANCIA = 'Constancia de procedencia', 'Constancia de procedencia'

        PLANEACION = 'Mesa de planeación', 'Mesa de planeación'

        COMPUTO = 'Cómputo final', 'Cómputo final'

        VALIDEZ = 'Dictamen de validez', 'Dictamen de validez'

        MAYORIA = 'Constancia de mayoría', 'Constancia de mayoría'

        CONCLUIDO = 'Concluido', 'Concluido'

    numero_expediente = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Número de expediente'
    )

    colonia = models.ForeignKey(
        Colonia,
        on_delete=models.PROTECT,
        related_name='expedientes',
        verbose_name='Colonia'
    )

    proceso_electivo = models.ForeignKey(
        ProcesoElectivo,
        on_delete=models.PROTECT,
        related_name='expedientes',
        verbose_name='Proceso electivo'
    )

    fecha_recepcion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de recepción de solicitud'
    )

    hora_recepcion = models.TimeField(
        null=True,
        blank=True,
        verbose_name='Hora de recepción de solicitud'
    )

    etapa = models.CharField(
        max_length=150,
        choices=Etapa.choices,
        default=Etapa.RECEPCION,
        blank=True,
        verbose_name='Etapa del proceso'
    )

    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )

    activo = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name='Expediente activo'
    )

    motivo_eliminacion = models.TextField(
        blank=True,
        verbose_name='Motivo de eliminación'
    )

    referencia_autorizacion = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Referencia de autorización de la dirección'
    )

    eliminado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expedientes_eliminados',
        verbose_name='Eliminado por'
    )

    fecha_eliminacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de eliminación'
    )

    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expedientes_creados',
        verbose_name='Registrado por'
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name='Fecha de registro'
    )

    fecha_modificacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Última modificación'
    )

    class Meta:
        db_table = 'expedientes'
        verbose_name = 'Expediente'
        verbose_name_plural = 'Expedientes'
        ordering = ['-fecha_registro', '-id']

    def __str__(self):
        return self.numero_expediente


# ==========================================
# M03 - GESTIÓN DE PLANILLAS
# ==========================================

class Planilla(models.Model):

    expediente = models.ForeignKey(
        Expediente,
        on_delete=models.PROTECT,
        related_name='planillas',
        verbose_name='Expediente'
    )

    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre de la planilla'
    )

    solicitud_escrita = models.BooleanField(
        default=False,
        verbose_name='Entregó solicitud escrita'
    )

    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )

    activa = models.BooleanField(
        default=True,
        verbose_name='Planilla activa'
    )

    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='planillas_creadas',
        verbose_name='Registrado por'
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de registro'
    )

    fecha_modificacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Última modificación'
    )

    @property
    def total_propietarios(self):

        return self.integrantes.filter(
            tipo='PROPIETARIO',
            activo=True
        ).count()

    @property
    def total_suplentes(self):

        return self.integrantes.filter(
            tipo='SUPLENTE',
            activo=True
        ).count()

    @property
    def completa(self):

        return (
            self.total_propietarios == 5
            and self.total_suplentes == 5
        )

    class Meta:

        db_table = 'planillas'

        verbose_name = 'Planilla'

        verbose_name_plural = 'Planillas'

        ordering = ['-fecha_registro', '-id']

        constraints = [

            models.UniqueConstraint(
                fields=['expediente', 'nombre'],
                name='planilla_nombre_unico_expediente'
            ),

        ]

    def __str__(self):
        return self.nombre


# ==========================================
# M03 - INTEGRANTES DE PLANILLAS
# ==========================================

class Integrante(models.Model):

    class Tipo(models.TextChoices):

        PROPIETARIO = 'PROPIETARIO', 'Propietario'

        SUPLENTE = 'SUPLENTE', 'Suplente'

    class Cargo(models.TextChoices):

        PRESIDENCIA = 'PRESIDENCIA', 'Presidencia'

        SECRETARIA = 'SECRETARIA', 'Secretaría'

        TESORERIA = 'TESORERIA', 'Tesorería'

        VOCAL_1 = 'VOCAL_1', 'Primer vocal'

        VOCAL_2 = 'VOCAL_2', 'Segundo vocal'

    class Genero(models.TextChoices):

        FEMENINO = 'FEMENINO', 'Femenino'

        MASCULINO = 'MASCULINO', 'Masculino'

        OTRO = 'OTRO', 'Otro'

        NO_ESPECIFICADO = 'NO_ESPECIFICADO', 'No especificado'

    class Escolaridad(models.TextChoices):

        SIN_ESCOLARIDAD = 'SIN_ESCOLARIDAD', 'Sin escolaridad'

        PRIMARIA = 'PRIMARIA', 'Primaria'

        SECUNDARIA = 'SECUNDARIA', 'Secundaria'

        BACHILLERATO = 'BACHILLERATO', 'Bachillerato'

        TECNICA = 'TECNICA', 'Carrera técnica'

        LICENCIATURA = 'LICENCIATURA', 'Licenciatura'

        POSGRADO = 'POSGRADO', 'Posgrado'

        OTRA = 'OTRA', 'Otra'

    planilla = models.ForeignKey(
        Planilla,
        on_delete=models.PROTECT,
        related_name='integrantes',
        verbose_name='Planilla'
    )

    nombre = models.CharField(
        max_length=150,
        verbose_name='Nombre o nombres'
    )

    apellido_paterno = models.CharField(
        max_length=100,
        verbose_name='Apellido paterno'
    )

    apellido_materno = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Apellido materno'
    )

    tipo = models.CharField(
        max_length=20,
        choices=Tipo.choices,
        verbose_name='Tipo de integrante'
    )

    cargo = models.CharField(
        max_length=30,
        choices=Cargo.choices,
        verbose_name='Cargo'
    )

    fecha_nacimiento = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de nacimiento'
    )

    genero = models.CharField(
        max_length=20,
        choices=Genero.choices,
        blank=True,
        verbose_name='Género'
    )

    escolaridad = models.CharField(
        max_length=30,
        choices=Escolaridad.choices,
        blank=True,
        verbose_name='Escolaridad'
    )

    entrega_ine = models.BooleanField(
        default=False,
        verbose_name='Entregó identificación INE'
    )

    entrega_constancia_vecindad = models.BooleanField(
        default=False,
        verbose_name='Entregó constancia de vecindad'
    )

    entrega_acta_nacimiento = models.BooleanField(
        default=False,
        verbose_name='Entregó acta de nacimiento'
    )

    activo = models.BooleanField(
        default=True,
        verbose_name='Integrante activo'
    )

    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de registro'
    )

    fecha_modificacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Última modificación'
    )

    @property
    def nombre_completo(self):

        return ' '.join(
            parte for parte in [
                self.nombre,
                self.apellido_paterno,
                self.apellido_materno
            ]
            if parte
        )

    @property
    def edad(self):

        from django.utils import timezone

        if not self.fecha_nacimiento:
            return None

        hoy = timezone.localdate()

        return (
            hoy.year
            - self.fecha_nacimiento.year
            - (
                (hoy.month, hoy.day)
                < (
                    self.fecha_nacimiento.month,
                    self.fecha_nacimiento.day
                )
            )
        )

    @property
    def documentacion_completa(self):

        return all([
            self.entrega_ine,
            self.entrega_constancia_vecindad,
            self.entrega_acta_nacimiento
        ])

    def clean(self):

        super().clean()

        from django.utils import timezone

        if (
            self.fecha_nacimiento
            and self.fecha_nacimiento > timezone.localdate()
        ):

            raise ValidationError({
                'fecha_nacimiento':
                    'La fecha de nacimiento no puede ser futura.'
            })

        if self.activo and self.planilla_id:

            existentes = Integrante.objects.filter(
                planilla_id=self.planilla_id,
                tipo=self.tipo,
                cargo=self.cargo,
                activo=True
            )

            if self.pk:
                existentes = existentes.exclude(pk=self.pk)

            if existentes.exists():

                raise ValidationError({
                    'cargo':
                        'Este cargo ya está ocupado por un integrante activo.'
                })

    class Meta:

        db_table = 'integrantes'

        verbose_name = 'Integrante'

        verbose_name_plural = 'Integrantes'

        ordering = ['tipo', 'cargo', 'id']

        constraints = [

            models.UniqueConstraint(
                fields=['planilla', 'tipo', 'cargo'],
                condition=models.Q(activo=True),
                name='integrante_cargo_activo_unico'
            ),

            models.CheckConstraint(
                condition=models.Q(
                    tipo__in=['PROPIETARIO', 'SUPLENTE']
                ),
                name='integrante_tipo_valido'
            ),

            models.CheckConstraint(
                condition=models.Q(
                    cargo__in=[
                        'PRESIDENCIA',
                        'SECRETARIA',
                        'TESORERIA',
                        'VOCAL_1',
                        'VOCAL_2'
                    ]
                ),
                name='integrante_cargo_valido'
            ),

        ]

    def __str__(self):

        return (
            f'{self.nombre_completo} - '
            f'{self.get_cargo_display()} '
            f'({self.get_tipo_display()})'
        )


# ==========================================
# M03 - HISTORIAL DE SUSTITUCIONES
# ==========================================

class SustitucionIntegrante(models.Model):

    planilla = models.ForeignKey(
        Planilla,
        on_delete=models.PROTECT,
        related_name='sustituciones',
        verbose_name='Planilla'
    )

    integrante_anterior = models.ForeignKey(
        Integrante,
        on_delete=models.PROTECT,
        related_name='sustituciones_salida',
        verbose_name='Integrante sustituido'
    )

    integrante_nuevo = models.ForeignKey(
        Integrante,
        on_delete=models.PROTECT,
        related_name='sustituciones_entrada',
        verbose_name='Nuevo integrante'
    )

    motivo = models.TextField(
        verbose_name='Motivo de sustitución'
    )

    referencia_autorizacion = models.CharField(
        max_length=255,
        verbose_name='Referencia de autorización'
    )

    realizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sustituciones_realizadas',
        verbose_name='Usuario responsable'
    )

    fecha_hora = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha y hora de sustitución'
    )

    def clean(self):

        super().clean()

        if not (
            self.planilla_id
            and self.integrante_anterior_id
            and self.integrante_nuevo_id
        ):
            return

        anterior = self.integrante_anterior

        nuevo = self.integrante_nuevo

        if anterior.pk == nuevo.pk:

            raise ValidationError(
                'Los integrantes deben ser diferentes.'
            )

        if (
            anterior.planilla_id != self.planilla_id
            or nuevo.planilla_id != self.planilla_id
        ):

            raise ValidationError(
                'Ambos integrantes deben pertenecer a la misma planilla.'
            )

        if (
            anterior.cargo != nuevo.cargo
            or anterior.tipo != nuevo.tipo
        ):

            raise ValidationError(
                'La sustitución debe conservar el cargo y tipo de integrante.'
            )

    class Meta:

        db_table = 'sustituciones_integrantes'

        verbose_name = 'Sustitución de integrante'

        verbose_name_plural = 'Sustituciones de integrantes'

        ordering = ['-fecha_hora', '-id']

    def __str__(self):

        return (
            f'{self.integrante_anterior.nombre_completo} '
            f'-> {self.integrante_nuevo.nombre_completo}'
        )

# ==========================================
# M04 - AUTOMATIZACIÓN DOCUMENTAL
# ==========================================

class DatosRecepcion(models.Model):
    planilla = models.OneToOneField(Planilla, on_delete=models.PROTECT, related_name='datos_recepcion')
    representante_propietario = models.CharField(max_length=350, blank=True)
    representante_suplente = models.CharField(max_length=350, blank=True)
    correo_notificaciones = models.EmailField(blank=True)
    escrito_integrantes = models.BooleanField(null=True, blank=True)
    escrito_genero = models.BooleanField(null=True, blank=True)
    cantidad_escritos_genero = models.PositiveSmallIntegerField(null=True, blank=True)
    entrega_logotipo = models.BooleanField(null=True, blank=True)
    escrito_notificaciones = models.BooleanField(null=True, blank=True)
    fotografias_integrantes = models.BooleanField(null=True, blank=True)
    solicitud_representantes = models.BooleanField(null=True, blank=True)
    ine_representantes = models.BooleanField(null=True, blank=True)
    declaracion_representantes = models.BooleanField(null=True, blank=True)
    fotografias_representantes = models.BooleanField(null=True, blank=True)
    observaciones_logotipo = models.TextField(blank=True)
    observaciones_fotografias = models.TextField(blank=True)
    observaciones_representantes = models.TextField(blank=True)
    funcionario_registro = models.CharField(max_length=350, blank=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return str(self.planilla)


class DatosEleccion(models.Model):
    colonia = models.ForeignKey(Colonia, on_delete=models.PROTECT)
    proceso_electivo = models.ForeignKey(ProcesoElectivo, on_delete=models.PROTECT)
    fecha_convocatoria = models.DateField(null=True, blank=True)
    registro_inicio = models.DateField(null=True, blank=True)
    registro_fin = models.DateField(null=True, blank=True)
    fecha_planeacion = models.DateField(null=True, blank=True)
    hora_planeacion_inicio = models.TimeField(null=True, blank=True)
    hora_planeacion_fin = models.TimeField(null=True, blank=True)
    lugar_votacion = models.TextField(blank=True)
    boletas = models.PositiveIntegerField(null=True, blank=True)
    fecha_acreditacion = models.DateField(null=True, blank=True)
    funcionario_planeacion = models.CharField(max_length=350, blank=True)
    acuerdos = models.TextField(blank=True)
    hora_jornada_inicio = models.TimeField(null=True, blank=True)
    hora_jornada_fin = models.TimeField(null=True, blank=True)
    fecha_computo = models.DateField(null=True, blank=True)
    hora_computo_inicio = models.TimeField(null=True, blank=True)
    hora_computo_fin = models.TimeField(null=True, blank=True)
    funcionario_computo = models.CharField(max_length=350, blank=True)
    votos_nulos = models.PositiveIntegerField(null=True, blank=True)
    boletas_no_utilizadas = models.PositiveIntegerField(null=True, blank=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['colonia', 'proceso_electivo'], name='m04_eleccion_colonia_proceso_unica')]

    @property
    def votos_validos(self):
        return sum(self.resultados.values_list('votos', flat=True))

    @property
    def votos_totales(self):
        return None if self.votos_nulos is None else self.votos_validos + self.votos_nulos

    def clean(self):
        super().clean()
        for inicio, fin in [('registro_inicio', 'registro_fin'), ('hora_planeacion_inicio', 'hora_planeacion_fin'), ('hora_jornada_inicio', 'hora_jornada_fin'), ('hora_computo_inicio', 'hora_computo_fin')]:
            a, b = getattr(self, inicio), getattr(self, fin)
            if a is not None and b is not None and b < a:
                raise ValidationError({fin: 'El fin no puede ser anterior al inicio.'})
        if self.boletas is not None and self.boletas_no_utilizadas is not None and self.boletas_no_utilizadas > self.boletas:
            raise ValidationError({'boletas_no_utilizadas': 'No puede superar las boletas disponibles.'})

    def __str__(self):
        return f'{self.colonia} - {self.proceso_electivo}'


class ResolucionPlanilla(models.Model):
    planilla = models.OneToOneField(Planilla, on_delete=models.PROTECT, related_name='resolucion_registro')
    fecha_dictamen = models.DateField(null=True, blank=True)
    procedente = models.BooleanField(null=True, blank=True)
    fundamento_resolucion = models.TextField(blank=True)
    director = models.CharField(max_length=350, blank=True)
    fecha_constancia = models.DateField(null=True, blank=True)
    subsecretario = models.CharField(max_length=350, blank=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        if self.fecha_constancia and (not self.fecha_dictamen or self.fecha_constancia < self.fecha_dictamen):
            raise ValidationError({'fecha_constancia': 'Debe existir un dictamen de fecha anterior o igual.'})

    def __str__(self):
        return str(self.planilla)


class ResultadoPlanilla(models.Model):
    eleccion = models.ForeignKey(DatosEleccion, on_delete=models.PROTECT, related_name='resultados')
    planilla = models.ForeignKey(Planilla, on_delete=models.PROTECT, related_name='resultados_electorales')
    votos = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['eleccion', 'planilla'], name='m04_resultado_planilla_unico')]

    def clean(self):
        super().clean()
        if self.eleccion_id and self.planilla_id:
            expediente = self.planilla.expediente
            if (expediente.colonia_id != self.eleccion.colonia_id or expediente.proceso_electivo_id != self.eleccion.proceso_electivo_id):
                raise ValidationError({'planilla': 'La planilla no pertenece a esta elección.'})

    def __str__(self):
        return f'{self.planilla}: {self.votos}'


class ResolucionEleccion(models.Model):
    eleccion = models.OneToOneField(DatosEleccion, on_delete=models.PROTECT, related_name='resolucion')
    planilla_reconocida = models.ForeignKey(Planilla, on_delete=models.PROTECT, null=True, blank=True)
    valida = models.BooleanField(null=True, blank=True)
    inconformidades = models.TextField(blank=True)
    fundamento_resolucion = models.TextField(blank=True)
    fecha_dictamen = models.DateField(null=True, blank=True)
    hora_dictamen = models.TimeField(null=True, blank=True)
    vigencia_inicio = models.DateField(null=True, blank=True)
    vigencia_fin = models.DateField(null=True, blank=True)
    director = models.CharField(max_length=350, blank=True)
    fecha_mayoria = models.DateField(null=True, blank=True)
    secretario = models.CharField(max_length=350, blank=True)
    subsecretario = models.CharField(max_length=350, blank=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        if self.eleccion_id and self.planilla_reconocida_id:
            expediente = self.planilla_reconocida.expediente
            if expediente.colonia_id != self.eleccion.colonia_id or expediente.proceso_electivo_id != self.eleccion.proceso_electivo_id:
                raise ValidationError({'planilla_reconocida': 'La planilla no pertenece a esta elección.'})
        if self.vigencia_inicio and self.vigencia_fin and self.vigencia_fin < self.vigencia_inicio:
            raise ValidationError({'vigencia_fin': 'La vigencia final no puede ser anterior a la inicial.'})
        if self.fecha_mayoria and (not self.fecha_dictamen or self.fecha_mayoria < self.fecha_dictamen):
            raise ValidationError({'fecha_mayoria': 'Debe existir un dictamen de fecha anterior o igual.'})

    def __str__(self):
        return str(self.eleccion)


class DocumentoGenerado(models.Model):
    class Tipo(models.TextChoices):
        RECEPCION = 'RECEPCION', 'Acta de recepción'
        PROCEDENCIA = 'PROCEDENCIA', 'Dictamen de procedencia'
        CONSTANCIA = 'CONSTANCIA', 'Constancia de procedencia'
        PLANEACION = 'PLANEACION', 'Convenio de mesa de planeación'
        COMPUTO = 'COMPUTO', 'Acta de cómputo final'
        VALIDEZ = 'VALIDEZ', 'Dictamen de validez'
        MAYORIA = 'MAYORIA', 'Constancia de mayoría'

    expediente = models.ForeignKey(Expediente, on_delete=models.PROTECT, related_name='documentos_generados')
    planilla = models.ForeignKey(Planilla, on_delete=models.PROTECT, null=True, blank=True, related_name='documentos_generados')
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    version = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    nombre_archivo = models.CharField(max_length=255)
    contenido = models.BinaryField(editable=False)
    datos_generacion = models.JSONField(default=dict, editable=False)
    generado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='documentos_generados')
    nombre_usuario = models.CharField(max_length=150)
    fecha_generacion = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-fecha_generacion', '-id']
        constraints = [
            models.UniqueConstraint(fields=['expediente', 'planilla', 'tipo', 'version'], condition=models.Q(planilla__isnull=False), name='m04_version_documento_planilla_unica'),
            models.UniqueConstraint(fields=['expediente', 'tipo', 'version'], condition=models.Q(planilla__isnull=True), name='m04_version_documento_expediente_unica'),
            models.CheckConstraint(condition=models.Q(version__gte=1), name='m04_version_positiva'),
        ]

    def clean(self):
        super().clean()
        if self.planilla_id and self.expediente_id and self.planilla.expediente_id != self.expediente_id:
            raise ValidationError({'planilla': 'La planilla no pertenece al expediente.'})

    def __str__(self):
        return f'{self.get_tipo_display()} - {self.expediente} - v{self.version}'


# ==========================================
# M06 - IMPORTACIONES Y RESPALDOS
# ==========================================

class ImportacionHistorica(models.Model):
    class Estado(models.TextChoices):
        PROCESANDO = 'PROCESANDO', 'Procesando'
        COMPLETADA = 'COMPLETADA', 'Completada'
        FALLIDA = 'FALLIDA', 'Fallida'

    nombre_archivo = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64, db_index=True)
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='importaciones_historicas')
    nombre_usuario = models.CharField(max_length=150)
    fecha_inicio = models.DateTimeField(auto_now_add=True)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PROCESANDO)
    total_registros = models.PositiveIntegerField(default=0)
    registros_importados = models.PositiveIntegerField(default=0)
    registros_duplicados = models.PositiveIntegerField(default=0)
    registros_rechazados = models.PositiveIntegerField(default=0)
    mensaje = models.TextField(blank=True)

    class Meta:
        db_table = 'importaciones_historicas'
        ordering = ['-fecha_inicio', '-id']
        verbose_name = 'Importación histórica'
        verbose_name_plural = 'Importaciones históricas'
        constraints = [models.CheckConstraint(
            condition=models.Q(total_registros=models.F('registros_importados') + models.F('registros_duplicados') + models.F('registros_rechazados')),
            name='m06_totales_importacion_coherentes')]

    def __str__(self):
        return f'{self.nombre_archivo} - {self.get_estado_display()}'


class DetalleImportacion(models.Model):
    class Estado(models.TextChoices):
        IMPORTADO = 'IMPORTADO', 'Importado'
        DUPLICADO = 'DUPLICADO', 'Duplicado'
        RECHAZADO = 'RECHAZADO', 'Rechazado'

    importacion = models.ForeignKey(ImportacionHistorica, on_delete=models.PROTECT, related_name='detalles')
    numero_fila = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    estado = models.CharField(max_length=20, choices=Estado.choices)
    referencia = models.CharField(max_length=255, blank=True)
    mensaje = models.TextField(blank=True)
    expediente = models.ForeignKey(Expediente, on_delete=models.PROTECT, null=True, blank=True, related_name='detalles_importacion')

    class Meta:
        db_table = 'detalles_importacion'
        ordering = ['numero_fila', 'id']
        verbose_name = 'Detalle de importación'
        verbose_name_plural = 'Detalles de importación'
        constraints = [models.UniqueConstraint(fields=['importacion', 'numero_fila'], name='m06_fila_importacion_unica')]

    def __str__(self):
        return f'Fila {self.numero_fila} - {self.get_estado_display()}'


class RespaldoBaseDatos(models.Model):
    class Tipo(models.TextChoices):
        MANUAL = 'MANUAL', 'Manual'
        MENSUAL = 'MENSUAL', 'Mensual automático'
        PREVIO_RESTAURACION = 'PREVIO_RESTAURACION', 'Previo a restauración'

    class Estado(models.TextChoices):
        PROCESANDO = 'PROCESANDO', 'Procesando'
        COMPLETADO = 'COMPLETADO', 'Completado'
        FALLIDO = 'FALLIDO', 'Fallido'

    tipo = models.CharField(max_length=25, choices=Tipo.choices)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PROCESANDO)
    nombre_archivo = models.CharField(max_length=255, unique=True)
    nombre_base_datos = models.CharField(max_length=255)
    tamano_bytes = models.PositiveBigIntegerField(default=0)
    sha256 = models.CharField(max_length=64, blank=True)
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='respaldos_realizados')
    nombre_usuario = models.CharField(max_length=150)
    fecha_inicio = models.DateTimeField(auto_now_add=True, db_index=True)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    periodo_mensual = models.DateField(null=True, blank=True)
    mensaje = models.TextField(blank=True)

    class Meta:
        db_table = 'respaldos_base_datos'
        ordering = ['-fecha_inicio', '-id']
        verbose_name = 'Respaldo de base de datos'
        verbose_name_plural = 'Respaldos de base de datos'
        constraints = [models.UniqueConstraint(
            fields=['periodo_mensual'],
            condition=models.Q(tipo='MENSUAL', estado__in=['PROCESANDO', 'COMPLETADO'], periodo_mensual__isnull=False),
            name='m06_respaldo_mensual_unico')]

    def __str__(self):
        return f'{self.nombre_archivo} - {self.get_estado_display()}'
