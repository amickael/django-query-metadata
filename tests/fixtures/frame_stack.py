from inspect import FrameInfo
from unittest.mock import Mock

SHALLOW_FRAME_STACK = [
    FrameInfo(
        frame=Mock(),
        filename="/myproject/manage.py",
        lineno=15,
        function="runserver",
        code_context=["return run()"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/a/b/c/site-packages/django/db/models/query.py",
        lineno=100,
        function="execute_sql",
        code_context=["return sql"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/myproject/apps/polls/models.py",
        lineno=50,
        function="get_foo",
        code_context=["return Foo.objects.get(id=1)"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/a/b/c/site-packages/django-query-metadata/django_query_metadata/transformer.py",
        lineno=25,
        function="__call__",
        code_context=["return execute()"],
        index=0,
    ),
]

DEEP_FRAME_STACK = [
    FrameInfo(
        frame=Mock(),
        filename="/myproject/manage.py",
        lineno=15,
        function="runserver",
        code_context=["return run()"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/a/b/c/site-packages/django-plugin/custom_field.py",
        lineno=30,
        function="make_field",
        code_context=["return CustomField()"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/a/b/c/site-packages/django/db/models/sql.py",
        lineno=34,
        function="prepare_sql",
        code_context=["return prepared_sql"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/a/b/c/site-packages/django/db/models/query.py",
        lineno=100,
        function="execute_sql",
        code_context=["return sql"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/myproject/apps/polls/models.py",
        lineno=50,
        function="get_foo",
        code_context=["return Foo.objects.get(id=1)"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/myproject/apps/polls/middleware.py",
        lineno=2,
        function="middleware",
        code_context=["return do_something()"],
        index=0,
    ),
    FrameInfo(
        frame=Mock(),
        filename="/a/b/c/site-packages/django-query-metadata/django_query_metadata/transformer.py",
        lineno=25,
        function="__call__",
        code_context=["return execute()"],
        index=0,
    ),
]
