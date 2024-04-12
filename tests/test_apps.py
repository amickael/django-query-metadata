from unittest.mock import MagicMock

from django.db.backends.signals import connection_created
from django.test import TestCase

from django_query_metadata.transformer import QueryTransformer


class AppsTestCase(TestCase):
    def test_signals(self):
        mock_cnx = MagicMock()
        connection_created.send(MagicMock(), connection=mock_cnx)

        mock_cnx.execute_wrappers.insert.assert_called_once()
        pos, val = mock_cnx.execute_wrappers.insert.call_args[0]
        self.assertEqual(pos, 0)
        self.assertIsInstance(val, QueryTransformer)
