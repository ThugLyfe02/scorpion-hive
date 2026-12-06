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
