import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import finance

class FinanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        self.patches=[patch.object(database,"DB",root/"test.db"),patch.object(database,"DATA",root)]
        for p in self.patches:p.start()
        database.initialize()
    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()
    def test_multicurrency_ledger_and_reports(self):
        finance.create_transaction("sale",100,"USD","ORD-1")
        finance.create_transaction("fee",5,"USD")
        finance.create_transaction("donation",5000,"PKR")
        finance.create_transaction("payout",20,"USD")
        reports={x["currency"]:x for x in finance.report_by_currency()}
        self.assertEqual(reports["USD"]["net_before_payout"],95)
        self.assertEqual(reports["USD"]["cash_after_payout"],75)
        self.assertEqual(reports["PKR"]["donation"],5000)
        self.assertEqual(len(finance.monthly_report()),4)
    def test_donation_campaign_goal_and_transaction(self):
        campaign=finance.create_donation_campaign("Support development",1000,"PKR",provider="github_sponsors")
        self.assertEqual(campaign["status"],"draft")
        finance.update_donation_campaign(campaign["id"],"active")
        finance.create_transaction("donation",250,"PKR","DON-1",campaign_id=campaign["id"])
        refreshed=finance.get_donation_campaign(campaign["id"])
        self.assertEqual(refreshed["raised"],250)
        self.assertEqual(refreshed["remaining"],750)
    def test_validation_and_export(self):
        with self.assertRaises(ValueError): finance.create_transaction("sale",-1)
        with self.assertRaises(ValueError): finance.create_transaction("sale",5,"XYZ")
        with self.assertRaises(ValueError): finance.create_donation_campaign("x",0)
        with self.assertRaises(ValueError): finance.create_donation_campaign("x",10,url="http://unsafe.test")
        finance.create_transaction("expense",10,"PKR",occurred_at="2026-12-01")
        self.assertIn("expense",finance.export_transactions_csv())
    def test_missing_campaign_rejected(self):
        with self.assertRaises(FileNotFoundError):
            finance.create_transaction("donation",10,campaign_id=999)

if __name__=="__main__": unittest.main()
