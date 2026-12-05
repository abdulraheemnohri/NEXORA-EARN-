import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import growth

class GrowthTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        self.patches=[patch.object(database,"DB",root/"test.db"),patch.object(database,"DATA",root)]
        for p in self.patches:p.start()
        database.initialize()
    def tearDown(self):
        patch.stopall(); self.tmp.cleanup()
    def test_launch_checklist(self):
        x=growth.create_launch("Launch v1","Invoice app",launch_date="2026-12-10")
        self.assertEqual(len(x["checklist"]),6)
        y=growth.set_checklist_item(x["id"],0,True)
        self.assertTrue(y["checklist"][0].startswith("[x]"))
    def test_funnel_and_stage_validation(self):
        lead=growth.capture_lead("Test buyer","buyer@example.test",consent=True)
        self.assertEqual(growth.funnel_report()["stages"]["new"],1)
        growth.set_lead_stage(lead["id"],"customer")
        self.assertEqual(growth.funnel_report()["conversion_percent"],100.0)
        with self.assertRaises(ValueError):growth.set_lead_stage(lead["id"],"spam")
    def test_email_draft_never_sends(self):
        draft=growth.create_email_draft("Welcome","Draft body")
        self.assertEqual(draft["status"],"draft")
        self.assertNotIn("sent",draft)
    def test_support_ticket(self):
        t=growth.create_ticket("Cannot install","Installer exits",priority="high")
        self.assertEqual(growth.set_ticket_status(t["id"],"resolved")["status"],"resolved")
    def test_channel_validation(self):
        c=growth.add_channel("Example","https://example.org","unknown")
        self.assertEqual(c["cost"],"unknown")
        with self.assertRaises(ValueError):growth.add_channel("Bad","http://example.org")
    def test_validation(self):
        with self.assertRaises(ValueError):growth.capture_lead("","","")
        with self.assertRaises(FileNotFoundError):growth.create_email_draft("x","y",campaign_id=99)

if __name__=="__main__":unittest.main()
