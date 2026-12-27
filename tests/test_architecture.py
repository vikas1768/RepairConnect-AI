"""Compare simulator events with the normal graph results, without remote calls."""
import unittest

from dashboard_views import architecture
from repairconnect.workflow import CASES, run_batch, run_case


class SimulatorTests(unittest.TestCase):
    def test_stream_matches_invoke(self):
        for i, case in enumerate(CASES):
            with self.subTest(scenario=case[0]):
                events = []
                actual, expected, plan = run_case(i, on_step=lambda v, node: events.append(node))
                original, _, original_plan = run_case(i)
                self.assertEqual(plan.snapshot(), original_plan.snapshot())
                self.assertEqual(actual | {"run_id": None}, original | {"run_id": None})
                route = ["calling_agent"]
                if i >= 2:
                    route.append("detail_agent")
                route.append("decision_agent")
                if expected == "HUMAN_HANDOFF":
                    route.append("human_handoff")
                self.assertEqual(events, route)

    def test_batch_routes(self):
        events = []
        results, _ = run_batch(on_step=lambda v, node: events.append((v, node)))
        self.assertEqual(len(results), 10)
        for row in results:
            view = architecture(row, "rules", False, None, False)
            steps = [node for visit, node in events if visit == row["visit_id"]]
            self.assertEqual("Skipped" in view, "detail_agent" not in steps)
            self.assertEqual("review-route" in view, "human_handoff" in steps)
            self.assertEqual("No match" in view, bool(row.get("rag_unknown")))
            self.assertIn("In memory", view)
            self.assertIn("Tracing off", view)
            self.assertIn("Not used", view)