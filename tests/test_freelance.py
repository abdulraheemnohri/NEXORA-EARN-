import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import database
from modules import freelance

class FreelanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db_patch = patch.object(database, "DB", root / "test.db")
        self.data_patch = patch.object(database, "DATA", root)
        self.db_patch.start()
        self.data_patch.start()
        database.initialize()

    def tearDown(self):
        patch.stopall()
        self.tmp.cleanup()

    def test_lead_proposal_and_project_pipeline(self):
        lead = freelance.create_lead("Client A", "Referral", "Website", "Small business site")
        self.assertEqual(lead["status"], "new")
        proposal = freelance.create_proposal(lead["id"], scope="Five-page responsive website", price=25000)
        self.assertEqual(proposal["status"], "draft")
        self.assertEqual(freelance.get_lead(lead["id"])["status"], "proposal")
        project = freelance.create_project(lead["id"])
        self.assertEqual(project["status"], "planned")
        self.assertEqual(len(project["tasks"]), 6)
        self.assertEqual(freelance.get_lead(lead["id"])["status"], "won")

    def test_task_status_and_project_status(self):
        lead = freelance.create_lead("Client B")
        project = freelance.create_project(lead["id"])
        task = project["tasks"][0]
        updated = freelance.update_project_task(task["id"], "done")
        self.assertEqual(updated["tasks"][0]["status"], "done")
        updated = freelance.update_project_status(project["id"], "active")
        self.assertEqual(updated["status"], "active")

    def test_invalid_inputs_and_missing_lead(self):
        with self.assertRaises(ValueError):
            freelance.create_lead("")
        with self.assertRaises(ValueError):
            freelance.update_lead_status(1, "made_up")
        with self.assertRaises(FileNotFoundError):
            freelance.create_proposal(999, scope="Scope")

if __name__ == "__main__":
    unittest.main()
