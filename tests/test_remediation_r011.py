import tempfile,unittest
from pathlib import Path
from quiron.core import Lab,fixture_answer
class Remediation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"lab.sqlite";self.lab=Lab(self.path);self.p=self.lab.create("adaptive",True)
    def tearDown(self):self.tmp.cleanup()
    def do(self,day="2026-01-01",good=True,hint=False,c="place"):
        t=self.lab.issue(self.p,c,day)
        if hint:self.lab.hint(self.p,t["id"])
        r=self.lab.answer(self.p,t["id"],fixture_answer(self.path,t["id"])+(not good))
        return t,r
    def ready(self):
        for _ in range(3):self.do()
    def test_failure_due_requires_remediation(self):
        self.ready();self.do()
        t,r=self.do("2026-01-02",False);self.assertEqual(t["role"],"retention");self.assertTrue(r["status"]["remediationPending"])
        self.assertEqual(self.lab.select(self.p,"place","2026-01-03")["action"],"train")
        t,r=self.do("2026-01-03",hint=True);self.assertEqual(t["role"],"train");self.assertTrue(r["status"]["remediationPending"])
        t,r=self.do("2026-01-03",False);self.assertTrue(r["status"]["remediationPending"])
        t,r=self.do("2026-01-03");self.assertFalse(r["status"]["remediationPending"]);self.assertTrue(r["status"]["ready"])
        t,r=self.do("2026-01-03");self.assertEqual(t["role"],"retention");self.assertTrue(r["status"]["labCriterion"])
    def test_transfer_fail_due_requires_remediation(self):
        self.ready();t,r=self.do(good=False);self.assertEqual(t["role"],"transfer");self.assertFalse(r["status"]["ready"])
        self.assertEqual(self.lab.select(self.p,"place","2026-01-02")["action"],"train")
    def test_plan_clock_global(self):
        self.ready();self.do("2026-01-03")
        with self.assertRaises(ValueError):self.lab.select(self.p,"sum","2026-01-01")
    def test_plan_pending_consistent(self):
        t=self.lab.issue(self.p,"place","2026-01-01")
        self.assertEqual(self.lab.select(self.p,"place","2026-01-01")["action"],t["role"])
        with self.assertRaises(ValueError):self.lab.select(self.p,"sum","2026-01-01")
        with self.assertRaises(ValueError):self.lab.select(self.p,"place","2026-01-02")
    def test_reopen_pending_remediation(self):
        self.ready();self.do(good=False)
        self.assertTrue(Lab(self.path).status(self.p)[0]["remediationPending"])
        self.assertEqual(Lab(self.path).select(self.p,"place","2026-01-02")["action"],"train")
