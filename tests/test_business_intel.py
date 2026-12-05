import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import business_intel

class BusinessIntelTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        root=Path(self.tmp.name)
        self.patches=[patch.object(database,"DB",root/"test.db"),patch.object(database,"DATA",root)]
        for p in self.patches:p.start()
        database.initialize()
    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()
    def test_opportunity_score_and_evidence(self):
        item=business_intel.create_opportunity("Offline invoice app","Small shops","Need invoices without internet",demand=5,pain=4,differentiation=4,feasibility=5,monetization=3)
        self.assertEqual(item["score"],86.0)
        source=business_intel.create_source(item["id"],"Interview notes","customer_interview","Three shop owners described this issue.",confidence=4)
        self.assertEqual(source["opportunity_id"],item["id"])
        self.assertEqual(business_intel.get_opportunity(item["id"])["source_count"],1)
    def test_competitor_and_feedback(self):
        item=business_intel.create_opportunity("Tool","Freelancers","Manual work")
        business_intel.create_competitor(item["id"],"Existing tool","Cloud-based",price=10,currency="USD",gaps="Offline unavailable")
        feedback=business_intel.create_feedback(item["id"],5,"Would use an offline option","Freelancer")
        self.assertEqual(feedback["rating"],5)
        self.assertEqual(business_intel.get_opportunity(item["id"])["average_rating"],5.0)
    def test_profitability_math(self):
        result=business_intel.profitability("Template",1000,300,14000,20,"PKR")
        self.assertEqual(result["revenue"],20000)
        self.assertEqual(result["gross_margin_percent"],70.0)
        self.assertEqual(result["break_even_units"],20)
        self.assertEqual(result["estimated_profit"],0)
    def test_validation(self):
        with self.assertRaises(ValueError): business_intel.create_opportunity("","","")
        with self.assertRaises(ValueError): business_intel.create_opportunity("X","Y","Z",demand=6)
        with self.assertRaises(FileNotFoundError): business_intel.create_source(99,"Source","other","Notes")
        with self.assertRaises(ValueError): business_intel.profitability("X",0,1,1,1)
        with self.assertRaises(ValueError): business_intel.create_feedback(1,9,"bad")
    def test_csv_export(self):
        business_intel.create_opportunity("A","B","C")
        self.assertIn("average_rating",business_intel.export_report_csv())

if __name__=="__main__": unittest.main()
