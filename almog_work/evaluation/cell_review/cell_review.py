"""Hand-check a random sample of cells extracted by the PMC XML reader, to estimate its accuracy with a 95% CI.

For each sampled cell the page shows the paper's Table 1 (drawn from the article XML, as PMC shows it) with the
cell's XML source highlighted, and asks whether the extracted row group, row label and column label are right.
Answers are saved to answers.csv in the run folder after every click. Judge against the official PMC page (the
link opens the paper at Table 1); the table drawn here is only a helper to find the cell, since it is drawn by our
own code from the same XML.

Steps (from almog_work/):
    1. .venv/bin/python evaluation/cell_review/cell_review.py sample [--n 300] [--seed 0] [--label name]
       -> evaluation/runs/cell_review/<time>[_label]/ with sample.json and config.json
    2. .venv/bin/python evaluation/cell_review/cell_review.py serve --run <run folder> [--port 8765]
       -> open http://localhost:8765 (VS Code forwards the port). Keys: 1 correct, 2 wrong, 3 unsure, arrows move.
    2b. Without a server: ... cell_review.py sheet --run <run folder> -> review_sheet.csv to fill in (verdict column:
       correct / wrong / unsure; wrong_part: group|row|column|value). summary uses this file when it exists.
    3. .venv/bin/python evaluation/cell_review/cell_review.py summary --run <run folder>
       -> accuracy with an exact (Clopper-Pearson) 95% confidence interval; also written to summary.json.
"""
import argparse
import csv
import html
import json
import math
import random
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ALMOG = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ALMOG / "data_acquisition"))
from pmc_table_xml import XML_DIR, find_table_wrap, table_from_xml  # noqa: E402

DATA = ALMOG / "data"
RUNS = ALMOG / "evaluation" / "runs" / "cell_review"
FIELDS = ["index", "pmcid", "verdict", "wrong_parts", "note", "answered_at"]


def all_pmcids():
    manifest = json.loads((DATA / "table1_eval_set" / "papers" / "manifest.json").read_text(encoding="utf-8"))
    original = [p.name.split("_table_")[0] for p in (DATA / "gold_tables").glob("PMC*_table_1_gold.json")]
    return sorted(set(original) | {p["pmcid"] for p in manifest})


def sample(args):
    population = []
    for pmcid in all_pmcids():
        table = table_from_xml((XML_DIR / f"{pmcid}.xml").read_text(encoding="utf-8"), 1, pmcid, with_source=True)
        population += [{"pmcid": pmcid, "cell": cell} for cell in table["cells"]]
    picked = random.Random(args.seed).sample(population, args.n)
    started = datetime.now(timezone.utc)
    out = RUNS / (started.strftime("%Y%m%dT%H%M%SZ") + (f"_{args.label}" if args.label else ""))
    out.mkdir(parents=True)
    (out / "sample.json").write_text(json.dumps([{"index": i, **p} for i, p in enumerate(picked)], indent=1,
                                                ensure_ascii=False), encoding="utf-8")
    config = {"created_at": started.isoformat(), "n": args.n, "seed": args.seed, "papers": len(all_pmcids()),
              "population_cells": len(population), "sampling": "uniform over all extracted cells, without replacement",
              "extractor": "data_acquisition/pmc_table_xml.py"}
    (out / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(f"Sampled {args.n} of {len(population)} cells from {config['papers']} papers: {out}")


# ---------- table rendering (XML -> HTML, each cell tagged with its [tr, cell] position) ----------

INLINE = {"italic": "i", "bold": "b", "sup": "sup", "sub": "sub", "underline": "u"}


def _inner(element):
    out = html.escape(element.text or "")
    for child in element:
        tag = child.tag.split("}")[-1]
        if tag == "break":
            out += "<br>"
        elif tag == "hr":
            pass
        elif tag in INLINE:
            out += f"<{INLINE[tag]}>{_inner(child)}</{INLINE[tag]}>"
        elif tag == "xref":
            out += f"<sup>{html.escape(''.join(child.itertext()))}</sup>"
        else:  # inline-formula, MathML and anything else: plain text
            out += html.escape("".join(child.itertext()))
        out += html.escape(child.tail or "")
    return out


def render_table(pmcid):
    wrap = find_table_wrap(ET.fromstring((XML_DIR / f"{pmcid}.xml").read_text(encoding="utf-8")), 1)
    table = wrap.find(".//table")
    caption = wrap.find("caption")
    title = " ".join("".join(caption.itertext()).split()) if caption is not None else ""
    parts, t = ["<table>"], 0
    for section in ("thead", "tbody"):
        parts.append(f"<{section}>")
        for group in table.findall(section):
            for tr in group.findall("tr"):
                parts.append("<tr>")
                k = 0
                for cell in tr:
                    if cell.tag not in ("td", "th"):
                        continue
                    span = "".join(f' {a}="{html.escape(cell.get(a))}"' for a in ("colspan", "rowspan") if cell.get(a))
                    parts.append(f'<{cell.tag} id="c{t}_{k}"{span}>{_inner(cell)}</{cell.tag}>')
                    k += 1
                parts.append("</tr>")
                t += 1
        parts.append(f"</{section}>")
    parts.append("</table>")
    return title, "".join(parts), wrap.get("id") or ""


# ---------- server ----------

def load_answers(run):
    path = run / "answers.csv"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as handle:
        return {int(r["index"]): r for r in csv.DictReader(handle)}


def save_answers(run, answers):
    tmp = run / "answers.csv.tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(answers[i] for i in sorted(answers))
    tmp.replace(run / "answers.csv")


def serve(args):
    run = Path(args.run).resolve()
    items = json.loads((run / "sample.json").read_text(encoding="utf-8"))
    answers = load_answers(run)
    page = (Path(__file__).parent / "review_page.html").read_text(encoding="utf-8")
    rendered = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, body, kind="application/json"):
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self.send(page, "text/html")
            if url.path == "/api/item":
                i = int(parse_qs(url.query)["i"][0])
                item = items[i]
                if item["pmcid"] not in rendered:
                    rendered[item["pmcid"]] = render_table(item["pmcid"])
                title, table_html, anchor = rendered[item["pmcid"]]
                return self.send(json.dumps({**item, "title": title, "table_html": table_html, "anchor": anchor,
                                             "total": len(items),
                                             "answer": answers.get(i), "done": len(answers)}))
            self.send_error(404)

        def do_POST(self):
            if urlparse(self.path).path != "/api/answer":
                return self.send_error(404)
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            i = int(body["index"])
            answers[i] = {"index": i, "pmcid": items[i]["pmcid"], "verdict": body["verdict"],
                          "wrong_parts": body.get("wrong_parts", ""), "note": body.get("note", ""),
                          "answered_at": datetime.now(timezone.utc).isoformat()}
            save_answers(run, answers)
            self.send(json.dumps({"done": len(answers)}))

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Open http://localhost:{args.port}  ({len(answers)}/{len(items)} answered; Ctrl+C to stop)")
    server.serve_forever()


