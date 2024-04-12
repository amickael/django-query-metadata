# Django Query Metadata
Add metadata to database queries as comments

## Getting Started

### Dependencies
* Python `>=3.9`
* Django `>=3.2, <5.1`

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

## Usage
Metadata will be injected into queries as soon as the application is installed. The default format is:
```sql
/*begin metadata
 - ts: <Unix timestamp>
 - hostname: <Value of os.getenv('HOSTNAME') or socket.gethostname()>
 - filename: <Absolute file path to file that initiated this query>
 - line_no: <Line number of above file that initiated this query>
 - function: <Name of function that initiated this query>
end metadata*/
```

### Code tracing
The `filename`, `line_no` and `function` fields are best guesses based on the current interpreter frame stack, because Django
itself provides several layers of abstraction between the ORM and database it is not always possible to determine the
exact origin of a query. Other Django plugins may provide further layers of abstraction that can also appear in the
interpreter stack between the call to the ORM and ultimate query execution.

Due to the potentially expensive nature of interpreter stack inspection code tracing can be sampled across queries rather
than evaluated for every one to reduce overhead. This can be configured using the `QUERY_METADATA_TRACE_SAMPLE_RATE` setting.
For additional performance optimization the value of `QUERY_METADATA_TRACE_MAX_DEPTH` can be lowered to evaluate fewer frames during tracing,
however setting this value below `15` will likely result in missing code traces.

### Example query
```sql
/*begin metadata
 - ts: 1712842955
 - hostname: zapier-worker-node-abc123def-789xyz
 - filename: /zapier/backend/zapier/customuser/models.py
 - line_no: 1204
 - function: get_default_account
end metadata*/
SELECT `billing_account`.`id` FROM `billing_account` WHERE `billing_account`.`owner_id` = %s;
```

### Including extra information
Extra information can be included in the metadata block by using the `QUERY_METADATA_EXTRA` setting. This setting can be
set to a dictionary that will be formatted as `- key: value` in the metadata comment block. For example if we already had
the `GIT_SHA` setting available in our application we can include it in the metadata comment by adding the following to
the project's `settings.py`:

```python
GIT_SHA = 'f62ef34d1eae010b2a0bcf184c38504192922c01'  # Example value
...
QUERY_METADATA_EXTRA = {
    'git_sha': GIT_SHA,
}
```

Which would result in a metadata comment like:
```sql
/*begin metadata
 - ts: 1712842955
 - hostname: zapier-worker-node-abc123def-789xyz
 - filename: /zapier/backend/zapier/customuser/models.py
 - line_no: 1204
 - function: get_default_account
 - git_sha: f62ef34d1eae010b2a0bcf184c38504192922c01
end metadata*/
SELECT `billing_account`.`id` FROM `billing_account` WHERE `billing_account`.`owner_id` = %s;
```

## Settings

This package provides several settings that can be specified in your project's `settings.py`:

| Key                                    | Description                                                                                                                                                                                                        | Type             | Default            |
|----------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------|--------------------|
| `QUERY_METADATA_ENABLED`               | Enable or disable metadata in SQL queries                                                                                                                                                                          | `bool`           | `True`             |
| `QUERY_METADATA_PREFIX`                | Prefix at the beginning of the metadata comment block                                                                                                                                                              | `str`            | `"begin metadata"` |
| `QUERY_METADATA_SUFFIX`                | Suffix at the end of the metadata comment block                                                                                                                                                                    | `str`            | `"end metadata"`   |
| `QUERY_METADATA_EXTRA`                 | Dictionary of extra information to include in the metadata comment, will be formatted as `- key: value`                                                                                                            | `Optional[dict]` | None               |
| `QUERY_METADATA_TRACE_SAMPLE_RATE`     | Sample rate of code tracing comments in queries, increasing this value will result in degraded performance. `0` disables code tracing, and `1` enables for all queries                                             | `float`          | `1`                |
| `QUERY_METADATA_TRACE_MAX_DEPTH`       | Max number of frames to evaluate during code tracing, lowering this value may improve performance, but below `15` will likely result in missing traces                                                             | `int`            | `20`               |
| `QUERY_METADATA_EXCLUDE_EXTERNAL_DEPS` | Exclude external dependencies in `site-packages` from code tracing, enabling this setting greatly increases the accuracy of code tracing but will cause queries generated by third-party packages to miss metadata | `bool`           | `True`             |
| `QUERY_METADATA_TRANSFORMER`           | Dot-notated path to `QueryTransformer` class to use for formatting and injecting metadata comments, `None` defaults to the built-in `django_query_metadata.QueryTransformer`                                       | `Optional[str]`  | `None`             |
| `QUERY_METADATA_DEBUG`                 | Enable debug logs displaying formatted SQL text and formatting exceptions                                                                                                                                          | `bool`           | `False`            |
| `QUERY_METADATA_DEBUG_SAMPLE_RATE`     | Apply sampling to debug logging of SQL text, value should be between `0-1`. `0` disables all SQL logging and `1` enables for all queries                                                                           | `float`          | `0`                |
