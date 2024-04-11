import inspect
import os
import time
from unittest.mock import MagicMock, Mock, patch

from django.test import TestCase

from django_query_metadata.transformer import QueryTransformer


@patch.object(time, "time", return_value=1)
@patch.dict(os.environ, {"HOSTNAME": "testhost"})
class TransformerTestCase(TestCase):
    def test_comment(self, _):
        mock_execute = Mock()
        transformer = QueryTransformer()

        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        transformer.__call__(mock_execute, *call_args)
        mock_execute.assert_called_once_with(
            f"/*\n - ts: 1\n - hostname: testhost\n*/\n{sql}", *call_args[1:]
        )