# ---------- summary ----------

def _binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def clopper_pearson(k, n, alpha=0.05):
    """Exact two-sided CI for a proportion k/n (bisection on the binomial CDF)."""
    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: 1 - _binom_cdf(k - 1, n, p) < alpha / 2)
    upper = 1.0 if k == n else solve(lambda p: _binom_cdf(k, n, p) > alpha / 2)
    return lower, upper


def summary(args):
    run = Path(args.run).resolve()
    answers = list(load_answers(run).values())
    sheet_path = run / (args.sheet or "review_sheet.csv")
    verdicts = {"true": "correct", "false": "wrong"}  # Excel turns the words into TRUE/FALSE
    if sheet_path.exists():
        with open(sheet_path, encoding="utf-8-sig") as handle:
            answers = [{"pmcid": r["pmcid"], "verdict": verdicts.get(r["verdict"].strip().lower(), r["verdict"].strip().lower()),
                        "wrong_parts": r["wrong_part"].strip().lower().replace(",", "|").replace(" ", "")}
                       for r in csv.DictReader(handle) if r["verdict"].strip()]
    judged = [a for a in answers if a["verdict"] in ("correct", "wrong")]
    correct = sum(a["verdict"] == "correct" for a in judged)
    n = len(judged)
    low, high = clopper_pearson(correct, n) if n else (0.0, 0.0)
    parts = {}
    for a in judged:
        for part in filter(None, a["wrong_parts"].split("|")):
            parts[part] = parts.get(part, 0) + 1
    result = {"answered": len(answers), "judged": n, "correct": correct, "wrong": n - correct,
              "unsure": sum(a["verdict"] == "unsure" for a in answers),
              "accuracy": round(correct / n, 4) if n else None, "ci95": [round(low, 4), round(high, 4)],
              "wrong_parts": parts, "papers_with_errors": sorted({a["pmcid"] for a in judged if a["verdict"] == "wrong"})}
    result["sheet"] = sheet_path.name
    (run / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


def sheet(args):
    """Write review_sheet.csv (no server needed): one row per sampled cell with a link to Table 1 on PMC.
    Fill the 'verdict' column with correct / wrong / unsure; for wrong, fill 'wrong_part' (group|row|column|value)."""
    run = Path(args.run).resolve()
    path = run / "review_sheet.csv"
    if path.exists():
        sys.exit(f"{path} already exists; not overwriting answers.")
    items = json.loads((run / "sample.json").read_text(encoding="utf-8"))
    anchors = {}
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:  # BOM so Excel reads UTF-8 (±, ≥)
        writer = csv.writer(handle)
        writer.writerow(["index", "pmcid", "pmc_table_link", "value", "row_group", "row_label", "column_label",
                         "verdict", "wrong_part", "note"])
        for item in items:
            if item["pmcid"] not in anchors:
                anchors[item["pmcid"]] = render_table(item["pmcid"])[2]
            cell = item["cell"]
            link = f"https://pmc.ncbi.nlm.nih.gov/articles/{item['pmcid']}/" + (f"#{anchors[item['pmcid']]}" if anchors[item["pmcid"]] else "")
            writer.writerow([item["index"], item["pmcid"], link, cell["value"], cell["row_group"] or "(none)",
                             cell["row_label"] or "(none)", cell["column_label"], "", "", ""])
    print(f"Fill in: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("sample")
    p.add_argument("--n", type=int, default=300)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--label", default="")
    p = sub.add_parser("serve")
    p.add_argument("--run", required=True)
    p.add_argument("--port", type=int, default=8765)
    p = sub.add_parser("sheet")
    p.add_argument("--run", required=True)
    p = sub.add_parser("summary")
    p.add_argument("--run", required=True)
    p.add_argument("--sheet", help="sheet file name in the run folder (default review_sheet.csv)")
    args = parser.parse_args()
    {"sample": sample, "serve": serve, "sheet": sheet, "summary": summary}[args.command](args)


if __name__ == "__main__":
    main()
