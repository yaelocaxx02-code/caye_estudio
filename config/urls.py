from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views

from principal.views import (
    bienvenida,
    panel,
    administracion,
    usuarios,
    nuevo_usuario,
    editar_usuario,
    cambiar_estado_usuario,
    restablecer_password,
    bitacora,
    colonias,
    nueva_colonia,
    editar_colonia,
    procesos_electivos,
    nuevo_proceso_electivo,
    editar_proceso_electivo,
    expedientes,
    nuevo_expediente,
    detalle_expediente,
    editar_expediente,
    cambiar_etapa_expediente,
    eliminar_expediente,
    planillas,
    nueva_planilla,
    detalle_planilla,
    editar_planilla,
    nuevo_integrante,
    editar_integrante,
    sustituir_integrante,
    documentos,
    documentos_expediente,
    captura_documental,
    descargar_documento,
    consultas,
    importaciones,
    ejecutar_importacion,
    detalle_importacion,
    plantilla_importacion,
    respaldos,
    restaurar_respaldo,
)


urlpatterns = [

    path('admin/', admin.site.urls),

    path('', bienvenida, name='bienvenida'),

    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='principal/login.html'
    ), name='login'),

    path('accounts/logout/', auth_views.LogoutView.as_view(
        next_page='/'
    ), name='logout'),

    path('panel/', panel, name='panel'),


    # ==========================================
    # M01 - GESTIÓN DE USUARIOS
    # ==========================================

    path(
        'administracion/',
        administracion,
        name='administracion'
    ),

    path(
        'administracion/usuarios/',
        usuarios,
        name='usuarios'
    ),

    path(
        'administracion/usuarios/nuevo/',
        nuevo_usuario,
        name='nuevo_usuario'
    ),

    path(
        'administracion/usuarios/<int:usuario_id>/editar/',
        editar_usuario,
        name='editar_usuario'
    ),

    path(
        'administracion/usuarios/<int:usuario_id>/estado/',
        cambiar_estado_usuario,
        name='cambiar_estado_usuario'
    ),

    path(
        'administracion/usuarios/<int:usuario_id>/password/',
        restablecer_password,
        name='restablecer_password'
    ),

    path(
        'administracion/bitacora/',
        bitacora,
        name='bitacora'
    ),


    # ==========================================
    # M02 - CATÁLOGO DE COLONIAS
    # ==========================================

    path(
        'administracion/colonias/',
        colonias,
        name='colonias'
    ),

    path(
        'administracion/colonias/nueva/',
        nueva_colonia,
        name='nueva_colonia'
    ),

    path(
        'administracion/colonias/<int:colonia_id>/editar/',
        editar_colonia,
        name='editar_colonia'
    ),


    # ==========================================
    # M02 - PROCESOS ELECTIVOS
    # ==========================================

    path(
        'administracion/procesos-electivos/',
        procesos_electivos,
        name='procesos_electivos'
    ),

    path(
        'administracion/procesos-electivos/nuevo/',
        nuevo_proceso_electivo,
        name='nuevo_proceso_electivo'
    ),

    path(
        'administracion/procesos-electivos/<int:proceso_id>/editar/',
        editar_proceso_electivo,
        name='editar_proceso_electivo'
    ),


    # ==========================================
    # M02 - GESTIÓN DE EXPEDIENTES
    # ==========================================

    path(
        'expedientes/',
        expedientes,
        name='expedientes'
    ),

    path(
        'expedientes/nuevo/',
        nuevo_expediente,
        name='nuevo_expediente'
    ),

    path(
        'expedientes/<int:expediente_id>/',
        detalle_expediente,
        name='detalle_expediente'
    ),

    path(
        'expedientes/<int:expediente_id>/editar/',
        editar_expediente,
        name='editar_expediente'
    ),

    path(
        'expedientes/<int:expediente_id>/etapa/',
        cambiar_etapa_expediente,
        name='cambiar_etapa_expediente'
    ),

    path(
        'expedientes/<int:expediente_id>/eliminar/',
        eliminar_expediente,
        name='eliminar_expediente'
    ),


    # ==========================================
    # M03 - GESTIÓN DE PLANILLAS
    # ==========================================

    path(
        'planillas/',
        planillas,
        name='planillas'
    ),

    path(
        'planillas/nueva/',
        nueva_planilla,
        name='nueva_planilla'
    ),

    path(
        'expedientes/<int:expediente_id>/planillas/nueva/',
        nueva_planilla,
        name='nueva_planilla_expediente'
    ),

    path(
        'planillas/<int:planilla_id>/',
        detalle_planilla,
        name='detalle_planilla'
    ),

    path(
        'planillas/<int:planilla_id>/editar/',
        editar_planilla,
        name='editar_planilla'
    ),


    # ==========================================
    # M03 - GESTIÓN DE INTEGRANTES
    # ==========================================

    path(
        'planillas/<int:planilla_id>/integrantes/nuevo/',
        nuevo_integrante,
        name='nuevo_integrante'
    ),

    path(
        'integrantes/<int:integrante_id>/editar/',
        editar_integrante,
        name='editar_integrante'
    ),

    path(
        'integrantes/<int:integrante_id>/sustituir/',
        sustituir_integrante,
        name='sustituir_integrante'
    ),


    # ==========================================
    # M04 - AUTOMATIZACIÓN DOCUMENTAL
    # ==========================================

    path(
        'documentos/',
        documentos,
        name='documentos'
    ),

    path(
        'documentos/expediente/<int:expediente_id>/',
        documentos_expediente,
        name='documentos_expediente'
    ),

    path(
        'documentos/expediente/<int:expediente_id>/captura/<str:seccion>/',
        captura_documental,
        name='captura_documental'
    ),

    path(
        'documentos/expediente/<int:expediente_id>/captura/<str:seccion>/planilla/<int:planilla_id>/',
        captura_documental,
        name='captura_documental_planilla'
    ),

    path(
        'documentos/expediente/<int:expediente_id>/captura/<str:seccion>/resultado/<int:resultado_id>/',
        captura_documental,
        name='captura_documental_resultado'
    ),

    path(
        'documentos/<int:documento_id>/descargar/',
        descargar_documento,
        name='descargar_documento'
    ),


    # ==========================================
    # M05 - CONSULTAS Y FILTROS
    # ==========================================

    path(
        'consultas/',
        consultas,
        name='consultas'
    ),


    # ==========================================
    # M06 - IMPORTACIONES HISTÓRICAS
    # ==========================================

    path(
        'administracion/importaciones/',
        importaciones,
        name='importaciones'
    ),

    path(
        'administracion/importaciones/confirmar/',
        ejecutar_importacion,
        name='ejecutar_importacion'
    ),

    path(
        'administracion/importaciones/plantilla/',
        plantilla_importacion,
        name='plantilla_importacion'
    ),

    path(
        'administracion/importaciones/<int:importacion_id>/',
        detalle_importacion,
        name='detalle_importacion'
    ),


    # ==========================================
    # M06 - RESPALDOS Y RESTAURACIÓN
    # ==========================================

    path(
        'administracion/respaldos/',
        respaldos,
        name='respaldos'
    ),

    path(
        'administracion/respaldos/<int:respaldo_id>/restaurar/',
        restaurar_respaldo,
        name='restaurar_respaldo'
    ),

]