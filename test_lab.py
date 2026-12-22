import subprocess
import sys
import unittest

from run import ROOT, Search, audit, load, report, retrieval_metrics

DOCS, CASES, ANSWERS = load()


class SearchTests(unittest.TestCase):
    def test_full_index_and_published_queries(self):
        self.assertEqual((len(DOCS), len(CASES)), (10, 16))
        for improved, recall, mrr, full, empty in [
            (False, 7.5 / 12, 8 / 12, 7, 1),
            (True, 11 / 12, 11 / 12, 11, 2),
        ]:
            engine = Search(DOCS, improved)
            hits = {c["id"]: engine.rank(c["question"]) for c in CASES}
            result = retrieval_metrics(CASES, hits)
            self.assertEqual((result["answerable"], result["negative"]), (12, 4))
            self.assertAlmostEqual(result["recall"], recall)
            self.assertAlmostEqual(result["rr"], mrr)
            self.assertEqual((result["complete"], result["empty"]), (full, empty))

    def test_second_rank_partial_hit_and_miss_both_count(self):
        cases = [{"id": "a", "relevant": ["x", "y"]}, {"id": "b", "relevant": ["x"]},
                 {"id": "c", "relevant": []}]
        ranks = {"a": ["z", "x", "y"], "b": [], "c": ["x"]}
        scores = retrieval_metrics(cases, ranks, k=2)
        self.assertEqual(scores["recall"], 0.25)  # (1/2 + 0) / 2
        self.assertEqual(scores["rr"], 0.25)
        self.assertEqual((scores["complete"], scores["empty"]), (0, 0))
        self.assertEqual(retrieval_metrics(cases, ranks, k=1)["rr"], 0)

    def test_all_negatives_have_no_recall_or_mrr(self):
        scores = retrieval_metrics([{"id": "n", "relevant": []}], {"n": []})
        self.assertIsNone(scores["recall"])
        self.assertIsNone(scores["rr"])
        self.assertEqual(scores["empty"], 1)

    def test_aliases_and_minimum_match(self):
        engine = Search(DOCS, True)
        self.assertEqual(engine.rank("prolong my hire"), ["extend"])
        self.assertEqual(engine.rank("shop shop shop"), [])
        self.assertEqual(Search(DOCS, False).rank("prolong my hire"), [])
        with self.assertRaises(ValueError):
            engine.rank("test", 0)

    def test_title_weight_and_stable_tie_break(self):
        docs = {"z": {"title": "lens", "text": "hire"}, "a": {"title": "misc", "text": "lens hire"}}
        self.assertEqual(Search(docs, False).rank("lens hire"), ["a", "z"])
        self.assertEqual(Search(docs, True).rank("lens hire"), ["z", "a"])


class AuditTests(unittest.TestCase):
    def test_retrieval_miss_differs_from_invented_detail(self):
        self.assertEqual(audit(DOCS, ["store"], [], ANSWERS["Q06"])[0], "source missed")
        self.assertEqual(audit(DOCS, ["refund"], ["refund"], ANSWERS["Q04"])[0], "unsupported")
        self.assertEqual(audit(DOCS, [], [], ANSWERS["Q15"])[0], "unsupported")

    def test_quote_can_be_real_with_the_wrong_source_or_wrong_question(self):
        self.assertEqual(audit(DOCS, ["courier"], ["courier"], ANSWERS["Q10"])[0], "wrong citation")
        self.assertEqual(audit(DOCS, [], ["late"], ANSWERS["Q14"])[0], "off topic")

    def test_null_is_an_explicit_decision(self):
        self.assertEqual(audit(DOCS, [], ["deposit"], None)[0], "correct abstention")
        self.assertEqual(audit(DOCS, ["extend"], [], None)[0], "abstained after miss")
        self.assertEqual(audit(DOCS, ["extend"], ["extend"], None)[0], "unused evidence")

    def test_supported_claim_does_not_imply_complete_answer(self):
        required = ["store", "late"]
        self.assertEqual(audit(DOCS, required, required, ANSWERS["Q12"]), ("partial", ["supported"]))

    def test_smaller_k_keeps_first_hit_but_loses_a_required_source(self):
        small = report(DOCS, CASES, ANSWERS, 1)
        self.assertIn("| Weighted | 0.833 | 0.917 | 9/12 |", small)
        self.assertIn("| Q11 | cancel, refund | cancel | refund | source missed |", small)

    def test_cli_matches_committed_report(self):
        output = subprocess.check_output([sys.executable, str(ROOT / "run.py")], encoding="utf-8")
        self.assertEqual(output, (ROOT / "RESULTS.md").read_text(encoding="utf-8"))
        self.assertIn("11/14 claims", output)
        self.assertIn("9/14 also cite", output)
        self.assertIn("7/12 answerable", output)


if __name__ == "__main__":
    unittest.main()
