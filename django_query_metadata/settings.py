from typing import Optional

from django.conf import settings

__all__ = [
    "QUERY_METADATA_ENABLED",
    "QUERY_METADATA_PREFIX",
    "QUERY_METADATA_SUFFIX",
    "QUERY_METADATA_PREPEND",
    "QUERY_METADATA_EXCLUDED_CHECKSUMS",
    "QUERY_METADATA_TRANSFORMER",
    "QUERY_METADATA_TRACE_SAMPLE_RATE",
    "QUERY_METADATA_TRACE_MAX_DEPTH",
    "QUERY_METADATA_DEBUG_SAMPLE_RATE",
    "QUERY_METADATA_INCLUDED_ALIASES",
    "QUERY_METADATA_EXCLUDED_ALIASES",
    "QUERY_METADATA_EXTRA",
]

QUERY_METADATA_ENABLED: bool = getattr(
    settings,
    "QUERY_METADATA_ENABLED",
    True,
)

QUERY_METADATA_PREPEND: bool = getattr(
    settings,
    "QUERY_METADATA_PREPEND",
    False,
)

QUERY_METADATA_PREFIX: Optional[str] = getattr(
    settings,
    "QUERY_METADATA_PREFIX",
    None,
)

QUERY_METADATA_SUFFIX: Optional[str] = getattr(
    settings,
    "QUERY_METADATA_SUFFIX",
    None,
)

QUERY_METADATA_INCLUDED_ALIASES: list[int] = getattr(
    settings,
    "QUERY_METADATA_INCLUDED_ALIASES",
    [],
)

QUERY_METADATA_EXCLUDED_ALIASES: list[int] = getattr(
    settings,
    "QUERY_METADATA_EXCLUDED_ALIASES",
    [],
)

QUERY_METADATA_EXCLUDED_CHECKSUMS: list[int] = getattr(
    settings,
    "QUERY_METADATA_EXCLUDED_CHECKSUMS",
    [],
)

QUERY_METADATA_TRANSFORMER: Optional[str] = getattr(
    settings,
    "QUERY_METADATA_TRANSFORMER",
    None,
)

QUERY_METADATA_EXTRA: Optional[dict] = getattr(
    settings,
    "QUERY_METADATA_EXTRA",
    None,
)

QUERY_METADATA_TRACE_SAMPLE_RATE: float = getattr(
    settings,
    "QUERY_METADATA_TRACE_SAMPLE_RATE",
    1,
)

QUERY_METADATA_TRACE_MAX_DEPTH: int = getattr(
    settings,
    "QUERY_METADATA_TRACE_MAX_DEPTH",
    20,
)

QUERY_METADATA_DEBUG_SAMPLE_RATE: float = getattr(
    settings,
    "QUERY_METADATA_DEBUG_SAMPLE_RATE",
    0,
)
