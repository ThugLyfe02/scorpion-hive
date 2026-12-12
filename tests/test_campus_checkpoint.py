import tempfile
import unittest
from pathlib import Path
from hive.community.linked import Linked,digest
from hive.community.catalog import DIVISIONS
from hive.community.campus_checkpoint import CampusCheckpoint

class CheckpointTest(unittest.TestCase):
    def test_restart_and_revocation(self):
        with tempfile.TemporaryDirectory() as directory:
            now=[100.]
            path=Path(directory)/"community.sqlite3"
            s=Linked(path,lambda:now[0])
            s.enroll("a",next(iter(DIVISIONS)))
            key=digest(s.exchange_pair(s.issue_pair("a")))
            c=CampusCheckpoint(s)
            row=("a","a"*16,0,140.,320.,"phantom",key,20.)
            c.save([row])
            now[0]+=3
            fresh=CampusCheckpoint(Linked(path,lambda:now[0]))
            self.assertEqual(fresh.load()[0]["remaining"],17)
            s.revoke_terminal("a")
            self.assertEqual(fresh.load(),[])
            c.save([row])
            self.assertEqual(fresh.load(),[])
            key=digest(s.exchange_pair(s.issue_pair("a")))
            c.save([(*row[:6],key,20.)])
            now[0]+=21
            self.assertEqual(fresh.load(),[])
            c.save([(*row[:6],key,20.)])
            s.erase("a")
            self.assertEqual(fresh.load(),[])
