import tempfile
import unittest
from pathlib import Path
from aiohttp.test_utils import TestClient, TestServer
from hive.community.linked import Linked
from hive.community.terminal_api import app_for

class TerminalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.s=Linked(Path(d.name)/"db")
        self.s.enroll("a","initiate");self.s.enroll("b","forge")
        self.members={"a","b"}
        async def check(actor):return actor in self.members
        self.client=TestClient(TestServer(app_for(self.s,d.name,check)))
        await self.client.start_server();self.addAsyncCleanup(self.client.close)
    async def request(self,action,body={},token=None):
        return await self.client.post("/api/"+action,json=body,headers={"Authorization":"Bearer "+token} if token else {})
    async def pair(self,actor):
        response=await self.request("pair",{"code":self.s.issue_pair(actor)})
        self.assertEqual(response.status,200)
        return (await response.json())["session"]
    async def test_server_derived_identity_and_score(self):
        t=await self.pair("a")
        r=await self.request("mission",{"actor":"b"},t)
        m=(await r.json())["mission"]
        self.assertNotIn("answer",m)
        r=await self.request("answer",{"actor":"b","mission":m["id"],"answer":1},t)
        self.assertEqual(r.status,200)
        self.assertEqual(self.s.passport("a")["points"],100)
        self.assertEqual(self.s.passport("b")["points"],0)
        r=await self.request("delivery-advance",{},t)
        self.assertEqual(r.status,404)
    async def test_membership_and_logout(self):
        t=await self.pair("a")
        self.assertEqual((await self.request("passport",{},t)).status,200)
        self.members.remove("a")
        self.assertEqual((await self.request("passport",{},t)).status,403)
        self.assertEqual((await self.request("passport",{},t)).status,401)
        t=await self.pair("b")
        self.assertEqual((await self.request("logout",{},t)).status,200)
        self.assertEqual((await self.request("passport",{},t)).status,401)
    async def test_unpaired(self):
        self.assertEqual((await self.request("mission")).status,401)
        self.assertEqual((await self.request("pair",{"code":"guess"})).status,401)

    async def test_extended_member_actions_and_identity(self):
        t=await self.pair("a")
        self.assertIsNone((await (await self.request("transfer",{},t)).json())["question"])
        self.s.submit("a","risk-001-v1",1)
        q=(await (await self.request("transfer",{"actor":"b"},t)).json())["question"]
        self.assertEqual(q["id"],"transfer-risk-v1")
        self.assertNotIn("answer",q)
        r=await self.request("transfer-answer",{"actor":"b","question":q["id"],"answer":1},t)
        self.assertEqual(r.status,200)
        self.assertTrue((await r.json())["correct"])
        self.assertEqual(self.s.dna("a")["risk"]["transfer_correct"],1)
        self.assertEqual(self.s.dna("b"),{})
        self.assertEqual((await (await self.request("lessons",{},t)).json())["lessons"],[])
        self.assertEqual((await self.request("lesson",{"lesson":True},t)).status,400)
        self.assertEqual((await self.request("lesson-answer",{"lesson":999,"answer":1},t)).status,400)
        self.assertEqual((await (await self.request("progress",{},t)).json())["progress"]["completed"],1)
        self.assertEqual((await self.request("release-approve",{},t)).status,404)

    async def test_expedition_shared_state_and_stale_chapter(self):
        a=await self.pair("a");b=await self.pair("b")
        r=await self.request("expedition-create",{"episode":"fracture-v1","actor":"b"},a)
        self.assertEqual(r.status,200);data=await r.json();code=data["code"]
        self.assertEqual((await self.request("expedition-status",{"code":code},b)).status,400)
        await self.request("expedition-join",{"code":code},b)
        r=await self.request("expedition-start",{"code":code},a);self.assertEqual(r.status,200)
        data=await r.json();self.assertNotIn("answer",data)
        self.assertEqual((await self.request("expedition-vote",{"code":code,"chapter":0,"answer":1},a)).status,400)
        for chapter,answer in enumerate((1,0,2)):
            for token in (a,b):
                r=await self.request("expedition-reveal",{"code":code,"chapter":chapter},token);self.assertEqual(r.status,200)
            for token in (a,b):
                r=await self.request("expedition-vote",{"code":code,"chapter":chapter,"answer":answer},token);self.assertEqual(r.status,200)
            self.assertEqual((await self.request("expedition-vote",{"code":code,"chapter":chapter,"answer":answer},a)).status,400)
        self.assertEqual((await r.json())["state"],"complete")
        self.assertEqual(self.s.passport("a")["expedition_seals"],["Fracture Archivist"])
        self.assertEqual(self.s.passport("b")["points"],0)
        self.members.remove("b")
        self.assertEqual((await self.request("expedition-status",{"code":code},b)).status,403)

    async def test_vault_and_constellation_no_actor_spoof(self):
        a=await self.pair("a");b=await self.pair("b")
        r=await self.request("vault-open",{"dossier":"echo-v1","actor":"b"},a)
        self.assertEqual(r.status,200)
        self.assertIsNone((await r.json())["choices"])
        self.assertEqual((await self.request("vault-answer",{"dossier":"echo-v1","answer":1},a)).status,400)
        self.assertEqual((await self.request("vault-inspect",{"dossier":"echo-v1","exhibit":0},b)).status,400)
        for n in range(4):
            r=await self.request("vault-inspect",{"dossier":"echo-v1","exhibit":n},a);self.assertEqual(r.status,200)
        r=await self.request("vault-answer",{"dossier":"echo-v1","answer":1},a)
        self.assertTrue((await r.json())["correct"])
        r=await self.request("constellation",{},b);data=await r.json()
        self.assertEqual(data["contributors"],1)
        self.assertTrue(data["nodes"][0]["unlocked"])
        self.assertEqual(self.s.passport("b")["vault_seals"],[])
        self.assertEqual(self.s.passport("a")["vault_seals"],["Echo Cartographer"])

    async def test_multiverse_authority_and_comparison(self):
        a=await self.pair("a");b=await self.pair("b")
        runs=[]
        for choices in ((0,0,2),(1,1,1)):
            r=await self.request("multiverse-start",{"world":"blackout-v1","actor":"b"},a)
            self.assertEqual(r.status,200);run=(await r.json())["id"]
            self.assertEqual((await self.request("multiverse-status",{"run":run},b)).status,400)
            for stage,choice in enumerate(choices):
                r=await self.request("multiverse-choice",{"run":run,"stage":stage,"choice":choice},a)
                self.assertEqual(r.status,200)
            runs.append(run)
        r=await self.request("multiverse-compare",{"first":runs[0],"second":runs[1]},a)
        self.assertEqual(r.status,200);self.assertLess((await r.json())["delta"]["evidence"],0)
        self.assertEqual(len(self.s.passport("a")["multiverse_seals"]),1)
        self.assertEqual(self.s.passport("b")["multiverse_seals"],[])

    async def test_oracle_lock_and_private_debrief(self):
        a=await self.pair("a");b=await self.pair("b")
        r=await self.request("oracle-open",{"trial":"probability-v1","actor":"b"},a)
        self.assertEqual(r.status,200);self.assertNotIn("debrief",await r.json())
        self.assertEqual((await self.request("oracle-answer",{"trial":"probability-v1","stage":0,"probability":31},b)).status,400)
        for n,estimate in enumerate((31,64,7,69,70,38)):
            r=await self.request("oracle-answer",{"trial":"probability-v1","stage":n,"probability":estimate},a)
            self.assertEqual(r.status,200)
            if n<5:self.assertNotIn("debrief",await r.json())
            self.assertEqual((await self.request("oracle-answer",{"trial":"probability-v1","stage":n,"probability":100},a)).status,400)
        data=await r.json();self.assertTrue(data["complete"]);self.assertEqual(len(data["debrief"]),6)
        self.assertEqual(self.s.passport("b")["oracle_seals"],[])
        self.assertEqual(len(self.s.passport("a")["oracle_seals"]),1)

    async def test_world_tribunal_support_and_authority(self):
        a=await self.pair("a");b=await self.pair("b")
        self.assertEqual((await self.request("world-support",{"district":"forum"},a)).status,400)
        r=await self.request("world-hearing",{"case":"echo-v1","actor":"b"},a)
        self.assertNotIn("review",await r.json())
        for n,c in enumerate((0,1,2)):
            r=await self.request("world-hearing-choice",{"case":"echo-v1","stage":n,"choice":c},a)
            self.assertEqual(r.status,200)
        self.assertEqual((await r.json())["supported"],3)
        r=await self.request("world-support",{"district":"forum"},a)
        self.assertEqual(r.status,200)
        self.assertEqual((await self.request("world-support",{"district":"forum"},b)).status,400)
        r=await self.request("world-city",{},b);node=next(x for x in (await r.json())["districts"] if x["id"]=="forum")
        self.assertEqual(node["support"],1);self.assertFalse(node["contributed"])
        for forbidden in ("world-event-publish","world-creator-review","world-duel"):
            self.assertEqual((await self.request(forbidden,{},a)).status,404)

    async def test_odyssey_and_relay_member_authority(self):
        a=await self.pair("a");b=await self.pair("b")
        self.assertEqual((await self.request("odyssey-claim",{"chapter":"first-contact"},a)).status,400)
        self.s.submit("a","risk-001-v1",1)
        r=await self.request("odyssey-claim",{"chapter":"first-contact","actor":"b"},a)
        self.assertEqual((await r.json())["claimed"],1)
        r=await self.request("odyssey-hub",{},b);self.assertEqual((await r.json())["claimed"],0)
        self.assertEqual((await self.request("odyssey-open",{"kind":"bayes"},a)).status,400)
        with self.s.tx() as db:
            for actor in ("a","b"):db.execute("INSERT INTO odyssey_seals VALUES(?,?,?)",(actor,"odyssey-v1",1))
        r=await self.request("relay-create",{},a);self.assertEqual(r.status,200);code=(await r.json())["code"]
        self.assertEqual((await self.request("relay-status",{"code":code},b)).status,400)
        r=await self.request("relay-join",{"code":code},b);self.assertEqual(r.status,200)
        self.assertEqual((await self.request("relay-answer",{"code":code,"stage":0,"answer":"1/2"},b)).status,400)
        self.assertEqual((await self.request("relay-close",{"code":code},a)).status,400)
        self.assertEqual((await self.request("relay-close",{"code":code,"confirm":True},a)).status,200)

    async def test_triad_status_and_bonus_not_spoofable(self):
        a=await self.pair("a");b=await self.pair("b")
        r=await self.request("triad-status",{"actor":"b"},a)
        self.assertEqual(r.status,200);self.assertIsNone((await r.json())["award"])
        self.assertEqual((await self.request("triad-dossier",{},a)).status,400)
        for forbidden in ("referral-credit","referral-activate","referral-refresh"):
            self.assertEqual((await self.request(forbidden,{},a)).status,404)
        # Isolate member API from the separately tested referral qualification.
        with self.s.tx() as db:db.execute("INSERT INTO referral_awards VALUES(?,?)",("a",self.s.clock()))
        r=await self.request("triad-status",{},b)
        data=await r.json();self.assertIsNone(data["award"]);self.assertEqual(data["architects"],1)
        self.assertEqual((await self.request("triad-dossier",{"actor":"a"},b)).status,400)
        for stage,choice in enumerate((1,2,0)):
            r=await self.request("triad-answer",{"stage":stage,"choice":choice},a)
            self.assertEqual(r.status,200)
        self.assertEqual((await r.json())["correct"],3)

    async def test_arcade_moves_owner_and_revision(self):
        a=await self.pair("a");b=await self.pair("b")
        r=await self.request("arcade-start",{"game":"circuit-v1","actor":"b"},a)
        self.assertEqual(r.status,200);v=await r.json();id=v["id"]
        self.assertEqual(len(v["cells"]),9)
        self.assertEqual((await self.request("arcade-status",{"run":id},b)).status,400)
        r=await self.request("arcade-move",{"run":id,"revision":0,"move":0},a)
        self.assertEqual(r.status,200);self.assertEqual((await r.json())["revision"],1)
        self.assertEqual((await self.request("arcade-move",{"run":id,"revision":0,"move":0},a)).status,400)
        r=await self.request("arcade-start",{"game":"cipher-v1"},a)
        v=await r.json();self.assertNotIn("secret",v);self.assertNotIn("solution",v)
        self.assertEqual((await self.request("arcade-move",{"run":v["id"],"revision":0,"move":"1111"},a)).status,400)

    async def test_live_world_authenticated_opt_in_and_session_binding(self):
        a=await self.pair("a");b=await self.pair("b")
        self.assertEqual((await self.request("live-create",{"consent":True})).status,401)
        r=await self.request("live-create",{"consent":True,"actor":"b"},a)
        self.assertEqual(r.status,200);v=await r.json();code=v["code"]
        r=await self.request("live-join",{"code":code,"consent":True},b)
        self.assertEqual(r.status,200);self.assertEqual((await r.json())["you"],1)
        self.assertEqual((await self.request("live-step",{"code":code,"revision":0,"move":"E"},a)).status,429)
        # Rate gate precedes external membership lookup; leave/revocation is
        # separately handled by the ordinary logout endpoint.
        self.assertEqual((await self.request("logout",{},a)).status,200)
        self.assertEqual((await self.request("live-snapshot",{"code":code},a)).status,401)

    async def test_foundry_member_submission_no_founder_authority(self):
        a=await self.pair("a");b=await self.pair("b")
        r=await self.request("foundry-submit",{"title":"Browser world","seed":"TEST-01","consent":True,"actor":"b"},a)
        self.assertEqual(r.status,200);v=await r.json()
        self.assertEqual((await (await self.request("foundry-hub",{},b)).json())["mine"],[])
        self.assertEqual((await self.request("foundry-review",{"id":v["id"]},a)).status,404)
        for reviewer in ("1","2"):self.s.foundry_review(reviewer,v["id"],v["digest"],"approve",{"1","2"})
        self.assertEqual((await (await self.request("foundry-hub",{},b)).json())["published"][0]["seed"],"TEST-01")
        self.assertEqual((await self.request("foundry-withdraw",{"id":v["id"],"confirm":True},b)).status,400)
        self.assertEqual((await self.request("foundry-withdraw",{"id":v["id"],"confirm":True},a)).status,200)

    async def test_avatar_authority(self):
        a=await self.pair("a");b=await self.pair("b")
        self.s.submit("a","risk-001-v1",1)
        body={"actor":"b","revision":0,"suit":"aegis","armor":"standard","aura":"none"}
        self.assertEqual((await self.request("avatar-equip",body,b)).status,400)
        self.assertEqual((await self.request("avatar-equip",body,a)).status,200)
        self.assertEqual((await self.request("avatar-equip",body,a)).status,400)
        self.assertEqual((await (await self.request("avatar",{},b)).json())["equipped"]["suit"],"phantom")

    async def test_campus_socket_identity_movement_and_disconnect(self):
        a=await self.pair("a");b=await self.pair("b")
        async with self.client.ws_connect("/campus") as x:
            await x.send_json({"token":a,"code":None,"consent":True})
            first=await x.receive_json(timeout=5);self.assertEqual(first["type"],"welcome")
            async with self.client.ws_connect("/campus") as y:
                await y.send_json({"token":b,"code":first["code"],"consent":True})
                second=await y.receive_json(timeout=5);self.assertEqual(second["you"],1)
                await x.send_json({"seq":0,"mask":8})
                moved=False
                for _ in range(12):
                    snap=await x.receive_json(timeout=2)
                    if len(snap["players"])==2 and snap["players"][0]["x"]>140:
                        moved=True;break
                self.assertTrue(moved)
                self.assertNotIn("actor",str(snap))
                self.assertEqual((await self.request("logout",{},a)).status,200)

    async def test_campus_paused_refuses_socket_and_member_cannot_reopen(self):
        a=await self.pair("a")
        self.s.campus_control("1",{"1","2"},"pause",0)
        self.assertEqual((await self.request("campus-control",{"action":"approve"},a)).status,404)
        async with self.client.ws_connect("/campus") as ws:
            await ws.send_json({"token":a,"code":None,"consent":True})
            msg=await ws.receive(timeout=5)
            from aiohttp import WSMsgType
            self.assertIn(msg.type,(WSMsgType.CLOSE,WSMsgType.CLOSED,WSMsgType.CLOSING))

    async def test_metropolis_has_no_client_completion_authority(self):
        a=await self.pair("a")
        self.assertEqual((await self.request("record-convergence",{"actors":["a","b"]},a)).status,404)
        self.assertEqual((await self.request("metropolis-support",{"district":"convergence"},a)).status,400)
        self.s.record_convergence(("a","b"))
        self.assertEqual((await self.request("metropolis-support",{"district":"convergence","actor":"b"},a)).status,200)
        r=self.s.metropolis("b")
        self.assertFalse(next(x for x in r["districts"] if x["id"]=="convergence")["contributed"])

    async def test_studio_member_cannot_review_or_access_pending_other_map(self):
        a=await self.pair("a");b=await self.pair("b")
        m={"version":"foundry-map-v1","walls":[],"cores":[67],"exit":292}
        r=await self.request("studio-submit",{"title":"Private map","map":m,"consent":True,"actor":"b"},a)
        self.assertEqual(r.status,200);v=await r.json()
        self.assertEqual((await self.request("studio-play",{"id":v["id"]},b)).status,400)
        self.assertEqual((await self.request("studio-review",{"id":v["id"]},a)).status,404)
        for op in ("1","2"):self.s.studio_review(op,v["id"],v["digest"],"approve",{"1","2"})
        self.assertEqual((await (await self.request("studio-play",{"id":v["id"]},b)).json())["map"],m)

    async def test_interrupted_socket_resumes_exact_slot_with_same_session(self):
        import asyncio
        from aiohttp import WSMsgType
        a=await self.pair("a");b=await self.pair("b")
        x=await self.client.ws_connect("/campus")
        await x.send_json({"token":a,"code":None,"consent":True})
        r=await x.receive_json(timeout=5);code=r["code"]
        await x.send_json({"seq":0,"mask":8})
        for _ in range(12):
            r=await x.receive_json(timeout=2)
            if r["ack"]==0 and r["players"][0]["x"]>140:break
        self.assertGreater(r["players"][0]["x"],140)
        await x.send_json({"seq":1,"mask":0})
        for _ in range(12):
            r=await x.receive_json(timeout=2)
            if r["ack"]==1:break
        self.assertEqual(r["ack"],1);pos=r["players"][0]["x"]
        await x.close(code=1001)
        for _ in range(20):
            if self.s._campus_observation[1].get("reserved_slots")==1:break
            await asyncio.sleep(.05)
        self.assertEqual(self.s._campus_observation[1]["reserved_slots"],1)
        async with self.client.ws_connect("/campus") as wrong:
            await wrong.send_json({"token":b,"code":code,"consent":True,"resume":True})
            msg=await wrong.receive(timeout=5)
            self.assertIn(msg.type,(WSMsgType.CLOSE,WSMsgType.CLOSED,WSMsgType.CLOSING))
        async with self.client.ws_connect("/campus") as resumed:
            await resumed.send_json({"token":a,"code":code,"consent":True,"resume":True})
            r=await resumed.receive_json(timeout=5)
            self.assertEqual(r["type"],"welcome");self.assertEqual(r["you"],0)
            self.assertEqual(r["players"][0]["x"],pos);self.assertEqual(r["ack"],-1)
            await resumed.close(code=1000)
    async def test_civic_api_uses_session_actor_and_live_gate(self):
        a=await self.pair("a");b=await self.pair("b")
        body={"chapter":"convergence","stage":0,"choice":2,"actor":"b"}
        self.assertEqual((await self.request("genesis-answer",body,a)).status,400)
        self.s.record_convergence(("a","b"))
        for x in ("a","b"):self.s.metropolis_support(x,"convergence")
        self.assertEqual((await self.request("genesis-answer",body,a)).status,200)
        r=await self.request("genesis-chapter",{"chapter":"convergence"},b)
        self.assertEqual((await r.json())["stage"],0)
