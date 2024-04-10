import inspect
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
        format_func: Optional[Callable[[Optional[TraceInfo]], str]] = None,
    ):
        self.metadata_prefix = metadata_prefix
        self.metadata_suffix = metadata_suffix
        self.extra_info = extra_info
        self.format_func = format_func if format_func else self.format

    @staticmethod
    def parse_trace(stack: list[FrameInfo]) -> Optional[TraceInfo]:
        origin = None
        _prev = None
        for frame_info in reversed(stack):
            if "/django/db/models/" in frame_info.filename:
                origin = _prev
                break
            _prev = frame_info

        if not origin:
            return None

        return {
            "filename": origin.filename,
            "line_no": origin.lineno,
            "function": origin.function,
        }

    def format(self, trace_info: Optional[TraceInfo]) -> str:
        metadata = {**(trace_info or {}), **(self.extra_info or {})}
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
        trace_info = self.parse_trace(inspect.stack())
        # noinspection PyBroadException
        try:
            comment = self.format_func(trace_info)
        except Exception:
            comment = None
        if comment:
            sql = "\n".join([comment, sql])
        print(execute, sql, params, many, context)
