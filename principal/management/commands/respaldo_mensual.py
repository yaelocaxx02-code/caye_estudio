from django.core.management.base import BaseCommand, CommandError

from principal.models import RespaldoBaseDatos
from principal.servicios.respaldos import generar_respaldo


class Command(BaseCommand):

    help = 'Genera el respaldo mensual de PostgreSQL.'

    def handle(self, *args, **options):

        try:
            respaldo = generar_respaldo(
                usuario=None,
                tipo=RespaldoBaseDatos.Tipo.MENSUAL,
                automatico=True,
            )

        except Exception as error:
            raise CommandError(
                'No fue posible completar el respaldo mensual.'
            ) from error

        if respaldo is None:
            self.stdout.write(
                'No se generó un nuevo respaldo.'
            )
            return

        if respaldo.estado != RespaldoBaseDatos.Estado.COMPLETADO:
            raise CommandError(
                'El respaldo no se completó correctamente.'
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Respaldo disponible: {respaldo.nombre_archivo}'
            )
        )