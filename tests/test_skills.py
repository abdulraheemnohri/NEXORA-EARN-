import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from core import database
from modules import skills

class SkillsTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();root=Path(self.tmp.name)
  self.ps=[patch.object(database,"DB",root/"db.sqlite"),patch.object(database,"DATA",root)]
  for p in self.ps:p.start()
  database.initialize();skills.initialize_skills()
 def tearDown(self):patch.stopall();self.tmp.cleanup()
 def test_seed_catalog_and_enable_disable(self):
  items=skills.list_skills();self.assertEqual(len(items),6);self.assertTrue(items[0]["enabled"])
  skills.set_skill_enabled(items[0]["id"],False)
  with self.assertRaises(ValueError):skills.run_skill(items[0]["id"],{"product_name":"X"})
  skills.set_skill_enabled(items[0]["id"],True)
 def test_launch_skill_records_run_and_review(self):
  result=skills.run_skill("product-launch-plan",{"product_name":"Tool","audience":"indie devs","problem":"slow workflow","offer":"automation","channel":"GitHub"})
  self.assertTrue(result["requires_review"]);self.assertIn("Launch checklist",result["result"]["draft"])
  self.assertEqual(len(skills.list_skill_runs()),1)
 def test_pricing_math(self):
  r=skills.run_skill("pricing-break-even",{"price":100,"unit_cost":40,"fixed_cost":600,"expected_units":20})["result"]
  self.assertEqual(r["estimated_profit"],600);self.assertEqual(r["break_even_units"],10)
 def test_rejects_bad_inputs(self):
  with self.assertRaises(ValueError):skills.run_skill("seo-metadata-draft",{})
  with self.assertRaises(ValueError):skills.run_skill("pricing-break-even",{"price":-1})
  with self.assertRaises(ValueError):skills.run_skill("not-a-skill",{})
if __name__=="__main__":unittest.main()
