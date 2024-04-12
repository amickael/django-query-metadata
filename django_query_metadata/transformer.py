import inspect
import os
import socket
import zlib
from functools import lru_cache
from types import FrameType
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
        debug: bool = False,
        debug_sample_rate: float = 0,
        trace_sample_rate: float = 1,
        trace_max_depth: int = 20,
        exclude_external_deps: bool = True,
        excluded_checksums: Optional[list[int]] = None,
    ):
        self.metadata_prefix = metadata_prefix
        self.metadata_suffix = metadata_suffix
        self.extra_info = extra_info or {}
        self.debug = debug
        self.debug_sample_rate = debug_sample_rate
        self.trace_sample_rate = trace_sample_rate
        self.trace_max_depth = trace_max_depth
        self.exclude_external_deps = exclude_external_deps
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

    def is_caller_origin(self, frame: FrameType) -> bool:
        if not frame.f_back:
            return False
        if _DJANGO_MODELS_PATH in frame.f_back.f_code.co_filename:
            return False
        if _DJANGO_MODELS_PATH not in frame.f_code.co_filename:
            return False
        if (
            self.exclude_external_deps
            and _SITE_PACKAGES_PATH in frame.f_back.f_code.co_filename
        ):
            return False
        return True

    def parse_trace(self) -> Optional[TraceInfo]:
        if not sample(self.trace_sample_rate):
            return None

        caller = None
        _frame = inspect.currentframe()
        _depth = 0
        while _frame:
            if _depth > self.trace_max_depth:
                break
            if self.is_caller_origin(_frame):
                caller = _frame.f_back
                break
            _frame = _frame.f_back
            _depth += 1

        if not caller:
            return None

        return {
            "FileName": caller.f_code.co_filename,
            "LineNo": caller.f_code.co_firstlineno,
            "Function": caller.f_code.co_name,
        }

    def format(self, trace_info: TraceInfo) -> str:
        metadata = {
            "Hostname": self.get_hostname(),
            **trace_info,
            **self.extra_info,
        }
        comments = []
        for key, val in metadata.items():
            comments.append(f"{key}='{val}'")

        prefix = "/*"
        if isinstance(self.metadata_prefix, str):
            prefix += self.metadata_prefix

        suffix = "*/"
        if isinstance(self.metadata_suffix, str):
            suffix = self.metadata_suffix + suffix

        return "\n".join([prefix, *comments, suffix])

    def call(self, execute, sql, params, many, context):
        trace_info = {}
        if sample(self.trace_sample_rate):
            # noinspection PyBroadException
            try:
                trace_info = self.parse_trace() or {}
            except Exception:
                if self.debug:
                    logger.exception("Encountered an error parsing code trace")

        # noinspection PyBroadException
        try:
            comment = self.format(trace_info)
        except Exception:
            comment = None
            if self.debug:
                logger.exception("Encountered an error formatting SQL metadata comment")
        if comment:
            sql = "\n".join([comment, sql])
        if self.debug and sample(self.debug_sample_rate):
            logger.debug(sql)
        return execute(sql, params, many, context)

    def __call__(self, execute, sql, params, many, context):
        if (
            self.excluded_checksums
            and self.get_checksum(sql) in self.excluded_checksums
        ):
            return execute(sql, params, many, context)

        # noinspection PyBroadException
        try:
            return self.call(execute, sql, params, many, context)
        except Exception:
            logger.exception("Encountered an error during query metadata injection")
            return execute(sql, params, many, context)
