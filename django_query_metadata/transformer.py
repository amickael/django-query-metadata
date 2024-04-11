import inspect
import time
from inspect import FrameInfo
from typing import Callable, Optional

from django_query_metadata.types import TraceInfo


# https://docs.djangoproject.com/en/dev/topics/db/instrumentation/
class QueryTransformer:
    def __init__(
        self,
        metadata_prefix: Optional[str] = None,
        metadata_suffix: Optional[str] = None,
        extra_info: Optional[dict] = None,
        format_func: Optional[Callable[[list[FrameInfo]], str]] = None,
    ):
        self.metadata_prefix = metadata_prefix
        self.metadata_suffix = metadata_suffix
        self.extra_info = extra_info
        self.format_func = format_func if format_func else self.format

    @staticmethod
    def parse_stack(stack: list[FrameInfo]) -> Optional[TraceInfo]:
        _prev = None
        src = None
        for fi in reversed(stack):
            if (_s := "/django/db/models/") in fi.filename and _s not in _prev.filename:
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

    def format(self, stack: list[FrameInfo]) -> str:
        trace_info = self.parse_stack(stack)
        metadata = {
            "ts": int(time.time()),
            **(trace_info or {}),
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
        if comment:
            sql = "\n".join([comment, sql])
        return execute(sql, params, many, context)
