"""Turn a Table-1 cell text into numbers: "12 (40%)" -> count 12, percent 40; "25.3 ± 4.1" -> mean, SD; etc.

A cell like "32 (24)" can be n (%) or mean (SD). The parser reads the hint text around the cell (row label,
row group, column label, then table caption/footnote) and uses the first level that tells which one it is.
If nothing tells, the stat type is "unknown" and the value is kept in the database but not exported to MDPT.
"""
import re
from typing import Dict, List, Optional

NUM = r"[-+]?\d+(?:\.\d+)?"
DASH = r"\s*(?:-|–|—|to|,|;)\s*"

COUNT_PCT_EXPLICIT = re.compile(rf"^({NUM})\s*(?:/\s*({NUM})\s*)?[\(\[]\s*({NUM})\s*%\s*[\)\]]$")
COUNT_DENOM_PCT = re.compile(rf"^({NUM})\s*/\s*({NUM})\s*[\(\[]\s*({NUM})\s*%?\s*[\)\]]$")
PCT_ONLY = re.compile(rf"^({NUM})\s*%$")
MEAN_SD = re.compile(rf"^({NUM})\s*±\s*({NUM})$")
CENTER_INTERVAL = re.compile(rf"^({NUM})\s*[\(\[]\s*({NUM}){DASH}({NUM})\s*[\)\]]$")
A_PAREN_B = re.compile(rf"^({NUM})\s*[\(\[]\s*({NUM})\s*[\)\]]$")
SINGLE = re.compile(rf"^({NUM})$")

STATISTIC_COLUMN = re.compile(r"(^|\W)p(\W|$)|p[\s-]*value|statistic|smd|standardi[sz]ed|test\b|χ|x²|chi|"
                              r"odds ratio|\bor\b|\bhr\b|effect size|cohen", re.I)


def normalize(text: str) -> str:
    text = (text or "").replace("−", "-").replace("·", ".").replace(" ", " ").replace(" ", " ")
    text = re.sub(r"(?<=\d),(?=\d{3}(\D|$))", "", text)  # 1,234 -> 1234
    return " ".join(text.split())


def _hint(levels: List[str], words: Dict[str, List[str]]) -> Optional[str]:
    """First level (most specific first) whose text names exactly one of the kinds in `words`."""
    for text in levels:
        text = (text or "").lower()
        found = [kind for kind, keys in words.items() if any(re.search(k, text) for k in keys)]
        if len(found) == 1:
            return found[0]
    return None


# Regexes searched in the lower-cased hint text.
PAREN_KINDS = {"count_percent": [r"%", r"\bno\.", r"\bnumber\b"],
               "mean_sd": [r"\bsd\b", r"s\.d\.", r"\bmean\b", r"±"]}
INTERVAL_KINDS = {"median_iqr": [r"\biqr\b", r"q\s*25", r"q₂₅", r"\bq1\b", r"quartile", r"\bp25\b", r"25th"],
                  "median_range": [r"\brange\b", r"\bmin", r"\bmax"],
                  "estimate_ci": [r"\bci\b", r"confidence"]}


def parse_value(value: str, levels: List[str]) -> Dict:
    """Parse one cell. `levels` are hint texts, most specific first (row label, row group, column, table).

    Returns {"stat_type": ..., plus numbers}: count_percent (n, percent, denominator), percent, mean_sd (mean, sd),
    median_iqr / median_range / estimate_ci (center, low, high), number, or unknown.
    """
    text = normalize(value)
    m = COUNT_DENOM_PCT.match(text)
    if m:
        return {"stat_type": "count_percent", "n": float(m[1]), "denominator": float(m[2]), "percent": float(m[3])}
    m = COUNT_PCT_EXPLICIT.match(text)
    if m:
        out = {"stat_type": "count_percent", "n": float(m[1]), "percent": float(m[3])}
        if m[2]:
            out["denominator"] = float(m[2])
        return out
    m = PCT_ONLY.match(text)
    if m:
        return {"stat_type": "percent", "percent": float(m[1])}
    m = MEAN_SD.match(text)
    if m:
        return {"stat_type": "mean_sd", "mean": float(m[1]), "sd": float(m[2])}
    m = CENTER_INTERVAL.match(text)
    if m:
        kind = _hint(levels, INTERVAL_KINDS) or ("median_iqr" if any("median" in (t or "").lower() for t in levels)
                                                  else "unknown")
        return {"stat_type": kind, "center": float(m[1]), "low": float(m[2]), "high": float(m[3])}
    m = A_PAREN_B.match(text)
    if m:
        kind = _hint(levels, PAREN_KINDS)
        if kind == "count_percent" and float(m[2]) <= 100:
            return {"stat_type": "count_percent", "n": float(m[1]), "percent": float(m[2])}
        if kind == "mean_sd":
            return {"stat_type": "mean_sd", "mean": float(m[1]), "sd": float(m[2])}
        return {"stat_type": "unknown"}
    m = SINGLE.match(text)
    if m:
        return {"stat_type": "number", "number": float(m[1])}
    return {"stat_type": "unknown"}
