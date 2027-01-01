import tempfile, unittest,json, sqlite3
from pathlib import Path
from quiron.core import Lab,COMP,fixture_answer,compare_synthetic,make_item
DAY="2026-01-01"
class TestLab(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"lab.sqlite";self.lab=Lab(self.path);self.p=self.lab.create("adaptive",True)
    def tearDown(self):self.tmp.cleanup()
    def issue(self,c="place",d=DAY):return self.lab.issue(self.p,c,d)
    def answer(self,t,correct=True):return self.lab.answer(self.p,t["id"],fixture_answer(self.path,t["id"])+(0 if correct else 1))
    def ready(self):
        for _ in range(3):self.answer(self.issue())
    def test_consent(self):
        with self.assertRaises(ValueError):self.lab.create("adaptive",False)
        with self.assertRaises(ValueError):self.lab.create("adaptive",True,False)
    def test_no_evidence(self):
        st=self.lab.status(self.p)[0];self.assertFalse(st["ready"]);self.assertFalse(st["labCriterion"]);self.assertEqual(self.lab.select(self.p,"place",DAY)["action"],"baseline")
    def test_prerequisite(self):
        self.assertEqual(self.lab.select(self.p,"sum",DAY)["competence"],"place")
        with self.assertRaises(ValueError):self.issue("sum")
        self.ready();self.assertEqual(self.lab.select(self.p,"sum",DAY)["action"],"baseline")
    def test_separate_baseline(self):
        t=self.issue();self.assertEqual(t["role"],"baseline");self.answer(t);r=self.lab.status(self.p)[0];self.assertEqual(r["trainAttempts"],0);self.assertEqual(r["baselineCorrect"],1);self.assertFalse(r["ready"])
    def test_answer_not_revealed(self):
        t=self.issue();self.assertNotIn("answer",t);self.assertNotIn("explanation",t)
    def test_baseline_no_hint(self):
        t=self.issue()
        with self.assertRaises(ValueError):self.lab.hint(self.p,t["id"])
    def test_idempotent_open(self):self.assertEqual(self.issue(),self.issue())
    def test_open_switch(self):
        self.issue()
        with self.assertRaises(ValueError):self.lab.issue(self.p,"place","2026-01-02")
    def test_wrong_answer_adapts(self):
        self.answer(self.issue());t=self.issue();self.answer(t,False);self.assertEqual(self.lab.select(self.p,"place",DAY)["strategy"],"worked")
    def test_assisted_not_credited(self):
        self.answer(self.issue());t=self.issue();self.lab.hint(self.p,t["id"]);self.answer(t);st=self.lab.status(self.p)[0];self.assertEqual(st["trainUnaidedCorrect"],0);self.assertEqual(st["trainAssisted"],1);self.assertEqual(self.lab.select(self.p,"place",DAY)["strategy"],"explanation")
    def test_novel_transfer(self):
        self.ready();t=self.issue();self.assertEqual(t["role"],"transfer")
        with self.assertRaises(ValueError):self.lab.hint(self.p,t["id"])
        self.answer(t);st=self.lab.status(self.p)[0];self.assertTrue(st["transferObserved"]);self.assertFalse(st["labCriterion"]);self.assertEqual(st["trainAttempts"],2)
    def test_wrong_transfer_remediation(self):
        self.ready();self.answer(self.issue(),False);s=self.lab.select(self.p,"place",DAY);self.assertEqual(s["action"],"train");self.assertEqual(s["strategy"],"worked")
    def test_retention_schedule(self):
        self.ready();self.answer(self.issue());s=self.lab.status(self.p)[0];self.assertEqual(s["nextReview"],"2026-01-02")
        t=self.issue(d="2026-01-02");self.assertEqual(t["role"],"retention")
        with self.assertRaises(ValueError):self.lab.hint(self.p,t["id"])
        self.answer(t);s=self.lab.status(self.p)[0];self.assertTrue(s["labCriterion"]);self.assertEqual(s["nextReview"],"2026-01-05")
    def test_retention_failure(self):
        self.ready();self.answer(self.issue());t=self.issue(d="2026-01-02");self.answer(t,False);s=self.lab.status(self.p)[0];self.assertFalse(s["retainedObserved"]);self.assertEqual(s["nextReview"],"2026-01-03");self.assertEqual(self.lab.select(self.p,"place","2026-01-02")["strategy"],"worked")
    def test_clock(self):
        t=self.issue(d="2026-01-02");self.answer(t)
        with self.assertRaises(ValueError):self.issue(d=DAY)
    def test_duplicate_answer(self):
        t=self.issue();self.answer(t)
        with self.assertRaises(ValueError):self.answer(t)
    def test_wrong_profile(self):
        t=self.issue();p2=self.lab.create("fixed",True)
        with self.assertRaises(ValueError):self.lab.answer(p2,t["id"],2)
    def test_revocation(self):
        t=self.issue();self.lab.revoke(self.p)
        with self.assertRaises(ValueError):self.lab.status(self.p)
        with self.assertRaises(ValueError):self.answer(t)
        self.assertEqual(self.lab.profiles(),[])
    def test_invalid_answers(self):
        t=self.issue()
        for v in (True,"2",2.0,1000001):
            with self.assertRaises(ValueError):self.lab.answer(self.p,t["id"],v)
    def test_fixed_vs_adapt(self):
        r=compare_synthetic(self.lab);a=r["result"]["adaptive"]["trace"];b=r["result"]["fixed"]["trace"]
        self.assertEqual([x["correct"] for x in a],[x["correct"] for x in b]);self.assertNotEqual([x["strategy"] for x in a],[x["strategy"] for x in b]);self.assertEqual(a[-1]["role"],"transfer");self.assertFalse(r["efficacyClaim"])
    def test_item_novelty(self):
        for c in COMP:
            sig=[make_item(c,r,n)["signature"] for r in ("baseline","train","retention","transfer") for n in range(1,101)]
            self.assertEqual(len(sig),len(set(sig)))
    def test_aggregates(self):
        self.ready();r=self.lab.aggregate(self.p);s=json.dumps(r);self.assertNotIn(self.p,s);self.assertNotIn("ticket",s);self.assertNotIn("prompt",s);self.assertFalse(r["diagnostic"]);self.assertFalse(r["transferAuthorized"])
    def test_curriculum_three_competences(self):
        for c,d in (("place",DAY),("sum",DAY),("ratio",DAY)):
            for _ in range(3):self.answer(self.issue(c,d))
            t=self.issue(c,d);self.assertEqual(t["role"],"transfer");self.answer(t)
        for c in COMP:
            t=self.issue(c,"2026-01-02");self.assertEqual(t["role"],"retention");self.answer(t)
        self.assertTrue(all(r["labCriterion"] for r in self.lab.status(self.p)))
    def test_parallel_single_receipt(self):
        from concurrent.futures import ThreadPoolExecutor
        t=self.issue();a=fixture_answer(self.path,t["id"])
        def f(_):
            try:self.lab.answer(self.p,t["id"],a);return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(f,range(2)))
        self.assertEqual(results.count(True),1);self.assertEqual(self.lab.status(self.p)[0]["baselineAttempts"],1)
    def test_persistence(self):
        self.ready();l=Lab(self.path);self.assertTrue(l.status(self.p)[0]["ready"])
    def test_unseen_recovery(self):
        t=self.issue();self.assertEqual(Lab(self.path).issue(self.p,"place",DAY),t);self.answer(t);self.assertNotEqual(self.issue()["signature"],t["signature"])
if __name__=="__main__":unittest.main(verbosity=2)

