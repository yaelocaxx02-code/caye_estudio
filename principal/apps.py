
from django.apps import AppConfig


class PrincipalConfig(AppConfig):
    name = 'principal'

    def ready(self):
        from . import signals
