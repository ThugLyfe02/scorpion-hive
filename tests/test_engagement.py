import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.community.engagement import engagement

class EngagementTest(unittest.TestCase):
    def test_distinct_and_window_counts(self):
        with tempfile.TemporaryDirectory() as d:
            now=[1000000];s=Research(Path(d)/"db",lambda:now[0])
            for a in ("a","b","c","d","e"):s.enroll(a,"initiate")
            s.submit("a","risk-001-v1",1)
            s.submit("a","risk-001-v1",1)
            now[0]+=8*86400
            s.submit("b","risk-001-v1",1)
            r=engagement(s)
            self.assertEqual(r["current_7d"],{"members":1,"completions":1})
            self.assertEqual(r["previous_7d"],{"members":1,"completions":1})
            self.assertEqual(r["distinct_completers"],2)
            s.erase("b")
            self.assertEqual(engagement(s)["features"],[])
            self.assertEqual(engagement(s)["current_7d"]["members"],0)
