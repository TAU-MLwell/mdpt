"""Make a code dictionary (code -> name) for a data profile. Run by the DATA OWNER, inside the data environment.

The output lists each distinct code with its name, and nothing else: no counts, no patient ids, no dates. It is the
same kind of metadata as the "possible values" column of MDPT's data dictionary. A hospital that has an official code
table (like MIMIC's D_ICD_DIAGNOSES) points the profile at that table instead.

Usage (from almog_work/):
    .venv/bin/python data_profile/make_code_dictionary.py <table.csv> <code column> <name column> <out.csv>
e.g. ~/data/synthea/output_1/csv/conditions.csv CODE DESCRIPTION data_profile/dictionaries/synthea_conditions.csv
"""
import csv
import sys


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__.split("Usage")[1])
    source, code_col, name_col, out = sys.argv[1:]
    codes = {}
    with open(source, encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            code, name = (row.get(code_col) or "").strip(), (row.get(name_col) or "").strip()
            if code and code not in codes:
                codes[code] = name
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["code", "description"])
        writer.writerows(sorted(codes.items(), key=lambda kv: kv[1].lower()))
    print(f"{len(codes)} codes -> {out}")


if __name__ == "__main__":
    main()
