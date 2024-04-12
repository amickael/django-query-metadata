import os
from unittest.mock import Mock, patch

from django.test import TestCase

from django_query_metadata.transformer import QueryTransformer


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
            f"/*begin\nHostname='testhost'\nend*/\n{sql}", *call_args[1:]
        )

    def test_extra_info(self):
        self.transformer.extra_info = {
            "GitSHA": "valuef62ef34d1eae010b2a0bcf184c38504192922c01"
        }

        sql = "SELECT * FROM foo WHERE id = %s;"
        call_args: tuple = (sql, (1,), False, {})

        self.transformer.__call__(self.mock_execute, *call_args)
        self.mock_execute.assert_called_once_with(
            f"/*\nHostname='testhost'\nGitSHA='valuef62ef34d1eae010b2a0bcf184c38504192922c01'\n*/\n{sql}",
            *call_args[1:],
        )
