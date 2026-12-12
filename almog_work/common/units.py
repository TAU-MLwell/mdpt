"""Units: read the unit printed in a Table-1 row, recognise the dataset's unit, and convert between them.

A paper may report creatinine in µmol/L while the dataset stores mg/dL. Comparing the raw numbers makes the test fail
for no data reason, so the runner converts the paper's expected value (mean, SD, category limits) into the dataset's
unit. When no conversion is known, the test is reported as "unit mismatch", not as failed.

Conversions are linear: dataset_value = slope * paper_value + intercept (the intercept is non-zero only for
temperature and HbA1c). SDs are converted with the slope only.

Sources of the factors (see REFERENCES.md, section 3c-3f):
- generic factors (g/L <-> g/dL, mg/L <-> mg/dL, kg <-> lb, ...): arithmetic (1 L = 10 dL; 1 lb = 0.45359237 kg);
- analyte-specific factors, mass <-> amount of substance: computed from the molecular (or atomic) weight in PubChem,
  mmol/L -> mg/dL = weight / 10, umol/L -> mg/dL = weight / 10,000. Triglycerides are expressed as triolein, and
  urea (mmol/L) -> blood urea nitrogen (mg/dL) uses the weight of its two nitrogen atoms (28.014). Every factor was
  cross-checked against the MSD Manuals SI conversion table (which cites Young 1987) and the Labcorp SI conversion
  table, and agrees within 0.5% (common/test_units.py);
- HbA1c IFCC (mmol/mol) -> NGSP (%): the IFCC-NGSP master equation, % = 0.09148 * mmol/mol + 2.152 (NGSP;
  Hoelzel et al. 2004).
"""
import re
from typing import Optional, Tuple

# spelling -> canonical unit (matched on a normalised string: lower case, no spaces)
_CANONICAL = [
    (r"^(mg/dl|mg/100ml|mg%)$", "mg/dl"), (r"^g/dl$", "g/dl"), (r"^g/l$", "g/l"), (r"^mg/l$", "mg/l"),
    (r"^(mmol/l|mm)$", "mmol/l"), (r"^(umol/l|µmol/l|μmol/l|mcmol/l)$", "umol/l"), (r"^(meq/l)$", "meq/l"),
    (r"^(ng/ml|ug/l|µg/l|μg/l|mcg/l)$", "ng/ml"), (r"^(ug/ml|µg/ml|μg/ml|mcg/ml)$", "ug/ml"),
    (r"^(pg/ml|ng/l)$", "pg/ml"), (r"^(u/l|iu/l|iu/ml\*1000)$", "u/l"),
    (r"^(x?10\^?9/l|x?10⁹/l|×10\^?9/l|×10⁹/l|k/ul|k/µl|k/μl|x?10\^?3/ul|x?10\^?3/µl|×10\^?3/µl|x?10³/µl|×10³/µl|"
     r"10\*3/ul|thou/ul|10³/µl)$", "10^9/l"),
    (r"^(x?10\^?12/l|×10\^?12/l|×10¹²/l|m/ul|m/µl|10\*6/ul|x?10\^?6/ul)$", "10^12/l"),
    (r"^%$", "%"), (r"^mmol/mol$", "mmol/mol"),
    (r"^(°c|ºc|degc|deg\.c|\?c|c|celsius)$", "c"), (r"^(°f|ºf|degf|deg\.f|\?f|f|fahrenheit)$", "f"),
    (r"^(kg|kilogram|kilograms)$", "kg"), (r"^(lb|lbs|pound|pounds)$", "lb"), (r"^cm$", "cm"), (r"^m$", "m"),
    (r"^mm$", "mm"), (r"^(kg/m2|kg/m²|kg/m\^2)$", "kg/m2"), (r"^mmhg$", "mmhg"),
    (r"^(bpm|beats/min|/min|min-1|beats/minute|breaths/min|insp/min|/minute)$", "/min"),
    (r"^(ml/min/1\.73m2|ml/min/1\.73m²|ml/min/{1\.73_m2}|ml/min/1\.73m\^2|ml/min)$", "ml/min/1.73m2"),
    (r"^(s|sec|seconds)$", "s"), (r"^(years|yr|y)$", "years"),
    (r"^(g/24h|g/24hr|g/24hours|g/day|g/d)$", "g/24h"), (r"^(mg/24h|mg/24hr|mg/24hours|mg/day|mg/d)$", "mg/24h"),
]
_UNIT_IN_TEXT = re.compile(
    r"(mg/d[lL]|g/d[lL]|g/L|mg/L|mmol/L|[µμu]mol/L|mEq/L|ng/m[lL]|[µμu]g/L|pg/m[lL]|I?U/L|"
    r"[x×]?\s?10\s?\^?\s?[9⁹]\s?/\s?L|[x×]?\s?10\s?\^?\s?[3³]\s?/\s?[µμu]L|[x×]?\s?10\s?\^?\s?(12|¹²)\s?/\s?L|"
    r"m?g\s?/\s?(24\s?h(ours?|r)?|day)|mmol/mol|°C|°F|kg/m\s?[2²]|mmHg|mm Hg|beats/min|breaths/min|/min|bpm|mL/min/1\.73\s?m\s?[2²]|"
    r"\bkg\b|\bcm\b|\blbs?\b|%|(?<=, )m\b|(?<=\()m(?=\)))")

