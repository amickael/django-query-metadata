from typing import Optional

try:
    from ddtrace import tracer  # type: ignore[import-not-found]
except ImportError:
    tracer = None


from django_query_metadata.transformer import QueryTransformer, TraceInfo


class DatadogQueryTransformer(QueryTransformer):
    def generate_comment(self, trace_info: Optional[TraceInfo]) -> str:
        if not tracer:
            return super().generate_comment(trace_info)
        if not (context := tracer.current_trace_context()):
            return super().generate_comment(trace_info)
        return self.format(
            DDTraceId=context.trace_id,
            DDSpanId=context.span_id,
            **self.get_default_meta(trace_info),
        )
