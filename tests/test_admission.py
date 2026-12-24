import os
from unittest.mock import patch
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hive.community.admission import Admission, for_path
from hive.community.store import Community


class AdaptiveWrites(unittest.TestCase):
    def test_hysteresis(self):
        gate = Admission()
        gate.observe(.012)
        self.assertEqual(gate.limit,1)
        for _ in range(31):
            gate.observe(.0001)
        self.assertEqual(gate.limit,1)
        gate.observe(.0001)
        self.assertEqual(gate.limit,2)
        gate.observe(0,busy=True)
        self.assertEqual(gate.limit,1)

    def test_timeout_exception_and_recovery(self):
        gate = Admission(1)
        with gate.slot():
            with self.assertRaises(sqlite3.OperationalError):
                with gate.slot(.001):
                    self.fail()
        with self.assertRaises(RuntimeError):
            with gate.slot():
                raise RuntimeError('abort')
        self.assertEqual(gate.metrics()['active'],0)
        self.assertEqual(gate.metrics()['queued'],0)
        self.assertEqual(gate.metrics()['rejected'],1)

    @patch.dict(os.environ, HIVE_WRITE_ADMISSION='adaptive')
    def test_concurrent_handles(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'db'
            stores = [Community(path),Community(path)]
            self.assertIs(stores[0].admission,stores[1].admission)
            self.assertIsNot(for_path(Path(folder)/'other'),stores[0].admission)
            with stores[0].tx() as db:
                db.execute('CREATE TABLE counter(value INTEGER)')
                db.execute('INSERT INTO counter VALUES(0)')
            def update(i):
                with stores[i%2].tx() as db:
                    db.execute('UPDATE counter SET value=value+1')
            with ThreadPoolExecutor(8) as pool:
                list(pool.map(update,range(128)))
            with self.assertRaises(ValueError):
                with stores[1].tx() as db:
                    db.execute('UPDATE counter SET value=0')
                    raise ValueError()
            with stores[0].read_tx() as db:
                self.assertEqual(db.execute('SELECT value FROM counter').fetchone()[0],128)
            self.assertEqual(stores[0].admission.metrics()['active'],0)