# analyte keyword -> {(from, to): slope}; the reverse direction is derived
_ANALYTE = [
    (r"creatinin", {("umol/l", "mg/dl"): 113.12 / 10000}),          # creatinine C4H7N3O, 113.12 g/mol
    (r"glucose|glycemi", {("mmol/l", "mg/dl"): 180.16 / 10}),        # glucose C6H12O6, 180.16
    (r"cholesterol|\bldl|\bhdl", {("mmol/l", "mg/dl"): 386.7 / 10}),  # cholesterol C27H46O, 386.7
    (r"triglycerid", {("mmol/l", "mg/dl"): 885.4 / 10}),             # as triolein C57H104O6, 885.4
    (r"uric", {("umol/l", "mg/dl"): 168.11 / 10000}),                # uric acid C5H4N4O3, 168.11
    (r"bilirubin", {("umol/l", "mg/dl"): 584.7 / 10000}),            # bilirubin C33H36N4O6, 584.7
    (r"calcium", {("mmol/l", "mg/dl"): 40.08 / 10}),                 # Ca, 40.08
    (r"magnesium", {("mmol/l", "mg/dl"): 24.305 / 10}),              # Mg, 24.305
    (r"phosph", {("mmol/l", "mg/dl"): 30.974 / 10}),                 # as phosphorus P, 30.974
    (r"urea|\bbun\b", {("mmol/l", "mg/dl"): 28.014 / 10}),           # urea -> urea nitrogen: 2 N atoms, 28.014
    (r"sodium|potassium|chloride|bicarbonate|\bco2\b|carbon dioxide", {("meq/l", "mmol/l"): 1.0}),  # charge 1
]
_GENERIC = {("g/l", "g/dl"): 0.1, ("mg/l", "mg/dl"): 0.1, ("mg/dl", "g/l"): 0.01, ("mg/dl", "g/dl"): 0.001,
            ("mg/l", "ng/ml"): 1000.0, ("ug/ml", "ng/ml"): 1000.0, ("mg/l", "ug/ml"): 1.0, ("kg", "lb"): 2.20462,
            ("m", "cm"): 100.0, ("cm", "mm"): 10.0, ("u/l", "u/l"): 1.0, ("g/24h", "mg/24h"): 1000.0}


def canonical(unit: Optional[str]) -> Optional[str]:
    if not unit:
        return None
    s = re.sub(r"\s+", "", str(unit)).lower().replace("μ", "u").replace("µ", "u").replace("³", "^3")
    s = s.replace("⁹", "^9").replace("²", "2").replace("x10", "10").replace("×10", "10")
    for pattern, name in _CANONICAL:
        if re.match(pattern, s) or re.match(pattern, str(unit).strip().lower()):
            return name
    return None


_COUNT_PERCENT = re.compile(r"\b(n|no\.?|number)\s*\(\s*%\s*\)|\(\s*%\s*\)", re.I)


def extract_unit(text: str) -> Optional[str]:
    """The canonical unit printed in a Table-1 label (the last one found), or None. "n (%)" markers are ignored."""
    found = [canonical(m.group(0)) for m in _UNIT_IN_TEXT.finditer(_COUNT_PERCENT.sub(" ", text or ""))]
    found = [f for f in found if f and f != "years"]
    return found[-1] if found else None


def conversion(from_unit: Optional[str], to_unit: Optional[str], analyte: str = "") -> Optional[Tuple[float, float]]:
    """(slope, intercept) with to = slope * from + intercept, or None if unknown. Same unit -> (1, 0)."""
    if not from_unit or not to_unit:
        return None
    if from_unit == to_unit:
        return 1.0, 0.0
    if (from_unit, to_unit) == ("c", "f"):
        return 9 / 5, 32.0
    if (from_unit, to_unit) == ("f", "c"):
        return 5 / 9, -32 * 5 / 9
    if (from_unit, to_unit) == ("mmol/mol", "%"):
        return 0.09148, 2.152
    if (from_unit, to_unit) == ("%", "mmol/mol"):
        return 1 / 0.09148, -2.152 / 0.09148
    tables = [factors for pattern, factors in _ANALYTE if re.search(pattern, analyte or "", re.I)] + [_GENERIC]
    for factors in tables:
        if (from_unit, to_unit) in factors:
            return factors[(from_unit, to_unit)], 0.0
        if (to_unit, from_unit) in factors:
            return 1 / factors[(to_unit, from_unit)], 0.0
    # two-step through the generic table (e.g. umol/l -> mg/dl -> g/l)
    for factors in tables[:-1]:
        for (a, b), f in factors.items():
            pairs = [(a, b, f), (b, a, 1 / f)]
            for x, y, g in pairs:
                if x == from_unit and (y, to_unit) in _GENERIC:
                    return g * _GENERIC[(y, to_unit)], 0.0
                if x == from_unit and (to_unit, y) in _GENERIC:
                    return g / _GENERIC[(to_unit, y)], 0.0
    return None
