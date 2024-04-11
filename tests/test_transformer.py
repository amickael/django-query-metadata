import inspect
import os
import time
from unittest.mock import MagicMock, Mock, patch

from django.test import TestCase

from django_query_metadata.transformer import QueryTransformer
from tests.fixtures import DEEP_FRAME_STACK, SHALLOW_FRAME_STACK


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

    @patch.object(inspect, "stack", return_value=SHALLOW_FRAME_STACK)
    def test_comment_frames(self, mock_stack: MagicMock, _):
        mock_execute = Mock()
        transformer = QueryTransformer()

        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        # Test with shallow frame stack (i.e. ORM call directly adjacent to SQL execution)
        transformer.__call__(mock_execute, *call_args)
        mock_execute.assert_called_once_with(
            f"/*\n - ts: 1\n - hostname: testhost\n - filename: /myproject/apps/polls/models.py\n - line_no: 50\n - function: get_foo\n*/\n{sql}",
            *call_args[1:],
        )

        # Test with deep frame stack (i.e. ORM call not directly adjacent to SQL execution)
        mock_execute.reset_mock()
        mock_stack.return_value = DEEP_FRAME_STACK
        transformer.__call__(mock_execute, *call_args)
        mock_execute.assert_called_once_with(
            f"/*\n - ts: 1\n - hostname: testhost\n - filename: /myproject/apps/polls/models.py\n - line_no: 50\n - function: get_foo\n*/\n{sql}",
            *call_args[1:],
        )
