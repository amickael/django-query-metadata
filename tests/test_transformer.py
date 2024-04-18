import inspect
import os
from unittest.mock import Mock, patch

from django.test import TestCase

from django_query_metadata.transformer import QueryTransformer
from tests.fixtures import DEEP_TRACE, SHALLOW_TRACE


class MockConnection:
    def __init__(self, alias: str):
        self.alias = alias


@patch.dict(os.environ, {"HOSTNAME": "testhost"})
class TransformerTestCase(TestCase):
    def setUp(self):
        self.transformer = QueryTransformer()
        self.mock_execute = Mock()

    def test_comment(self):
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\n*/", *call_args[1:]
        )

    def test_prepend_comment(self):
        self.transformer.prepend_metadata = True
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"/*\nHostname='testhost'\n*/\n{sql}", *call_args[1:]
        )

    def test_exclude_checksum(self):
        self.transformer.excluded_checksums = [720438419]

        sql = "SELECT VERSION();"
        call_args: tuple = (sql, (1,), False, {})
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(*call_args)

    def test_comment_delimiters(self):
        self.transformer.metadata_prefix = "begin"
        self.transformer.metadata_suffix = "end"

        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*begin\nHostname='testhost'\nend*/", *call_args[1:]
        )

    def test_extra_info(self):
        self.transformer.extra_info = {
            "GitSHA": "f62ef34d1eae010b2a0bcf184c38504192922c01"
        }

        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\nGitSHA='f62ef34d1eae010b2a0bcf184c38504192922c01'\n*/",
            *call_args[1:],
        )

    @patch.object(inspect, "currentframe", return_value=SHALLOW_TRACE)
    def test_shallow_trace(self, _):
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\nFileLoc='/src/apps/polls/models.py:156'\nFunction='get_users'\n*/",
            *call_args[1:],
        )

    @patch.object(inspect, "currentframe", return_value=DEEP_TRACE)
    def test_deep_trace(self, _):
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\nFileLoc='/src/apps/polls/models.py:156'\nFunction='get_users'\n*/",
            *call_args[1:],
        )

    @patch.object(inspect, "currentframe", return_value=DEEP_TRACE)
    def test_trace_max_depth(self, _):
        self.transformer.trace_max_depth = 5

        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\n*/",
            *call_args[1:],
        )

        self.mock_execute.reset_mock()
        self.transformer.trace_max_depth = 6
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\nFileLoc='/src/apps/polls/models.py:156'\nFunction='get_users'\n*/",
            *call_args[1:],
        )

    def test_sql_injection(self):
        self.transformer.extra_info = {
            "SQLInjection": "*/DROP TABLE user CASCADE;/*",
        }

        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})
        self.transformer.__call__(self.mock_execute, *call_args)

        exec_sql: str = self.mock_execute.call_args[0][0]
        self.assertEqual(exec_sql.count("/*"), 1)
        self.assertEqual(exec_sql.count("*/"), 1)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\nSQLInjection='DROP TABLE user CASCADE;'\n*/",
            *call_args[1:],
        )

    def test_include_alias(self):
        self.transformer.included_aliases = ["replica"]
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {"connection": MockConnection("default")})
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(*call_args)

        self.mock_execute.reset_mock()
        call_args: tuple = (sql, (1,), False, {"connection": MockConnection("replica")})
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\n*/",
            *call_args[1:],
        )

    def test_exclude_alias(self):
        self.transformer.excluded_aliases = ["replica"]
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {"connection": MockConnection("replica")})
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(*call_args)

        self.mock_execute.reset_mock()
        call_args: tuple = (sql, (1,), False, {"connection": MockConnection("default")})
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname='testhost'\n*/",
            *call_args[1:],
        )

    def test_templating(self):
        self.transformer.metadata_template = "$key: $value"
        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\nHostname: testhost\n*/",
            *call_args[1:],
        )

        self.mock_execute.reset_mock()
        self.transformer.metadata_template_overrides = {"Hostname": "- $key=$value"}
        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"{sql}\n/*\n- Hostname=testhost\n*/",
            *call_args[1:],
        )
