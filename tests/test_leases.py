import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hive.community.store import Community


class LeaseTest(unittest.TestCase):
    def test_roles_and_rollback(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, HIVE_WRITE_ADMISSION='adaptive'):
            store = Community(Path(root)/'state')
            with store.tx() as writer:
                writer.execute('CREATE TABLE sample(i)')
            with store.read_tx() as reader:
                self.assertIsNot(reader, writer)
                with self.assertRaises(sqlite3.OperationalError):
                    reader.execute('INSERT INTO sample VALUES(1)')
            with self.assertRaises(ValueError):
                with store.tx() as second:
                    self.assertIs(second, writer)
                    second.execute('INSERT INTO sample VALUES(2)')
                    raise ValueError()
            with store.read_tx() as current:
                self.assertIs(current, reader)
                self.assertEqual(current.execute('SELECT count(*) FROM sample').fetchone()[0], 0)
            store.close_thread()
            with self.assertRaises(sqlite3.ProgrammingError):
                reader.execute('SELECT 1')
