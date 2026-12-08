import json
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from hive.community.research import Research
from hive.community.arcade import initial,transition,toggle,maze_distance,cipher_feedback

class ArcadeTest(unittest.TestCase):
    def test_generated_games_solvable_and_deterministic(self):
        for n in range(128):
            s=initial("circuit-v1",str(n))
            self.assertEqual(s,initial("circuit-v1",str(n)))
            self.assertNotEqual(s["board"],0)
            found=False
            for mask in range(512):
                board=s["board"]
                for k in range(9):
                    if mask&(1<<k):board=toggle(board,k)
                if board==0:found=True;break
            self.assertTrue(found)
            s=initial("maze-v1",str(n))
            d=maze_distance(s["walls"],s["cores"])
            self.assertIsNotNone(d);self.assertLessEqual(d,s["limit"])
            self.assertEqual(len(set(initial("cipher-v1",str(n))["secret"])),4)
        self.assertEqual(cipher_feedback("0123","0214"),(1,2))
        self.assertEqual(cipher_feedback("0123","0123"),(4,0))
    def test_private_cipher_and_revision_and_records(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";s=Research(path)
            for a in ("a","b"):s.enroll(a,"initiate")
            r=s.arcade_start("a","cipher-v1");id=r["id"]
            self.assertNotIn("secret",r);self.assertNotIn("solution",r)
            self.assertEqual(s.arcade_start("a","cipher-v1")["id"],id)
            with self.assertRaises(ValueError):s.arcade_status("b",id)
            with self.assertRaises(ValueError):s.arcade_move("a",id,0,"1111")
            with s.read_tx() as db:secret=json.loads(db.execute("SELECT payload FROM arcade_runs WHERE id=?",(id,)).fetchone()[0])["secret"]
            def submit(_):
                try:return s.arcade_move("a",id,0,secret)
                except ValueError:return None
            with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(submit,range(4)))
            self.assertEqual(sum(x is not None for x in results),1)
            self.assertEqual(Research(path).arcade_status("a",id)["state"],"won")
            self.assertEqual(s.passport("a")["arcade_seals"],["Cipherbreaker"])
            self.assertEqual(s.passport("a")["points"],0)
            self.assertEqual(s.arcade_hub("a")["games"][2]["wins"],1)
            self.assertFalse(s.arcade_hub("b")["games"][2]["seal"])
            s.erase("a")
            with s.read_tx() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM arcade_runs").fetchone()[0],0)
    def test_invalid_maze_move_does_not_consume_revision(self):
        with tempfile.TemporaryDirectory() as d:
            s=Research(Path(d)/"db");s.enroll("a","initiate")
            r=s.arcade_start("a","maze-v1")
            with self.assertRaises(ValueError):s.arcade_move("a",r["id"],0,"N")
            self.assertEqual(s.arcade_status("a",r["id"])["revision"],0)
            self.assertEqual(s.arcade_abandon("a",r["id"],0)["state"],"abandoned")
            self.assertNotEqual(s.arcade_start("a","maze-v1")["id"],r["id"])

    def test_orbit_reachable_safe_route_and_shield(self):
        for seed in range(128):
            s=initial("orbit-v1",str(seed))
            self.assertEqual(s,initial("orbit-v1",str(seed)))
            # Independently propagate all reachable safe lanes across waves.
            reachable={1}
            for wave in s["waves"]:
                reachable={n for n in range(3) if n not in wave["hazards"] and any(abs(n-p)<=1 for p in reachable)}
                self.assertTrue(reachable)
            from hive.community.arcade import public_state
            view=public_state("orbit-v1",s)
            self.assertNotIn("waves",view);self.assertEqual(len(view["forecast"]),2)
        s=initial("orbit-v1","fixture")
        s["waves"][0]={"hazards":[1],"fragment":0}
        self.assertEqual(transition("orbit-v1",s,"H")["state"],"lost")
        p=transition("orbit-v1",s,"S")
        self.assertEqual(p["state"],"active");self.assertEqual(p["shield"],1)
        self.assertEqual(p["moves"],1)
        with self.assertRaises(ValueError):transition("orbit-v1",{**s,"shield":0},"S")
