import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.referrals import DAY,SEAL

class ReferralsTest(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.path=Path(d.name)/"db";self.now=20*DAY
        self.s=Research(self.path,lambda:self.now)
        for a in ("sponsor","other","old"):self.s.enroll(a,"initiate")
        self.code=self.s.referral_code("sponsor")["code"]
        self.other=self.s.referral_code("other")["code"]
        self.now+=60;self.joined=self.now;self.created=self.now-10*DAY
    def enroll(self,a):
        self.s.enroll(a,"initiate")
    def claim(self,a):
        self.enroll(a)
        return self.s.referral_claim(a,self.code,self.joined,self.created,True)
    def test_three_distinct_qualified_friends_and_bonus(self):
        s=self.s
        for a in ("a","b","c"):
            self.claim(a);s.submit(a,"risk-001-v1",1)
        self.assertEqual(s.referral_status("sponsor")["pending"],3)
        self.assertIsNone(s.referral_status("sponsor")["award"])
        with self.assertRaises(ValueError):s.referral_activate("a",self.joined,self.created)
        self.now+=DAY
        with ThreadPoolExecutor(max_workers=6) as p:
            list(p.map(lambda a:s.referral_activate(a,self.joined,self.created),("a","a","b","b","c","c")))
        r=Research(self.path,lambda:self.now).referral_status("sponsor")
        self.assertEqual(r["qualified"],3);self.assertEqual(r["award"],SEAL)
        self.assertEqual(s.passport("sponsor")["referral_award"],SEAL)
        self.assertEqual(s.passport("sponsor")["points"],0)
        with self.assertRaises(ValueError):s.referral_bonus("a")
        for stage,choice in enumerate((1,2,0)):r=s.referral_bonus_answer("sponsor",stage,choice)
        self.assertTrue(r["complete"]);self.assertEqual(r["correct"],3)
        with self.assertRaises(ValueError):s.referral_bonus_answer("sponsor",2,0)
        self.assertEqual(s.referral_status("sponsor")["qualified"],3)
    def test_attribution_guards(self):
        s=self.s
        self.claim("a")
        with self.assertRaises(ValueError):s.referral_claim("a",self.other,self.joined,self.created,True)
        self.assertEqual(s.referral_claim("a",self.code,self.joined,self.created,True)["own_status"],"pending")
        for a,code,joined,created,consent in (
           ("sponsor",self.code,self.joined,self.created,True),
           ("old",self.code,self.joined,self.created,True),
           ("b",self.code,self.joined,self.created,False),
           ("b",self.code,self.joined,self.joined-DAY,True),
           ("b",self.code,self.joined-120,self.created,True)):
            if a=="b":self.enroll(a)
            with self.assertRaises(ValueError):s.referral_claim(a,code,joined,created,consent)
        self.now+=DAY
        with self.assertRaises(ValueError):s.referral_activate("a",self.joined,self.created)
        s.submit("a","risk-001-v1",1)
        with self.assertRaises(ValueError):s.referral_activate("a",self.joined+1,self.created)
        self.now+=30*DAY
        with self.assertRaises(ValueError):s.referral_activate("a",self.joined,self.created)
    def test_privacy_and_earned_award(self):
        s=self.s
        for a in ("a","b","c"):self.claim(a);s.submit(a,"risk-001-v1",1)
        self.now+=DAY
        for a in ("a","b","c"):s.referral_activate(a,self.joined,self.created)
        self.assertTrue(s.referral_withdraw("a"))
        with self.assertRaises(ValueError):s.referral_claim("a",self.other,self.joined,self.created,True)
        s.erase("b")
        r=s.referral_status("sponsor")
        self.assertEqual(r["qualified"],1);self.assertEqual(r["award"],SEAL)
        s.erase("sponsor")
        with s.read_tx() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM referral_claims").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM referral_awards").fetchone()[0],0)

    def test_refresh_selects_only_ready_consented_candidates(self):
        s=self.s
        self.claim("a");self.claim("b")
        s.submit("a","risk-001-v1",1)
        self.assertEqual(s.referral_candidates("sponsor"),[])
        self.now+=DAY
        self.assertEqual(s.referral_candidates("sponsor"),["a"])
        self.assertEqual(s.referral_candidates("other"),[])
        with self.assertRaises(ValueError):s.referral_activate("a",self.joined,self.created,"other")
        s.referral_activate("a",self.joined,self.created,"sponsor")
        self.assertEqual(s.referral_candidates("sponsor"),[])
        s.referral_withdraw("b")
        self.assertEqual(s.referral_status("sponsor")["pending"],0)

    def test_durable_refresh_rate_and_rotation(self):
        for a in ("a","b","c","d","e","f"):
            self.claim(a);self.s.submit(a,"risk-001-v1",1)
        self.now+=DAY
        first=self.s.referral_reserve_refresh("sponsor")
        self.assertEqual(len(first),5)
        with self.assertRaises(ValueError):Research(self.path,lambda:self.now).referral_reserve_refresh("sponsor")
        self.now+=60
        second=self.s.referral_reserve_refresh("sponsor")
        self.assertEqual(len(second),5)
        self.assertEqual(len(set(first)|set(second)),6)
