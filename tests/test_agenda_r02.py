import json,hashlib,tempfile,unittest
from pathlib import Path
from quiron.core import Lab,COMP,fixture_answer,hashof

D="2026-01-01"
class AgendaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"lab.sqlite"
        self.lab=Lab(self.path);self.p=self.lab.create("adaptive",True)
    def tearDown(self):self.tmp.cleanup()
    def complete(self,c,day=D,correct=True):
        t=self.lab.issue(self.p,c,day)
        self.lab.answer(self.p,t["id"],fixture_answer(self.path,t["id"])+(not correct))
        return t
    def ready(self,c="place"):
        for _ in range(4):self.complete(c)
    def agenda(self,day=D):return self.lab.review_agenda(self.p,day)
    def state(self,a,c):return next(x for x in a["items"] if x["competence"]==c)
    def test_empty(self):
        a=self.agenda();self.assertIsNone(a["recommendation"])
        self.assertEqual(self.state(a,"place")["state"],"no_schedule")
        self.assertEqual(self.state(a,"ratio")["blockedBy"],"place")
    def test_dates(self):
        self.ready()
        for day,status,delta in [(D,"future",1),("2026-01-02","due",0),("2026-01-03","overdue",-1)]:
            a=self.agenda(day);s=self.state(a,"place")
            self.assertEqual((s["state"],s["daysUntilReview"]),(status,delta))
            self.assertEqual(a["recommendation"]["action"],"retention")
        self.assertEqual(self.agenda()["recommendation"]["day"],"2026-01-02")
    def test_immutable_and_receipt(self):
        self.ready();before=self.path.read_bytes();a=self.agenda()
        self.assertEqual(a,self.agenda());self.assertEqual(before,self.path.read_bytes())
        self.assertEqual(a["receiptSha256"],hashof({k:v for k,v in a.items() if k!="receiptSha256"}))
        self.assertNotIn(self.p,json.dumps(a));self.assertFalse(a["diagnostic"])
        self.assertFalse(a["transferAuthorized"]);self.assertTrue(a["readOnly"])
    def test_resume_before_future(self):
        self.ready();t=self.lab.issue(self.p,"place","2026-01-02")
        a=self.agenda("2026-01-10");r=a["recommendation"]
        self.assertEqual((r["action"],r["competence"],r["day"]),("resume","place","2026-01-02"))
        self.assertNotIn(t["id"],json.dumps(a));self.assertEqual(t,self.lab.issue(self.p,"place","2026-01-02"))
    def test_remediation_and_transitive(self):
        for c in COMP:self.ready(c)
        self.complete("place","2026-01-02",False)
        a=self.agenda("2026-01-02")
        self.assertEqual(a["recommendation"]["competence"],"place")
        self.assertEqual(self.state(a,"ratio")["blockedBy"],"place")
        self.assertEqual(self.lab.select(self.p,"ratio","2026-01-02")["competence"],"place")
        with self.assertRaises(ValueError):self.lab.issue(self.p,"ratio","2026-01-02")
    def test_earliest_due(self):
        for c in COMP:self.ready(c)
        self.complete("place","2026-01-02")
        a=self.agenda("2026-01-03")
        self.assertEqual(a["recommendation"]["competence"],"ratio")
        self.assertEqual(self.state(a,"place")["state"],"future")
    def test_revoke_and_clock(self):
        self.complete("place","2026-01-02")
        with self.assertRaises(ValueError):self.agenda(D)
        self.lab.revoke(self.p)
        with self.assertRaises(ValueError):self.agenda("2026-01-02")
    def test_invalid_date(self):
        with self.assertRaises(ValueError):self.agenda("2026-02-31")
if __name__=="__main__":unittest.main()
