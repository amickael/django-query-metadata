from typing import Optional

from django.conf import settings

__all__ = [
    "QUERY_METADATA_ENABLED",
    "QUERY_METADATA_PREFIX",
    "QUERY_METADATA_SUFFIX",
]

QUERY_METADATA_ENABLED: bool = getattr(
    settings,
    "QUERY_METADATA_ENABLED",
    True,
)

QUERY_METADATA_PREFIX: Optional[str] = getattr(
    settings,
    "QUERY_METADATA_PREFIX",
    "begin metadata",
)

QUERY_METADATA_SUFFIX: Optional[str] = getattr(
    settings,
    "QUERY_METADATA_SUFFIX",
    "end metadata",
)

QUERY_METADATA_EXTRA: Optional[dict] = getattr(
    settings,
    "QUERY_METADATA_EXTRA",
    None,
)
