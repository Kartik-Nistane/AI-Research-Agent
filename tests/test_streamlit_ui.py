import unittest
from unittest.mock import patch

import app


class FakeNodeGraph:
    def __init__(self):
        self.calls = []

    def stream(self, initial_state, stream_mode="values"):
        self.calls.append((initial_state, stream_mode))
        yield {"planner": {"research_notes": ["plan created"], "search_queries": ["ai"]}}
        yield {"search": {"sources": [{"title": "Example", "url": "https://example.com"}]}}
        yield {"analyze": {"key_insights": ["insight 1"]}}
        yield {"synthesize": {"final_answer": "done"}}
        yield {"end": {"is_complete": True}}


class StreamlitUiTests(unittest.TestCase):
    def test_stream_research_emits_node_updates(self):
        fake_graph = FakeNodeGraph()

        with patch.object(app, "build_research_graph", return_value=fake_graph):
            events = list(app.stream_research("What is AI?"))

        self.assertTrue(events)
        self.assertEqual(events[0]["node"], "planner")
        self.assertEqual(events[-1]["node"], "end")
        self.assertIn("research_notes", events[0]["state"])


if __name__ == "__main__":
    unittest.main()
