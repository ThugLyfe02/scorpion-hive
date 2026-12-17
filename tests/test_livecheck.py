import unittest
from hive.livecheck import APP,check

class LiveCheckTests(unittest.TestCase):
    def test_wrong_identity_stops(self):
        calls=[]
        def fetch(path):
            calls.append(path);return {"id":"other","bot":True}
        result=check({"DISCORD_GUILD_ID":"123456789012345678","HIVE_OPERATOR_IDS":"223456789012345678"},fetch)
        self.assertFalse(result["correct_bot_application"])
        self.assertEqual(calls,["users/@me"])
    def test_valid_bot_and_commands(self):
        guild="123456789012345678";operator="223456789012345678"
        paths={"users/@me":{"id":APP,"bot":True},"guilds/"+guild:{"id":guild},
               "guilds/"+guild+"/members/"+operator:{"user":{"id":operator,"bot":False}},
               "applications/"+APP+"/guilds/"+guild+"/commands":[{"name":n} for n in ("hive-status","hive-propose","hive-cancel","hive-pause")]}
        self.assertTrue(all(check({"DISCORD_GUILD_ID":guild,"HIVE_OPERATOR_IDS":operator},paths.__getitem__).values()))
        self.assertFalse(check({"DISCORD_GUILD_ID":guild,"HIVE_OPERATOR_IDS":operator,"HIVE_COMMUNITY_ENABLED":"true"},paths.__getitem__)["required_guild_commands"])
