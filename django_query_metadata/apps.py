import importlib
import typing

from django.apps import AppConfig
from django.core.signals import setting_changed
from django.db.backends.signals import connection_created
from django.utils.module_loading import import_string
from django.utils.translation import gettext_lazy as _

if typing.TYPE_CHECKING:
    from django_query_metadata.transformer import QueryTransformer


class DjangoTransformQuery(AppConfig):
    name = "django_query_metadata"
    verbose_name = _("Django Query Metadata")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.transformer: typing.Optional["QueryTransformer"] = None
        self.settings = None

    def mount_transformer(self, connection, **kwargs):
        if self.transformer not in connection.execute_wrappers:
            connection.execute_wrappers.insert(0, self.transformer)

    def init_transformer(self):
        from django_query_metadata.transformer import QueryTransformer

        transformer_cls = None
        if self.settings.QUERY_METADATA_TRANSFORMER:
            _transformer_cls = import_string(self.settings.QUERY_METADATA_TRANSFORMER)
            if issubclass(_transformer_cls, QueryTransformer):
                transformer_cls = _transformer_cls

        if transformer_cls is None:
            transformer_cls = QueryTransformer

        self.transformer = transformer_cls()

    def config_transformer(self):
        if not self.transformer:
            return

        # Formatting
        self.transformer.metadata_prefix = self.settings.QUERY_METADATA_PREFIX
        self.transformer.metadata_suffix = self.settings.QUERY_METADATA_SUFFIX
        self.transformer.metadata_template = self.settings.QUERY_METADATA_TEMPLATE
        self.transformer.metadata_template_overrides = (
            self.settings.QUERY_METADATA_TEMPLATE_OVERRIDES
        )
        self.transformer.prepend_metadata = self.settings.QUERY_METADATA_PREPEND

        # Alias include/exclude
        self.transformer.included_aliases = (
            self.settings.QUERY_METADATA_INCLUDED_ALIASES
        )
        self.transformer.excluded_aliases = (
            self.settings.QUERY_METADATA_EXCLUDED_ALIASES
        )

        # Extra options
        self.transformer.excluded_checksums = (
            self.settings.QUERY_METADATA_EXCLUDED_CHECKSUMS
        )
        self.transformer.extra_info = self.settings.QUERY_METADATA_EXTRA

        # Code tracing
        self.transformer.trace_sample_rate = (
            self.settings.QUERY_METADATA_TRACE_SAMPLE_RATE
        )
        self.transformer.trace_max_depth = self.settings.QUERY_METADATA_TRACE_MAX_DEPTH

        # Debug
        self.transformer.debug_sample_rate = (
            self.settings.QUERY_METADATA_DEBUG_SAMPLE_RATE
        )

    def init(self, init_transformer: bool = True):
        if not self.settings.QUERY_METADATA_ENABLED:
            connection_created.disconnect(self.mount_transformer)
            return

        if init_transformer:
            self.init_transformer()
        self.config_transformer()
        connection_created.connect(self.mount_transformer)

    def reload_settings(self, **kwargs):
        if not (setting := kwargs["setting"]).startswith("QUERY_METADATA_"):
            return
        importlib.reload(self.settings)
        self.init(init_transformer=(setting == "QUERY_METADATA_TRANSFORMER"))

    def ready(self):
        from django_query_metadata import settings as app_settings

        self.settings = app_settings
        self.init()
        setting_changed.connect(self.reload_settings)
