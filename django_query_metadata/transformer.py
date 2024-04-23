import inspect
import os
import socket
import zlib
from functools import lru_cache
from string import Template
from types import FrameType
from typing import Optional

from django_query_metadata.utils import get_logger, sample

_DJANGO_MODELS_PATH = "/django/db/models/"
_SITE_PACKAGES_PATH = "/site-packages/"
logger = get_logger()


# https://docs.djangoproject.com/en/dev/topics/db/instrumentation/
class QueryTransformer:
    def __init__(
        self,
        metadata_prefix: str = "",
        metadata_suffix: str = "",
        metadata_template: str = "$key='$value'",
        prepend_metadata: bool = False,
        metadata_template_overrides: Optional[dict[str, str]] = None,
        extra_info: Optional[dict] = None,
        debug_sample_rate: float = 0,
        trace_sample_rate: float = 1,
        trace_max_depth: int = 20,
        excluded_checksums: Optional[list[int]] = None,
        included_aliases: Optional[list[str]] = None,
        excluded_aliases: Optional[list[str]] = None,
    ):
        self.metadata_prefix = metadata_prefix
        self.metadata_suffix = metadata_suffix
        self.metadata_template = metadata_template  # type: ignore[assignment]
        self.metadata_template_overrides = metadata_template_overrides  # type: ignore[assignment]
        self.prepend_metadata = prepend_metadata
        self.extra_info = extra_info
        self.debug_sample_rate = debug_sample_rate
        self.trace_sample_rate = trace_sample_rate
        self.trace_max_depth = trace_max_depth
        self.excluded_checksums = excluded_checksums  # type: ignore[assignment]
        self.included_aliases = included_aliases  # type: ignore[assignment]
        self.excluded_aliases = excluded_aliases  # type: ignore[assignment]

    @property
    def metadata_template(self) -> Template:
        return self._metadata_template

    @metadata_template.setter
    def metadata_template(self, value: str):
        self._metadata_template = Template(value)

    @property
    def metadata_template_overrides(self) -> dict[str, Template]:
        return self._metadata_template_overrides

    @metadata_template_overrides.setter
    def metadata_template_overrides(self, value: dict):
        self._metadata_template_overrides = (
            {k: Template(v) for k, v in value.items()} if value else {}
        )

    @property
    def included_aliases(self) -> set:
        return self._included_aliases

    @included_aliases.setter
    def included_aliases(self, value):
        self._included_aliases = set(value or [])

    @property
    def excluded_aliases(self) -> set:
        return self._excluded_aliases

    @excluded_aliases.setter
    def excluded_aliases(self, value):
        self._excluded_aliases = set(value or [])

    @property
    def excluded_checksums(self) -> set:
        return self._excluded_checksums

    @excluded_checksums.setter
    def excluded_checksums(self, value):
        self._excluded_checksums = set(value or [])

    @staticmethod
    def get_hostname() -> str:
        if hostname := os.getenv("HOSTNAME"):
            return hostname
        return socket.gethostname()

    @staticmethod
    @lru_cache(maxsize=128)
    def get_checksum(value: str) -> int:
        return zlib.adler32(value.encode())

    def is_excluded(self, sql: str, alias: Optional[str] = None) -> bool:
        if alias:
            if self.included_aliases and alias not in self.included_aliases:
                return True
            if self.excluded_aliases and alias in self.excluded_aliases:
                return True
        return self.get_checksum(sql) in self.excluded_checksums

    def get_caller_frame(self) -> Optional[FrameType]:
        if not (_frame := inspect.currentframe()):
            return None

        caller = None
        _mark = False
        _depth = 0
        while _depth < self.trace_max_depth:
            if not (_frame := _frame.f_back):
                break
            _depth += 1
            if not _mark:
                if _DJANGO_MODELS_PATH in _frame.f_code.co_filename:
                    _mark = True
                continue
            if _DJANGO_MODELS_PATH in _frame.f_code.co_filename:
                continue
            if _SITE_PACKAGES_PATH in _frame.f_code.co_filename:
                continue
            caller = _frame
            break

        return caller

    @staticmethod
    @lru_cache(maxsize=128)
    def sanitize(text: str) -> str:
        _text = text
        for _s in ["/*", "*/"]:
            _text = _text.replace(_s, "")
        return _text

    def format(self, **meta) -> str:
        labels = []
        for key, value in meta.items():
            template = self.metadata_template_overrides.get(key, self.metadata_template)
            labels.append(template.safe_substitute(key=key, value=value))

        sanitized = self.sanitize(
            "\n".join([self.metadata_prefix, "\n".join(labels), self.metadata_suffix])
        )

        return "/*" + sanitized + "*/"

    def get_default_meta(self, caller: Optional[FrameType]) -> dict:
        if caller:
            trace_info = {
                "FileLoc": f"{caller.f_code.co_filename}:{caller.f_lineno}",
                "Function": caller.f_code.co_name,
            }
        else:
            trace_info = {}
        return {
            "Hostname": self.get_hostname(),
            **trace_info,
            **(self.extra_info or {}),
        }

    def generate_comment(self, caller: Optional[FrameType]) -> str:
        """
        This method can be overridden to add custom runtime values
        like telemetry information (i.e. ddtrace/opentelemetry)
        """
        return self.format(**self.get_default_meta(caller))

    def __call__(self, execute, sql, params, many, context):
        try:
            alias = context["connection"].alias
        except (KeyError, TypeError, AttributeError):
            alias = None
        if self.is_excluded(sql, alias):
            return execute(sql, params, many, context)

        caller = None
        if sample(self.trace_sample_rate):
            try:
                caller = self.get_caller_frame()
            except Exception:
                logger.exception("Encountered an error parsing code trace")

        try:
            comment = self.generate_comment(caller)
        except Exception:
            comment = None
            logger.exception("Encountered an error formatting SQL metadata comment")
        finally:
            del caller  # See: https://docs.python.org/3/library/inspect.html#inspect.Traceback.positions
        if comment:
            sql = "\n".join([comment, sql] if self.prepend_metadata else [sql, comment])
        if sample(self.debug_sample_rate):
            logger.debug(sql)
        return execute(sql, params, many, context)
