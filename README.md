# Django Query Metadata
Add metadata to database queries as comments

[[_TOC_]]

## Getting Started

### Dependencies
* Python `>=3.9`
* Django `>=3.2, <5.1`

### Installation
#### Step 1: Add Python dependency
Install using `poetry` with the `zapier` repository configured:
```
poetry add --source zapier django-query-metadata
```
Additional info in the [Engineering Index](https://engineering.zapier.com/guides/backend/poetry/).

#### Step 2: Install Django app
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
Metadata will be injected into queries as soon as the application is installed. The default format is compatible with
[PMM](https://docs.percona.com/percona-monitoring-and-management/get-started/query-analytics.html#custom-filter-groups)
and [Datadog](https://docs.datadoghq.com/database_monitoring/guide/tag_database_statements/):
```sql
/*
Hostname='<Value of os.getenv('HOSTNAME') or socket.gethostname()>'
FileLoc='<Absolute file path to file that initiated this query>:<Line number of file that initiated this query>'
Function='<Name of function that initiated this query>'
*/
```

### Code tracing
The `FileName`, `LineNo` and `Function` fields are best guesses based on the current interpreter frame stack, because Django
itself provides several layers of abstraction between the ORM and database it is not always possible to determine the
exact origin of a query. Other Django plugins may provide further layers of abstraction that can also appear in the
interpreter stack between the call to the ORM and ultimate query execution.

Due to the potentially expensive nature of interpreter stack inspection code tracing can be sampled across queries rather
than evaluated for every one to reduce overhead. This can be configured using the `QUERY_METADATA_TRACE_SAMPLE_RATE` setting.
For additional performance optimization the value of `QUERY_METADATA_TRACE_MAX_DEPTH` can be lowered to evaluate fewer frames during tracing,
however setting this value below `15` will likely result in missing code traces.

### Example query
```sql
SELECT `billing_account`.`id` FROM `billing_account` WHERE `billing_account`.`owner_id` = %s;
/*
Hostname='zapier-worker-node-abc123def-789xyz'
FileLoc='/zapier/backend/zapier/customuser/models.py:1185'
Function='get_default_account'
*/
```

### Including extra information
Extra information can be included in the metadata block by using the `QUERY_METADATA_EXTRA` setting. This setting can be
set to a dictionary that will be formatted as `key='value'` in the metadata comment block. For example if we already had
the `GIT_SHA` setting available in our application we can include it in the metadata comment by adding the following to
the project's `settings.py`:

```python
GIT_SHA = 'f62ef34d1eae010b2a0bcf184c38504192922c01'  # Example value
...
QUERY_METADATA_EXTRA = {
    'GitSHA': GIT_SHA,
}
```

Which would result in a metadata comment like:
```sql
SELECT `billing_account`.`id` FROM `billing_account` WHERE `billing_account`.`owner_id` = %s;
/*
Hostname='zapier-worker-node-abc123def-789xyz'
FileLoc='/zapier/backend/zapier/customuser/models.py:1185'
Function='get_default_account'
GitSHA='f62ef34d1eae010b2a0bcf184c38504192922c01'
*/
```

### Integration with telemetry tools
This package provides a `ddtrace` integration out of the box, and can be enabled by adding the following to your
project's `settings.py`:
```python
QUERY_METADATA_TRANSFORMER='django_query_metadata.extras.DatadogQueryTransformer'
```

When enabled future queries will be annotated like:
```sql
/*
DDTraceId='11611787121747735151'
DDSpanId='4789175076164799476'
Hostname='zapier-worker-node-abc123def-789xyz'
FileLoc='/zapier/backend/zapier/customuser/models.py:1185'
Function='get_default_account'
*/
```

To add information from other telemetry tools we will need to retrieve the context from the telemetry provider and
inject them into the SQL comment at execution time. To achieve this we can create a custom `QueryTransformer` class and
override the `generate_comment` method. The method must return a string, and it is highly recommended to format the
return value using `self.format` to sanitize the string against SQL injection attacks. The `self.get_default_meta`
method also provides an easy way to include the default information.

As an example the included `ddtrace` integration looks like the following:
```python
from ddtrace import tracer
from django_query_metadata.transformer import QueryTransformer

class DatadogQueryTransformer(QueryTransformer):
    def generate_comment(self, trace_info):
        if not (context := tracer.current_trace_context()):
            return super().generate_comment(trace_info)
        return self.format(
            DDTraceId=context.trace_id,
            DDSpanId=context.span_id,
            **self.get_default_meta(trace_info),
        )
```

We can then specify this new class as our query transformer in `settings.py`:
```python
QUERY_METADATA_TRANSFORMER='path.to.your.class.DatadogQueryTransformer'
```

Now future queries will be annotated with Datadog trace and span IDs.

### Viewing query tracing metadata

#### From a running query in a database
Query metadata can be obtained from running queries in a database, the process depends on the specific database engine.

##### MySQL
Statements can be viewed using either the `SHOW FULL PROCESSLIST` [command](https://dev.mysql.com/doc/refman/8.0/en/show-processlist.html), or by viewing example queries from the `performance_schema.events_statements_summary_by_digest` [table](https://dev.mysql.com/doc/refman/8.0/en/performance-schema-statement-digests.html).

##### PostgreSQL
Running query text can be obtained from the [statistics table](https://www.postgresql.org/docs/current/monitoring-stats.html#MONITORING-PG-STAT-ACTIVITY-VIEW) `pg_stat_activity` using:
```sql
SELECT pid, age(clock_timestamp(), query_start), usename, query 
FROM pg_stat_activity 
WHERE query != '<IDLE>' AND query NOT ILIKE '%pg_stat_activity%' 
ORDER BY query_start DESC;
```

#### Percona Monitoring and Management (PMM)
If your databases are instrumented with PMM's [Query Analytics (QAN) feature](https://docs.percona.com/percona-monitoring-and-management/get-started/query-analytics.html) the key/value pairs in query comments can be viewed in the `Examples` tab of any query, or used as filters in the left sidebar:
![PMM](https://cdn.zappy.app/57d066c572bd55d00224b4a9fe47b209.png)

#### AWS RDS Perfomance Insights
RDS databases come with free [Performance Insights](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PerfInsights.html) retention for 7 days. Query comments can be viewed in Perfomance Insights like so:
![RDS1](https://cdn.zappy.app/fefe6a9ef5ae5337eccca1bcd8644cd0.png)
![RDS2](https://cdn.zappy.app/d46679c1ece2dc09b4331222bbecacd3.png)

## Settings

This package provides several settings that can be specified in your project's `settings.py`:

| Key                                 | Description                                                                                                                                                                              | Type                  | Default |
|-------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------|---------|
| `QUERY_METADATA_ENABLED`            | Enable or disable metadata in SQL queries                                                                                                                                                | `bool`                | `True`  |
| `QUERY_METADATA_PREFIX`             | Prefix at the beginning of the metadata comment block                                                                                                                                    | `Optional[str]`       | `None`  |
| `QUERY_METADATA_SUFFIX`             | Suffix at the end of the metadata comment block                                                                                                                                          | `Optional[str]`       | `None`  |
| `QUERY_METADATA_PREPEND`            | Prepend metadata comments to SQL statements instead of append                                                                                                                            | `bool`                | `False` |
| `QUERY_METADATA_INCLUDED_ALIASES`   | Only include metadata comments in queries to these database aliases                                                                                                                      | `Optional[list[str]]` | `None`  |
| `QUERY_METADATA_EXCLUDED_ALIASES`   | Exclude metadata comments from queries to these database aliases, note: superseded by `QUERY_METADATA_INCLUDED_ALIASES` if specified                                                     | `Optional[list[str]]` | `None`  |
| `QUERY_METADATA_EXCLUDED_CHECKSUMS` | List of query checksums to exclude from metadata injection using `zlib.adler32(query_text)`                                                                                              | `list[int]`           | `[]`    |
| `QUERY_METADATA_EXTRA`              | Dictionary of extra information to include in the metadata comment, will be formatted as `key='value'`                                                                                   | `Optional[dict]`      | `None`  |
| `QUERY_METADATA_TRACE_SAMPLE_RATE`  | Sample rate of code tracing comments in queries, decreasing this value may improve performance. `0` disables code tracing, and `1` enables for all queries                               | `float`               | `1`     |
| `QUERY_METADATA_TRACE_MAX_DEPTH`    | Max number of frames to evaluate during code tracing, lowering this value may improve performance, but below `15` will likely result in missing traces                                   | `int`                 | `20`    |
| `QUERY_METADATA_TRANSFORMER`        | Dot-notated path to `QueryTransformer` class to use for formatting and injecting metadata comments, `None` defaults to the built-in `django_query_metadata.transformer.QueryTransformer` | `Optional[str]`       | `None`  |
| `QUERY_METADATA_DEBUG_SAMPLE_RATE`  | Apply sampling to debug logging of SQL text, value should be between `0-1`. `0` disables all SQL logging and `1` enables for all queries                                                 | `float`               | `0`     |


## Development

This project uses `asdf` to manage dependencies, run `asdf install` to get started.

Install Python dependencies using `poetry install`.

Add tests to the `tests` directory, to run tests use `poetry run tox`. To publish a new release [add a new tag in
GitLab](https://gitlab.com/zapier/team-state/django-query-metadata/-/tags/new).
