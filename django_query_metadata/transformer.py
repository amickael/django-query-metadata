import inspect
import logging
import os
import socket
import time
from functools import cache
from inspect import FrameInfo
from typing import Callable, Optional, TypedDict

from django_query_metadata.utils import sample

_DJANGO_MODELS_PATH = "/django/db/models/"
logger = logging.getLogger(__name__)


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
        format_func: Optional[Callable[[list[FrameInfo]], str]] = None,
        debug: bool = False,
        debug_sample_rate: float = 0,
    ):
        self.metadata_prefix = metadata_prefix
        self.metadata_suffix = metadata_suffix
        self.extra_info = extra_info
        self.format_func = format_func if format_func else self.format
        self.debug = debug
        self.debug_sample_rate = debug_sample_rate

    @staticmethod
    def parse_stack(stack: list[FrameInfo]) -> Optional[TraceInfo]:
        _prev = None
        src = None
        for fi in reversed(stack):
            if (
                _prev
                and _DJANGO_MODELS_PATH in fi.filename
                and _DJANGO_MODELS_PATH not in _prev
            ):
                src = _prev
                break
            _prev = fi

        if not src:
            return None

        return {
            "filename": src.filename,
            "line_no": src.lineno,
            "function": src.function,
        }

    @staticmethod
    @cache
    def get_hostname() -> str:
        if hostname := os.getenv("HOSTNAME"):
            return hostname
        return socket.gethostname()

    def format(self, stack: list[FrameInfo]) -> str:
        metadata = {
            "ts": int(time.time()),
            "hostname": self.get_hostname(),
            **(self.parse_stack(stack) or {}),
            **(self.extra_info or {}),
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
        # noinspection PyBroadException
        try:
            comment = self.format_func(inspect.stack())
        except Exception:
            comment = None
            if self.debug:
                logger.exception("Encountered an error formatting SQL metadata comment")
        if comment:
            sql = "\n".join([comment, sql])
        if self.debug and sample(self.debug_sample_rate):
            logger.debug(sql)
        return execute(sql, params, many, context)
