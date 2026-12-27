import unittest
from repairconnect.workflow import run_case,run_batch,CASES,run_reference
from repairconnect.domain import Schedule
class LogicTests(unittest.TestCase):
    def test_all_mandatory(self):
        for i,c in enumerate(CASES):
            with self.subTest(case=c[0]):
                r,e,s=run_case(i,engine="reference")
                self.assertEqual(r["outcome"],e)
                self.assert_unique(s)
    def assert_unique(self,s):
        slots=[(v.technician,v.slot) for v in s.visits.values() if v.status!="CANCELLED"]
        self.assertEqual(len(slots),len(set(slots)))
    def test_batch(self):
        r,s=run_batch(engine="reference"); self.assertEqual(len(r),10); self.assert_unique(s)
        self.assertEqual(len(s.waiting),3)
    def test_waiting_fifo(self):
        r,e,s=run_case(2,engine="reference")
        self.assertEqual(s.visits["W01"].slot,"11:00"); self.assertEqual(s.waiting[0],"W02")
    def test_opt_out_retained(self):
        r,e,s=run_case(7,engine="reference"); self.assertTrue(s.visits["V02"].dnc)
    def test_reschedule(self):
        s=Schedule()
        r=run_reference(s,{"visit_id":"V01","key":"3","reply":"problem: fridge; landmark: school; slot: 16:00"})
        self.assertEqual(r["outcome"],"RESCHEDULED"); self.assert_unique(s)
    def test_hindi(self):
        s=Schedule()
        r=run_reference(s,{"visit_id":"V01","key":"1","reply":"समस्या: फ्रिज ठंडा नहीं; पता: स्कूल; समय: 09:00"})
        self.assertEqual(r["outcome"],"CONFIRMED")
    def test_repeat_cancel(self):
        s=Schedule(); st={"visit_id":"V01","key":"2"}
        run_reference(s,st); run_reference(s,st)
        self.assertEqual(len(s.waiting),3); self.assert_unique(s)
    def test_grounded_faq(self):
        s=Schedule();r=run_reference(s,{"visit_id":"V01","key":"1","reply":"problem: fridge; landmark: school; slot: 09:00","question":"What is the inspection fee?"})
        self.assertIn("250",r["rag_answer"]); self.assertEqual(r["outcome"],"CONFIRMED")
    def test_graph(self):
        try: import langgraph
        except ImportError: self.skipTest("LangGraph not installed")
        for i in range(8):
            r,e,s=run_case(i); self.assertEqual(r["outcome"],e); self.assert_unique(s)
if __name__=="__main__":unittest.main()
