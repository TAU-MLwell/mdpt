import json
import os
import unittest
from unittest import mock

from almog_work.evaluation.llm_scorer.llm_scorer import JudgeError, azure_chat, match_cells_by_pairs, score_paper


def cell(row="Age", column="Study A (n = 20)", value="42", group=None):
    return {"row_label": row, "row_group": group, "column_label": column, "value": value}


def matches(*pairs, flags=(True, True, True, True)):
    fields = ("row_group", "row_label", "column_label", "value")
    return json.dumps({"matches": [{"gold": g, "pred": p, **(dict(zip(fields, flags)) if p else {})} for g, p in pairs]})


def scripted(*replies):
    replies = list(replies)
    return lambda messages: replies.pop(0)


class LlmScorerTests(unittest.TestCase):
    def test_reworded_cell_counts_as_correct(self):
        gold, pred = [cell(value="57 [49-65]")], [cell(column="Study A(n=20)", value="57 [49-65]")]
        score, _ = score_paper("p", gold, pred, scripted(matches((1, 1))), "m", {})
        self.assertEqual((score.tp_exact, score.fp_exact, score.fn_exact), (1, 0, 0))

    def test_unmatched_cell_is_a_mistake(self):
        score, _ = score_paper("p", [cell(value="42")], [cell(value="43")], scripted(matches((1, None))), "m", {})
        self.assertEqual((score.tp_exact, score.fp_exact, score.fn_exact), (0, 1, 1))

    def test_a_false_field_means_no_match(self):
        reply = matches((1, 1), flags=(True, True, False, True))
        score, _ = score_paper("p", [cell(column="A")], [cell(column="B")], scripted(reply), "m", {})
        self.assertEqual((score.tp_exact, score.fp_exact, score.fn_exact), (0, 1, 1))

    def test_invalid_answer_is_retried_then_rejected(self):
        gold, pred = [cell()], [cell()]
        self.assertEqual(score_paper("p", gold, pred, scripted("{}", matches((1, 1))), "m", {})[0].tp_exact, 1)
        with self.assertRaises(JudgeError):
            score_paper("p", gold, pred, scripted("x", "x", "x"), "m", {})

    def test_pair_judge_asks_only_same_number_pairs_and_needs_all_fields(self):
        asked = []

        def ask(state, questions):
            asked.append((state["candidate"]["column_label"], state["candidate"]["value"]))
            same_column = state["candidate"]["column_label"] != "B"
            return {"row_group": 0.9, "row_label": 0.9, "column_label": 0.9 if same_column else 0.1, "value": 0.9}

        gold = [cell(column="A", value="1,234 (5.6)")]
        pred = [cell(column="B", value="1234 (5.6)"), cell(column="A (n = 3)", value="1,234(5.6)"), cell(column="A", value="43")]
        score, _ = score_paper("p", gold, pred, ask, "m", {}, matcher=match_cells_by_pairs)
        self.assertEqual((score.tp_exact, score.fp_exact, score.fn_exact), (1, 2, 0))
        self.assertNotIn(("A", "43"), asked)
        self.assertEqual(len(asked), 2)

    def test_pair_judge_assigns_each_candidate_once_best_first(self):
        gold = [cell(row="Male", value="5"), cell(row="Men", value="5")]
        pred = [cell(row="Men", value="5")]
        ask = lambda state, q: {"row_group": 1.0, "row_label": 0.6 if state["reference"]["row_label"] == "Male" else 0.99,
                                "column_label": 1.0, "value": 1.0}
        self.assertEqual(match_cells_by_pairs(gold, pred, ask, "m", {}), [None, 0])

    def test_judge_is_chosen_by_name(self):
        env = {"SCORER_LUNA6_ENDPOINT": "https://example.invalid/openai/v1", "SCORER_LUNA6_DEPLOYMENT": "luna-dep",
               "AZURE_OPENAI_API_KEY": "k"}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(azure_chat("luna-6")[1], "luna-dep")
        with mock.patch.dict(os.environ, {**env, "SCORER_LUNA6_DEPLOYMENT": ""}), self.assertRaises(ValueError):
            azure_chat("luna-6")
        with self.assertRaises(ValueError):
            azure_chat("no-such-judge")


if __name__ == "__main__":
    unittest.main()
