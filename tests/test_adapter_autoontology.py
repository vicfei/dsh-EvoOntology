"""Offline checks for quote provenance on the trip back to dsh-auto-ontology."""
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adapter_autoontology as adapter


class ChunkIdTest(unittest.TestCase):
    def setUp(self):
        self.term = {"id": "t", "domain": "d", "name": "Y", "ontology_type": "tool",
                     "evidence": [{"quote": "Y appears here.", "source": "a", "chunk_id": "c1"},
                                  {"quote": "Y is a metric.", "source": "b", "chunk_id": "c2"},
                                  {"quote": "Y is listed.", "source": "c"}]}

    def propose(self, quote):
        model = Mock()
        model.complete.return_value = ({"type": "metric", "quote": quote, "chunk_id": "invented"}, {})
        model.is_verbatim.side_effect = lambda q, t: " ".join(q.split()) in " ".join(t.split())
        return adapter._propose(self.term, [{"name": "metric", "desc": ""}], model, "fake",
                                {"calls": 0, "in": 0, "out": 0})

    def test_proposal_uses_the_matched_quote_for_both_doc_and_chunk(self):
        for quote, expected in (("Y is a metric.", "ok"), ("Y  is a metric.", "snapped")):
            with self.subTest(quote=quote):
                status, p = self.propose(quote)
                self.assertEqual(status, expected)
                self.assertEqual((p["quote"], p["doc"], p.get("chunk_id")), ("Y is a metric.", "b", "c2"))

    def test_retype_keeps_each_chunk_with_its_quote(self):
        proposal = {"quote": "Y is a metric.", "doc": "b", "chunk_id": "c2", "to_type": "metric"}
        term = adapter.retype(self.term, proposal, "fake")
        judged, other, plain = term["evidence"]
        self.assertEqual((judged["quote"], judged.get("chunk_id")), ("Y is a metric.", "c2"))
        self.assertEqual((other["quote"], other.get("chunk_id")), ("Y appears here.", "c1"))
        self.assertNotIn("chunk_id", plain)

    def test_document_only_quote_does_not_borrow_a_chunk(self):
        _, p = self.propose("Y is listed.")
        self.assertNotIn("chunk_id", p)
        self.assertNotIn("chunk_id", adapter.retype(self.term, p, "fake")["evidence"][0])


if __name__ == "__main__":
    unittest.main()
