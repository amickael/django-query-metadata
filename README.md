# Django Query Metadata
Add metadata to database queries as comments

## Getting Started

### Dependencies
* Python `>=3.9`
* Django `>=3.2, <5.0`

### Installation
Add the app to Django's `INSTALLED_APPS` in your project's `settings.py`:
```python
INSTALLED_APPS = [
    ...,
    'django_query_metadata',
    ...
]
```

`django_query_metadata` should be listed as high as possible in your project's `INSTALLED_APPS` to ensure that query
metadata is injected into SQL queries executed by downstream applications during initialization.

For more information see the [Django docs](https://docs.djangoproject.com/en/dev/ref/settings/#std-setting-INSTALLED_APPS).


## Settings

This package provides several settings that can be specified in your project's `settings.py`:

| Key                                | Description                                                                                                                                                                  | Type            | Default            |
|------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------|--------------------|
| `QUERY_METADATA_ENABLED`           | Enable or disable metadata in SQL queries                                                                                                                                    | `bool`          | `True`             |
| `QUERY_METADATA_PREFIX`            | Prefix at the beginning of the metadata comment block                                                                                                                        | `str`           | `"begin metadata"` |
| `QUERY_METADATA_SUFFIX`            | Suffix at the end of the metadata comment block                                                                                                                              | `str`           | `"end metadata"`   |
| `QUERY_METADATA_TRANSFORMER`       | Dot-notated path to `QueryTransformer` class to use for formatting and injecting metadata comments, `None` defaults to the built-in `django_query_metadata.QueryTransformer` | `Optional[str]` | `None`             |
| `QUERY_METADATA_DEBUG`             | Enable debug logs displaying formatted SQL text and formatting exceptions                                                                                                    | `bool`          | `False`            |
| `QUERY_METADATA_DEBUG_SAMPLE_RATE` | Apply sampling to debug logging of SQL text, value should be between `0-1`. `0` disables all SQL logging and `1` enables for all queries                                     | `float`         | `0`                |
