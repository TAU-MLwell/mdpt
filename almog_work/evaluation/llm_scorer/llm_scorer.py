"""Same scorer as evaluation/scorer/score_table_extraction.py, except a model decides which predicted cell is the same cell as each gold cell, by meaning."""
import hashlib
import json
import os
import re
import threading
import time
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from almog_work.evaluation.scorer.score_table_extraction import compare_cells, normalize_text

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


# Pair judges (Decision-1) answer yes/no questions with a probability and cannot search for the matching cell, so
# each gold cell is paired only with predicted cells whose value has exactly the same numbers (the value rule above
# requires this anyway), and the model answers one question per field for each such pair.
PAIR_PROMPT_VERSION = "p1"
PAIR_MAX_CONCURRENT = 4
PAIR_MAX_PER_MINUTE = 200
PAIR_RATE_LIMIT_RETRIES = 12
_SAME = ("Treat them as the same despite differences in spacing, punctuation, case, symbols, abbreviations, footnote "
         "markers or annotations such as (n = ...) or n (%); for example 'Group A (n = 20)' is the same column as "
         "'Group A' and 'Age, n (%)' is the same row as 'Age'. (none) on both sides is the same.")
PAIR_QUESTIONS = {
    "row_group": f"Do the reference cell and the candidate cell belong to the same row group? {_SAME}",
    "row_label": f"Do the reference cell and the candidate cell have the same row label? {_SAME}",
    "column_label": f"Do the reference cell and the candidate cell have the same column label? {_SAME}",
    "value": "Do the reference value and the candidate value report exactly the same numbers? Formatting may differ "
             "(for example '9.3 ±1.4' and '9.3 ± 1.4'); any different or missing number is different.",
}
_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def _numbers(value):
    """Numbers in a cell value, thousands separators removed and signs ignored; text without numbers is kept as text."""
    text = normalize_text(value).replace(",", "")
    found = tuple(_NUMBER.findall(text))
    return found or re.sub(r"\s+", "", text.lower())


def match_cells_by_pairs(gold_cells, pred_cells, ask_fn, model, cache, workers=8):
    """match_cells for a pair judge: ask_fn(state, questions) returns {field: probability of yes}.

    A pair counts when all four fields are above 0.5; pairs are then assigned one-to-one, highest joint
    probability first.
    """
    from concurrent.futures import ThreadPoolExecutor
    by_numbers = {}
    for j, cell in enumerate(pred_cells):
        by_numbers.setdefault(_numbers(cell["value"]), []).append(j)
    pairs = [(i, j) for i, g in enumerate(gold_cells) for j in by_numbers.get(_numbers(g["value"]), [])]

    def ask(pair):
        i, j = pair
        state = {side: {f: cell[f] or "(none)" for f in FIELDS}
                 for side, cell in (("reference", gold_cells[i]), ("candidate", pred_cells[j]))}
        key = hashlib.sha256(json.dumps([model, PAIR_PROMPT_VERSION, state], sort_keys=True).encode()).hexdigest()
        if key not in cache:
            cache.setdefault(key, ask_fn(state, PAIR_QUESTIONS))
        probs = cache[key]
        return i, j, all(probs[f] > 0.5 for f in FIELDS), probs["row_group"] * probs["row_label"] * probs["column_label"] * probs["value"]

    with ThreadPoolExecutor(max_workers=workers) as pool:
        judged = list(pool.map(ask, pairs))
    result, used = [None] * len(gold_cells), set()
    for i, j, same, _ in sorted(judged, key=lambda r: -r[3]):
        if same and result[i] is None and j not in used:
            result[i] = j
            used.add(j)
    return result


def score_paper(paper, gold_cells, pred_cells, chat_fn, model, cache, matcher=None):
    """Rename each matched predicted cell to its gold cell, then count exactly as the regular scorer does."""
    matches = (matcher or match_cells)(gold_cells, pred_cells, chat_fn, model, cache)
    renamed = list(pred_cells)
    for gold, p in zip(gold_cells, matches):
        if p is not None:
            renamed[p] = {**pred_cells[p], **{f: gold[f] for f in FIELDS}}
    return compare_cells(paper, gold_cells, renamed)


# Judge name -> .env prefix of its <prefix>_ENDPOINT and <prefix>_DEPLOYMENT (key AZURE_OPENAI_API_KEY).
# gpt-5.1 is the original judge: the Azure client from common/openai_client.py. luna-6: OpenAI v1 chat API.
# decision-1: TypeSafe system_one (yes/no probabilities), judged pair by pair (PAIR_JUDGES).
JUDGES = {"gpt-5.1": None, "luna-6": "SCORER_LUNA6", "decision-1": "SCORER_DECISION1"}
PAIR_JUDGES = {"decision-1"}


def matcher_for(judge):
    return match_cells_by_pairs if judge in PAIR_JUDGES else match_cells


