import os
from unittest.mock import MagicMock, Mock, patch

from django.test import TestCase

from django_query_metadata.extras import DatadogQueryTransformer, datadog


class MockTracer:
    class MockContext:
        trace_id = 1
        span_id = 2

    def current_trace_context(self):
        return self.MockContext()


@patch.dict(os.environ, {"HOSTNAME": "testhost"})
class DatadogTransformerTestCase(TestCase):
    def setUp(self):
        datadog.tracer = MockTracer()
        self.transformer = DatadogQueryTransformer()
        self.mock_execute = Mock()

    def test_trace(self):
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"/*\nDDTraceId='1'\nDDSpanId='2'\nHostname='testhost'\n*/\n{sql}",
            *call_args[1:],
        )
