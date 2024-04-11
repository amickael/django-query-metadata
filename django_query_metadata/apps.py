import importlib

from django.apps import AppConfig
from django.core.signals import setting_changed
from django.db.backends.signals import connection_created
from django.utils.translation import gettext_lazy as _


class DjangoTransformQuery(AppConfig):
    name = "django_query_metadata"
    verbose_name = _("Django Query Metadata")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.transformer = None
        self.settings = None

    def mount_transformer(self, connection, **kwargs):
        if self.transformer not in connection.execute_wrappers:
            connection.execute_wrappers.insert(0, self.transformer)

    def configure_transformer(self):
        self.transformer.metadata_prefix = self.settings.QUERY_METADATA_PREFIX
        self.transformer.metadata_suffix = self.settings.QUERY_METADATA_SUFFIX
        self.transformer.extra_info = self.settings.QUERY_METADATA_EXTRA
        self.transformer.debug = self.settings.QUERY_METADATA_DEBUG
        self.transformer.debug_sample_rate = (
            self.settings.QUERY_METADATA_DEBUG_SAMPLE_RATE
        )

    def toggle_transform(self):
        self.configure_transformer()
        if self.settings.QUERY_METADATA_ENABLED:
            connection_created.connect(self.mount_transformer)
        else:
            connection_created.disconnect(self.mount_transformer)

    def reload_settings(self, **kwargs):
        setting_action_map = {
            "QUERY_METADATA_ENABLED": self.toggle_transform,
            "QUERY_METADATA_PREFIX": self.configure_transformer,
            "QUERY_METADATA_SUFFIX": self.configure_transformer,
            "QUERY_METADATA_EXTRA": self.configure_transformer,
            "QUERY_METADATA_DEBUG": self.configure_transformer,
            "QUERY_METADATA_DEBUG_SAMPLE_RATE": self.configure_transformer,
        }
        if (action := setting_action_map.get(kwargs["setting"])) is None:
            return
        importlib.reload(self.settings)
        action()

    def ready(self):
        from django_query_metadata import settings as app_settings
        from django_query_metadata.transformer import QueryTransformer

        self.settings = app_settings
        self.transformer = QueryTransformer()
        self.toggle_transform()
        setting_changed.connect(self.reload_settings)
