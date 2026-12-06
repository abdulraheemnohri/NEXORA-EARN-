import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import database
from modules import settings


class SettingsAndToolsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        self.db_patch=patch.object(database,"DB",root/"nexora.db")
        self.data_patch=patch.object(database,"DATA",root)
        self.db_patch.start(); self.data_patch.start()
        database.initialize()
        settings.initialize_settings()

    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()

    def test_defaults_and_persistence(self):
        values=settings.get_settings()
        self.assertEqual(values["default_currency"],"PKR")
        self.assertEqual(values["timezone"],"Asia/Karachi")
        settings.update_settings({"business_name":"Raheem Tools","default_currency":"USD"})
        self.assertEqual(settings.get_settings()["business_name"],"Raheem Tools")
        self.assertEqual(settings.get_settings()["default_currency"],"USD")

    def test_rejects_unknown_or_invalid_settings(self):
        with self.assertRaises(ValueError):
            settings.update_settings({"unknown_setting":"x"})
        with self.assertRaises(ValueError):
            settings.update_settings({"default_currency":"XYZ"})
        with self.assertRaises(ValueError):
            settings.update_settings({"confirm_external_actions":"yes"})

    def test_reset_returns_defaults(self):
        settings.update_settings({"business_name":"Temporary"})
        result=settings.reset_settings()
        self.assertEqual(result["business_name"],"")

    def test_tool_registry_blocks_unimplemented_and_requires_local_ai_setting(self):
        self.assertTrue(settings.tool_is_enabled("pricing-calculator"))
        with self.assertRaises(ValueError):
            settings.set_tool_enabled("payment-processor",True)
        with self.assertRaises(ValueError):
            settings.set_tool_enabled("local-ai-draft",True)
        settings.update_settings({"local_ai_enabled":True})
        self.assertTrue(settings.set_tool_enabled("local-ai-draft",True)["enabled"])
        self.assertFalse(settings.set_tool_enabled("pricing-calculator",False)["enabled"])
        with self.assertRaises(ValueError):
            settings.require_tool_enabled("pricing-calculator")

    def test_tool_ids_are_allowlisted(self):
        with self.assertRaises(ValueError):
            settings.set_tool_enabled("run-arbitrary-shell",True)


if __name__=="__main__":
    unittest.main()