def azure_chat(judge="gpt-5.1"):
    """(judge function, deployment name, usage totals) for a judge in JUDGES.

    The function is a chat_fn for chat judges and ask_fn(state, questions) for pair judges (see matcher_for).
    gpt-5.1: SCORER_OPENAI_DEPLOYMENT, else AZURE_OPENAI_DEPLOYMENT; others: their entries in almog_work/.env.
    """
    from almog_work.common import openai_client
    if judge not in JUDGES:
        raise ValueError(f"Unknown judge {judge!r}; choose one of {sorted(JUDGES)}")
    if judge in PAIR_JUDGES:
        return _pair_judge(JUDGES[judge])
    if JUDGES[judge] is None:
        name = os.getenv("SCORER_OPENAI_DEPLOYMENT") or os.getenv("AZURE_OPENAI_DEPLOYMENT") or "gpt-5.1"
        client = openai_client.get_openai_client()
    else:
        from openai import OpenAI
        prefix = JUDGES[judge]
        missing = [v for v in (f"{prefix}_ENDPOINT", f"{prefix}_DEPLOYMENT", "AZURE_OPENAI_API_KEY") if not os.getenv(v)]
        if missing:
            raise ValueError(f"Missing {missing} in almog_work/.env")
        name = os.environ[f"{prefix}_DEPLOYMENT"]
        client = OpenAI(base_url=os.environ[f"{prefix}_ENDPOINT"], api_key=os.environ["AZURE_OPENAI_API_KEY"])
    usage = {"input": 0, "output": 0}

    def chat(messages):
        r = client.chat.completions.create(model=name, messages=messages, max_completion_tokens=16000)
        usage["input"] += r.usage.prompt_tokens
        usage["output"] += r.usage.completion_tokens
        return (r.choices[0].message.content or "").strip()

    return chat, name, usage


def _pair_judge(prefix):
    """(ask_fn, deployment name, usage) for a TypeSafe system_one deployment."""
    from typesafe_sdk import Noul, TypeSafeClient
    missing = [v for v in (f"{prefix}_ENDPOINT", f"{prefix}_DEPLOYMENT", "AZURE_OPENAI_API_KEY") if not os.getenv(v)]
    if missing:
        raise ValueError(f"Missing {missing} in almog_work/.env")
    name = os.environ[f"{prefix}_DEPLOYMENT"]
    client = TypeSafeClient(api_key=os.environ["AZURE_OPENAI_API_KEY"], base_url=os.environ[f"{prefix}_ENDPOINT"],
                            model=name, timeout=60)
    usage = {"input": 0, "output": 0, "calls": 0, "rate_limited": 0}
    # The deployment has a request rate limit (429 after about 360 calls a minute): few calls at once, calls spaced
    # to PAIR_MAX_PER_MINUTE for the whole process, and on 429 a growing wait.
    slots, pace, next_start = threading.Semaphore(PAIR_MAX_CONCURRENT), threading.Lock(), [time.monotonic()]

    def ask(state, questions):
        from typesafe_sdk._core.errors import TypeSafeRateLimitError
        for attempt in range(PAIR_RATE_LIMIT_RETRIES):
            with pace:
                wait = next_start[0] - time.monotonic()
                next_start[0] = max(next_start[0], time.monotonic()) + 60 / PAIR_MAX_PER_MINUTE
            time.sleep(max(0, wait))
            try:
                with slots:
                    reply = client.system_one(state=state, questions={k: Noul(instructions=q) for k, q in questions.items()})
                break
            except TypeSafeRateLimitError as error:
                usage["rate_limited"] += 1
                if attempt == PAIR_RATE_LIMIT_RETRIES - 1:
                    raise
                time.sleep(max((error.retry_after_ms or 0) / 1000, min(60, 2 ** (attempt + 1))))
        usage["calls"] += 1
        return {k: reply.nouls[k].noul for k in questions}

    return ask, name, usage


def llm_score_fn_for(papers, max_examples=6, seed=42, judge="gpt-5.1"):
    """score_fn for run_experiment and run_loop: scores in this process; same report layout as the scoring service."""
    from concurrent.futures import ThreadPoolExecutor
    from almog_work.evaluation.scorer.score_table_extraction import aggregate_scores, build_per_paper, sample_errors
    almog = Path(__file__).resolve().parents[2]
    gold = {k: json.loads((almog / "data" / "gold_tables" / f"{k}_table_1_gold.json").read_text(encoding="utf-8"))["cells"]
            for k in papers}
    chat, model, _ = azure_chat(judge)
    path = Path(__file__).resolve().parent / "cache" / f"cells_{model}.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def score(predictions):
        def one(key):
            return score_paper(key, gold[key], (predictions.get(key) or {}).get("cells") or [], chat, model, cache,
                               matcher=matcher_for(judge))
        try:
            with ThreadPoolExecutor(max_workers=len(gold)) as pool:
                results = list(pool.map(one, gold))
        finally:
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps(cache), encoding="utf-8")
        examples = sample_errors([e for _, errors in results for e in errors], max_examples, seed)
        # Allowlist projection: gold values never leave the scorer.
        return {"summary": aggregate_scores([s for s, _ in results]), "per_paper": build_per_paper([s for s, _ in results]),
                "error_examples": [{"paper": e.paper, "error_type": e.error_type, "row_group": e.row_group,
                                    "row_label": e.row_label, "column_label": e.column_label,
                                    "predicted_value": e.pred_value} for e in examples],
                "feedback_remaining": 10 ** 6, "evaluations_remaining": 10 ** 6}

    return score
