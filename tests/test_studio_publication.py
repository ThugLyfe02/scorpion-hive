import tempfile
import unittest
from pathlib import Path
from hive.community.research import Research
from hive.community.studio_publication import qualify_map

MAP={"version":"foundry-map-v1","walls":[45,46],"cores":[67,247],"exit":292}
class StudioPublicationTest(unittest.TestCase):
    def test_geometry_validation(self):
        m,q=qualify_map(MAP)
        self.assertEqual(q["cores"],2)
        for bad in ({**MAP,"walls":[22]}, {**MAP,"cores":[True]}, {**MAP,"walls":[23,43]}, {**MAP,"script":"x"}, {**MAP,"exit":0}):
            with self.assertRaises(ValueError):qualify_map(bad)
    def test_publication_privacy_and_withdrawal(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db")
            for a in ("a","b"):s.enroll(a,"initiate")
            ops={"1","2"}
            r=s.studio_submit("a","A reviewed map",MAP,True);id=r["id"]
            self.assertEqual(s.studio_hub("b")["published"],[])
            with self.assertRaises(ValueError):s.studio_play("b",id)
            with self.assertRaises(ValueError):s.studio_submit("b","Duplicate",{**MAP,"walls":[46,45]},True)
            with self.assertRaises(ValueError):s.studio_review("a",id,r["digest"],"approve",{"a","2"})
            self.assertEqual(s.studio_review("1",id,r["digest"],"approve",ops)["state"],"pending")
            with self.assertRaises(ValueError):s.studio_review("2",id,"bad","approve",ops)
            self.assertEqual(s.studio_review("2",id,r["digest"],"approve",ops)["state"],"published")
            self.assertEqual(s.studio_play("b",id)["map"],MAP)
            with self.assertRaises(ValueError):s.studio_withdraw("b",id)
            s.studio_withdraw("a",id)
            self.assertEqual(s.studio_hub("b")["published"],[])
            with self.assertRaises(ValueError):s.studio_play("b",id)
            s.erase("a")
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM studio_reviews").fetchone()[0],0)
