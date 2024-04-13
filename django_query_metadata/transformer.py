import inspect
import os
import socket
import zlib
from functools import lru_cache
from typing import Optional, TypedDict

from django_query_metadata.utils import get_logger, sample

_DJANGO_MODELS_PATH = "/django/db/models/"
_SITE_PACKAGES_PATH = "/site-packages/"
logger = get_logger()


class TraceInfo(TypedDict):
    FileName: str
    LineNo: int
    Function: str


# https://docs.djangoproject.com/en/dev/topics/db/instrumentation/
class QueryTransformer:
    def __init__(
        self,
        metadata_prefix: Optional[str] = None,
        metadata_suffix: Optional[str] = None,
        extra_info: Optional[dict] = None,
        debug_sample_rate: float = 0,
        trace_sample_rate: float = 1,
        trace_max_depth: int = 20,
        excluded_checksums: Optional[list[int]] = None,
    ):
        self.metadata_prefix = metadata_prefix
        self.metadata_suffix = metadata_suffix
        self.extra_info = extra_info
        self.debug_sample_rate = debug_sample_rate
        self.trace_sample_rate = trace_sample_rate
        self.trace_max_depth = trace_max_depth
        self.excluded_checksums = (
            set(excluded_checksums) if excluded_checksums else None
        )

    @staticmethod
    def get_hostname() -> str:
        if hostname := os.getenv("HOSTNAME"):
            return hostname
        return socket.gethostname()

    @staticmethod
    @lru_cache(maxsize=128)
    def get_checksum(value: str) -> int:
        return zlib.adler32(value.encode())

    def is_excluded(self, sql: str) -> bool:
        if not self.excluded_checksums:
            return False
        if not isinstance(self.excluded_checksums, set):
            self.excluded_checksums = set(self.excluded_checksums)
        return self.get_checksum(sql) in self.excluded_checksums

    def parse_trace(self) -> Optional[TraceInfo]:
        caller = None
        _mark = False
        _depth = 0
        _frame = inspect.currentframe()
        while _frame and _frame.f_back:
            if _depth > self.trace_max_depth:
                break
            _frame = _frame.f_back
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

        if not caller:
            return None

        return {
            "FileName": caller.f_code.co_filename,
            "LineNo": caller.f_code.co_firstlineno,
            "Function": caller.f_code.co_name,
        }

    def format(self, **meta) -> str:
        _body = "\n".join([f"{key}='{val}'" for key, val in meta.items()])
        _prefix = self.metadata_prefix or ""
        _suffix = self.metadata_suffix or ""
        for _s in ["/*", "*/"]:
            _body = _body.replace(_s, "")
            _prefix = _prefix.replace(_s, "")
            _suffix = _suffix.replace(_s, "")
        return "\n".join([f"/*{_prefix}", _body, f"{_suffix}*/"])

    def get_default_meta(self, trace_info: Optional[TraceInfo]) -> dict:
        return {
            "Hostname": self.get_hostname(),
            **(trace_info or {}),
            **(self.extra_info or {}),
        }

    def generate_comment(self, trace_info: Optional[TraceInfo]) -> str:
        """
        This method can be overridden to add custom runtime values
        like telemetry information (i.e. ddtrace/opentelemetry)
        """
        return self.format(**self.get_default_meta(trace_info))

    def __call__(self, execute, sql, params, many, context):
        if self.is_excluded(sql):
            return execute(sql, params, many, context)

        trace_info = None
        if sample(self.trace_sample_rate):
            try:
                trace_info = self.parse_trace()
            except Exception:
                logger.exception("Encountered an error parsing code trace")

        try:
            comment = self.generate_comment(trace_info)
        except Exception:
            comment = None
            logger.exception("Encountered an error formatting SQL metadata comment")
        if comment:
            sql = "\n".join([comment, sql])
        if sample(self.debug_sample_rate):
            logger.debug(sql)
        return execute(sql, params, many, context)
