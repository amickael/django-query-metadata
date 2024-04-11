import inspect
import os
import socket
import time
from typing import Optional, TypedDict

from django_query_metadata.utils import get_logger, sample

_DJANGO_MODELS_PATH = "/django/db/models/"
logger = get_logger()


class TraceInfo(TypedDict):
    filename: str
    line_no: int
    function: str


# https://docs.djangoproject.com/en/dev/topics/db/instrumentation/
class QueryTransformer:
    def __init__(
        self,
        metadata_prefix: Optional[str] = None,
        metadata_suffix: Optional[str] = None,
        extra_info: Optional[dict] = None,
        debug: bool = False,
        debug_sample_rate: float = 0,
        trace_sample_rate: float = 0.1,
        trace_max_depth: int = 20,
    ):
        self.metadata_prefix = metadata_prefix
        self.metadata_suffix = metadata_suffix
        self.extra_info = extra_info or {}
        self.debug = debug
        self.debug_sample_rate = debug_sample_rate
        self.trace_sample_rate = trace_sample_rate
        self.trace_max_depth = trace_max_depth

    @staticmethod
    def get_hostname() -> str:
        if hostname := os.getenv("HOSTNAME"):
            return hostname
        return socket.gethostname()

    def parse_trace(self) -> Optional[TraceInfo]:
        if not sample(self.trace_sample_rate):
            return None

        src_frame = None
        _frame = inspect.currentframe()
        _depth = 0
        while _frame:
            if _depth > self.trace_max_depth:
                break
            if (
                _frame.f_back
                and _DJANGO_MODELS_PATH not in _frame.f_back.f_code.co_filename
                and _DJANGO_MODELS_PATH in _frame.f_code.co_filename
            ):
                src_frame = _frame.f_back
                break
            _frame = _frame.f_back
            _depth += 1

        if not src_frame:
            return None

        return {
            "filename": src_frame.f_code.co_filename,
            "line_no": src_frame.f_code.co_firstlineno,
            "function": src_frame.f_code.co_name,
        }

    def format(self, trace_info: TraceInfo) -> str:
        metadata = {
            "ts": int(time.time()),
            "hostname": self.get_hostname(),
            **trace_info,
            **self.extra_info,
        }
        comments = []
        for key, val in metadata.items():
            comments.append(f" - {key}: {val}")

        prefix = "/*"
        if isinstance(self.metadata_prefix, str):
            prefix += self.metadata_prefix

        suffix = "*/"
        if isinstance(self.metadata_suffix, str):
            suffix = self.metadata_suffix + suffix

        return "\n".join([prefix, *comments, suffix])

    def __call__(self, execute, sql, params, many, context):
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
