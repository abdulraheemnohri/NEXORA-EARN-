import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import marketing

class MarketingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        self.patches=[patch.object(database,"DB",root/"test.db"),patch.object(database,"DATA",root)]
        for p in self.patches:p.start()
        database.initialize()
    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()
    def test_keyword_and_content_workflow(self):
        keyword=marketing.add_keyword("offline invoice generator","commercial")
        self.assertEqual(keyword["status"],"research")
        item=marketing.create_content("Invoice tool page","landing_page","Draft copy","invoice, offline")
        self.assertEqual(item["status"],"draft")
        self.assertEqual(marketing.update_content_status(item["id"],"approved")["status"],"approved")
    def test_campaign_and_metrics(self):
        campaign=marketing.create_campaign("Launch week","social","Introduce new utility","2026-12-10","2026-12-17")
        self.assertEqual(campaign["status"],"draft")
        metric=marketing.record_campaign_metrics(campaign["id"],1000,80,8,500,2500)
        self.assertEqual(metric["clicks"],80)
        self.assertEqual(marketing.update_campaign_status(campaign["id"],"active")["status"],"active")
    def test_validation(self):
        with self.assertRaises(ValueError): marketing.add_keyword("")
        with self.assertRaises(ValueError): marketing.create_content("Bad","unknown")
        with self.assertRaises(ValueError): marketing.create_campaign("Wrong","email",start_date="2026-12-20",end_date="2026-12-01")
        with self.assertRaises(FileNotFoundError): marketing.record_campaign_metrics(999)
if __name__=="__main__": unittest.main()
