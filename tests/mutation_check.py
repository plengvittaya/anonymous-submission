"""Simple mutation testing for rules R1-R4: each mutant changes one line of src/rules.py or src/items.py,
and the unit tests must fail ("kill" the mutant). Usage (from the repository root): python tests/mutation_check.py"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUTANTS = [  # (file, original, mutated, description)
    ("rules.py", "(13 - i)", "(12 - i)", "R1: wrong checksum weights"),
    ("rules.py", "(11 - s % 11) % 10", "(11 - s % 11)", "R1: check digit not reduced mod 10"),
    ("rules.py", "len(t) != 13", "len(t) != 12", "R1: wrong tax-ID length"),
    ("rules.py", "d != BUYER_TAXID:\n            cands", "True:\n            cands", "R1: buyer ID not excluded"),
    ("rules.py", "t * 7 / 107", "t * 7 / 100", "R2: VAT as 7% of total"),
    ("rules.py", "VAT_TOL = 0.06", "VAT_TOL = 0.0", "R2: no rounding tolerance"),
    ("rules.py", "VAT_TOL = 0.06", "VAT_TOL = 10.0", "R2: tolerance far too wide"),
    ("rules.py", "if y < 2400:\n            y += 543", "if y < 2400:\n            y += 0", "R3: no C.E. to B.E. conversion"),
    ("rules.py", "(y == 2569 if DATE_MONTHS == (8, 10) else 2568 <= y <= 2570)", "True", "R3: any year accepted"),
    ("rules.py", "DATE_MONTHS[0] <= mo <= DATE_MONTHS[1]", "1 <= mo <= 12", "R3: frozen month window removed"),
    ("rules.py", "if 1 <= d <= 31 and DATE_MONTHS", "if 1 <= d <= 32 and DATE_MONTHS", "R3: day 32 allowed (not killable: R3 has no calendar check)"),
    ("rules.py", "barcode = d.startswith(\"885\") and not lab", "barcode = False", "v2: barcode filter removed"),
    ("rules.py", "if not f.get(\"date\"):", "if False:", "Gate: missing date ignored"),
    ("rules.py", "if not taxid_valid(f.get(\"taxid\")):", "if False:", "Gate: R1 ignored"),
    ("items.py", "SUM_TOL = 0.06", "SUM_TOL = 1000.0", "R4: sum check always passes"),
    ("items.py", "if abs(s - tgt) < SUM_TOL:\n            return its, True", "if True:\n            return its, True", "R4: no sum check"),
    ("items.py", "return its, False", "return its, True", "R4: never fails"),
]

def run(tmp):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", os.path.join(tmp, "tests")],
                       capture_output=True, text=True)
    return r.returncode != 0

killed = 0
for f, a, b, desc in MUTANTS:
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(ROOT, "src"), os.path.join(tmp, "src"))
        os.makedirs(os.path.join(tmp, "tests")); shutil.copy(os.path.join(ROOT, "tests", "test_rules.py"), os.path.join(tmp, "tests"))
        p = os.path.join(tmp, "src", f); src = open(p, encoding="utf-8").read()
        if a not in src: print(f"SKIP  {desc} (pattern not found)"); continue
        open(p, "w", encoding="utf-8").write(src.replace(a, b, 1))
        k = run(tmp); killed += k
        print(f"{'KILLED ' if k else 'SURVIVED'} {desc}")
print(f"\nMutation score: {killed}/{len(MUTANTS)}")
