import tempfile
import unittest
from pathlib import Path
from hive.doctor import report

class DoctorTests(unittest.TestCase):
    def test_missing_credentials(self):
        checks=report({})
        self.assertFalse(checks["discord_token_present"])
        self.assertFalse(checks["operator_ids_format"])

    def test_offline_config(self):
        with tempfile.TemporaryDirectory() as d:
            env={"DISCORD_BOT_TOKEN":"test-only","DISCORD_GUILD_ID":"123456789012345678",
                 "HIVE_OPERATOR_IDS":"123456789012345678","HIVE_DB_PATH":str(Path(d)/"db")}
            self.assertTrue(all(report(env).values()))
            env["HIVE_GROK_ENABLED"]="true"
            self.assertFalse(report(env)["grok_configuration"])
            self.assertFalse(report(env)["grok_requires_community"])
