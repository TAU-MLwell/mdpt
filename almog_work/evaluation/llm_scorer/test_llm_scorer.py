import json
import unittest

from almog_work.evaluation.llm_scorer.llm_scorer import JudgeError, score_paper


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


if __name__ == "__main__":
    unittest.main()
