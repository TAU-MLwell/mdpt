"""Same scorer as evaluation/scorer/score_table_extraction.py, except a model decides which predicted cell is the same cell as each gold cell, by meaning."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from almog_work.evaluation.scorer.score_table_extraction import compare_cells

PROMPT_VERSION = "v5"
FIELDS = ("row_group", "row_label", "column_label", "value")
SYSTEM = (
    "You compare two versions of one table, a reference and a candidate extraction. Each cell has a row group, "
    "a row label, a column label and a value. For every reference cell, find the candidate cell that is the same "
    "cell, then judge each of its four fields separately. Row group, row label and column label are the same when "
    "they name the same thing, even if spacing, punctuation, case, symbols, abbreviations, footnote markers or "
    "annotations such as (n = ...) or n (%) differ; a different group, row or column is different, so never pair "
    "cells from different columns or rows. For example 'Group A (n = 20)' is the same column as 'Group A', "
    "'Age, n (%)' is the same row as 'Age', and '9.3 ±1.4' has the same numbers as '9.3 ± 1.4'. "
    "The value is the same only when it reports exactly the same numbers; "
    "any different or missing number is different. Use each candidate cell at most once. Return JSON only."
)


class JudgeError(RuntimeError):
    pass


def _line(tag, i, cell):
    group, row = cell["row_group"] or "(none)", cell["row_label"] or "(none)"
    return f"{tag}{i}: group={group} | row={row} | column={cell['column_label']} | value={cell['value']}"


def _parse(text, n, m):
    text = (text or "").strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.S)
    try:
        data = json.loads(fenced.group(1) if fenced else text)
    except json.JSONDecodeError:
        raise ValueError("The reply was not valid JSON.")
    entries = data.get("matches") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise ValueError('The reply needs a "matches" list.')
    result, used = {}, set()
    for e in entries:
        g, p = (e.get("gold"), e.get("pred")) if isinstance(e, dict) else (None, None)
        if type(g) is not int or not 1 <= g <= n or g in result:
            raise ValueError("Each reference number must appear exactly once.")
        if p is not None and (type(p) is not int or not 1 <= p <= m):
            raise ValueError("pred must be a candidate number or null.")
        flags = [e.get(f) for f in FIELDS]
        if p is not None and any(type(x) is not bool for x in flags):
            raise ValueError("A matched entry needs true or false for row_group, row_label, column_label and value.")
        if p is not None and all(flags) and p not in used:
            used.add(p)
            result[g] = p - 1
        else:
            result[g] = None
    if len(result) != n:
        raise ValueError("Every reference cell needs an entry.")
    return [result[i] for i in range(1, n + 1)]


def match_cells(gold_cells, pred_cells, chat_fn, model, cache, attempts=3):
    """For each gold cell, the index of the predicted cell with the same meaning, or None."""
    n, m = len(gold_cells), len(pred_cells)
    if not n or not m:
        return [None] * n
    user = "\n".join(
        ["Reference cells:"] + [_line("G", i, c) for i, c in enumerate(gold_cells, 1)]
        + ["", "Candidate cells:"] + [_line("P", j, c) for j, c in enumerate(pred_cells, 1)]
        + ["", 'Return {"matches": [{"gold": 1, "pred": 3, "row_group": true, "row_label": true, "column_label": true, '
               '"value": true}, {"gold": 2, "pred": null}, ...]} with exactly one entry for every reference cell; pred is '
               "a candidate number or null, and the four fields say whether each field of that pair is the same."])
    key = hashlib.sha256(json.dumps([model, PROMPT_VERSION, user]).encode()).hexdigest()
    if key in cache:
        return cache[key]
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    problem = ""
    for _ in range(attempts):
        reply = chat_fn(messages)
        try:
            return cache.setdefault(key, _parse(reply, n, m))
        except ValueError as error:
            problem = str(error)
            messages += [{"role": "assistant", "content": reply or ""},
                         {"role": "user", "content": f"Invalid answer: {problem} Return corrected JSON only."}]
    raise JudgeError(f"No valid answer after {attempts} attempts: {problem}")


def score_paper(paper, gold_cells, pred_cells, chat_fn, model, cache):
    """Rename each matched predicted cell to its gold cell, then count exactly as the regular scorer does."""
    matches = match_cells(gold_cells, pred_cells, chat_fn, model, cache)
    renamed = list(pred_cells)
    for gold, p in zip(gold_cells, matches):
        if p is not None:
            renamed[p] = {**pred_cells[p], **{f: gold[f] for f in FIELDS}}
    return compare_cells(paper, gold_cells, renamed)


def azure_chat():
    """(chat_fn, deployment name, token totals); SCORER_OPENAI_DEPLOYMENT, else AZURE_OPENAI_DEPLOYMENT."""
    from almog_work.common import openai_client
    name = os.getenv("SCORER_OPENAI_DEPLOYMENT") or os.getenv("AZURE_OPENAI_DEPLOYMENT") or "gpt-5.1"
    client, usage = openai_client.get_openai_client(), {"input": 0, "output": 0}

    def chat(messages):
        r = client.chat.completions.create(model=name, messages=messages, max_completion_tokens=16000)
        usage["input"] += r.usage.prompt_tokens
        usage["output"] += r.usage.completion_tokens
        return (r.choices[0].message.content or "").strip()

    return chat, name, usage
