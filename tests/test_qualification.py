import unittest
import tempfile
from pathlib import Path
from hive.community.qualification import canonical_digest,validate_replay,compare_candidates
from hive.community.provenance import verify_delivery
from hive.community.research import Research

class QualificationTests(unittest.TestCase):
    def test_replay_temporal_and_digest(self):
        m={"source":"synthetic fixture","license_ref":"test","version":"1","time_basis":"utc_unix_seconds"}
        r=[{"event_id":"a","event_at":1,"available_at":2,"decision_at":3,"facts":{"v":1}}]
        d=canonical_digest({"manifest":m,"records":r})
        self.assertEqual(validate_replay(m,r,d)["records"],1)
        r[0]["available_at"]=4
        with self.assertRaises(ValueError):validate_replay(m,r,d)
    def test_candidate_gate(self):
        f={str(i):0 for i in range(10)};b={**f,"0":1};c=dict(f)
        self.assertTrue(compare_candidates(f,b,c,canonical_digest(f))["eligible_for_review"])
        self.assertFalse(compare_candidates(f,b,c,canonical_digest(f))["promotion"])
        c["1"]=1
        self.assertFalse(compare_candidates(f,b,c,canonical_digest(f))["eligible_for_review"])
    def test_provenance(self):
        base="https://github.com/ThugLyfe02/scorpion-hive/"
        sha="a"*40
        row={"state":"released","issue_url":base+"issues/2","pr_url":base+"pull/3","release_url":base+"commit/"+sha}
        responses={"issues/2":{"number":2},"pulls/3":{"number":3,"merged":True,"merge_commit_sha":sha,"base":{"ref":"main","repo":{"full_name":"ThugLyfe02/scorpion-hive"}}},"compare/"+sha+"...main":{"status":"ahead","behind_by":0,"base_commit":{"sha":sha}}}
        self.assertTrue(all(verify_delivery(row,responses.__getitem__).values()))
        responses["pulls/3"]["merged"]=False
        self.assertFalse(verify_delivery(row,responses.__getitem__)["commit_on_main"])
    def test_matched_parallax(self):
        with tempfile.TemporaryDirectory() as d:
            now=[1000]
            s=Research(Path(d)/"db",lambda:now[0])
            for i in range(5):s.enroll(str(i),"initiate")
            for j in range(5):
                q="q"+str(j);s.create_question(q,"Test event","https://example.org",now[0]+10)
                s.model_forecast(q,70,"attested-model","https://example.org/model")
                for i in range(5):s.forecast(str(i),q,80)
                now[0]+=10;s.resolve(q,1,"https://example.org/result")
            r=s.parallax()
            self.assertTrue(r["comparable"])
            self.assertAlmostEqual(r["model_brier"],.09)
            self.assertAlmostEqual(r["crowd_brier"],.04)
            with self.assertRaises(ValueError):s.model_forecast("q0",90,"attested-model","https://example.org")
