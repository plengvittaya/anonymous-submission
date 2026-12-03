# Accounting-rule gating for Thai purchase tax invoices — code release

Code for the paper *"Accounting Rules as an Acceptance Gate for OCR and Vision-Language Model Extraction of Thai Construction Purchase Tax Invoices"* (under review at the Journal of Current Science and Technology).

## What is included
| File | Purpose |
|---|---|
| `src/rules.py` | Header extraction and rules R1 (tax-ID checksum), R2 (VAT = 7/107 × total; net = total − VAT), R3 (date). `RULES_VERSION = 1` reproduces the frozen rules; `2` enables the post-hoc rules (Thai month names, date/tax ID next to their labels, 885 barcodes skipped); `DATE_MONTHS` controls the date range |
| `src/items.py` | Line-item solver (qty × price − discount = amount) and R4 sum-check |
| `src/codes.py` | Product-code extraction: text order (M1–M3) and layout-aware M4 |
| `src/run_*.py` | Recognizers: Tesseract (M1), EasyOCR (M2), PaddleOCR (M3/M4), Typhoon OCR local/API (M6/M7) |
| `src/degrade.py` | Image-quality levels Q2–Q4 (seeded per page) |
| `src/eval2.py`, `eval_items.py`, `eval_quality.py` | Extraction accuracy (RQ1, RQ2) |
| `src/gate_eval.py`, `level_a.py` | Gates G0/G1/G2, confidence and agreement baselines, strata, bootstrap, McNemar (RQ3) |
| `src/analysis2.py` | Supplier master-list simulation, tolerance sensitivity, error taxonomy |
| `src/ablation.py` | Incremental ablation of M4 |
| `src/threshold_sweep.py` | Sensitivity of M4 to the re-read confidence cut-off (0.70–0.95, Section 3.6) |
| `src/test_eval.py`, `eval_v2.py` | Held-out test (August/September) against the manual reports; rules v1 vs v2 |
| `src/build_adj.py` | Double-entry ground truth: manual report (entry A) vs. image transcription (entry B), list of disagreements for adjudication |
| `src/run_typhoon2_lp.py` | Typhoon OCR 2 with token log-probabilities, temperature 0 (confidence baseline, run-to-run variation) |
| `src/lp_gate.py` | Typhoon OCR 2 token log-probability gates vs. G2, and run-to-run comparison (Table 7) |
| `src/cost_center.py` | Held-out coverage by cost center, rules v2 (Section 4.5) |
| `src/build_form.py`, `compare_gt.py` | Optional double-entry forms for human annotators |
| `src/fig_rc.py` | Figure 4 (risk–coverage) from `gates.json` |
| `src/inject_errors.py` | Injected-error test: changes each digit of each amount of accepted invoices, one at a time, and counts wrong acceptances (Section 4.3; set `S` to the experiment folder and `MR` to the October report) |
| `data/gate_decisions_dev.csv` | Per-invoice G2 decisions for the development month (invoice number 1–78, level, recognizer, single-item/POS/non-tax flags, accepted, monetarily correct); no amounts or supplier identities |
| `src/upright.py` | Photo pre-processing: page detection + perspective correction, 90° orientation, deskew (Section 4.4, real photographs) |

## Data
The invoices are real business documents of a partner company and cannot be released. Supplier names and tax IDs are confidential.
`data/` describes the expected layout: `pages/g-XX.png` (200-dpi grayscale pages), `q/Q2–Q4/` (degraded copies),
`ocr_<engine>/pXX.json` (OCR output with `text`, `sec`, and for PaddleOCR `lines` with `box` and `conf`), `data.py` (ground-truth list `B` of invoices: pages, date, invoice no., supplier, tax ID, net, VAT, total, line items), `reports/` (the company's monthly purchase-tax reports, .xlsx) and `test/<month>/` (held-out pages and OCR outputs).

Scripts are run from `src/` and expect the data under `src/data/` (or set `DATA_DIR`). Set `BUYER_TAX_ID` to your own company's tax ID so that it is not taken as the supplier's.

## Tests
`tests/test_rules.py` checks rules R1–R4 and gate G2 on synthetic text only (no company data):
checksum, VAT rounding, Buddhist Era dates, item sums, fail-closed behaviour, the barcode that passes the tax-ID checksum, and the frozen date rule found on held-out data (Section 4.4).
`tests/mutation_check.py` changes one line of the rules at a time (17 mutants) and checks that the tests fail; the current score is 16/17. The surviving mutant (allowing day 32) reflects the missing calendar check below.
Two known limitations are kept as expected failures (`xfail`): R3 does not check the calendar (e.g. 31/02), and G2 does not read the document title ("not a tax invoice", Section 4.3).
```
pip install pytest
pytest -q                       # 36 passed, 2 xfailed (test_rules.py: 31 + 2 xfailed; test_upright.py: 5)
python tests/mutation_check.py  # mutation score 16/17
```
The workflow in `.github/workflows/tests.yml` runs the tests on every push.

## Requirements traceability
| ID | Requirement | Design element | Code | Evidence |
|---|---|---|---|---|
| FR1 | Supplier tax ID passes the 13-digit checksum and is not the buyer's ID | R1 | `rules.taxid_valid`, `find_taxid(_v2)` | `test_r1_*` |
| FR2 | VAT equals total × 7/107 within 0.06 baht | R2 | `rules.find_vat_total` | `test_r2_*` |
| FR3 | Date is a valid Buddhist Era date | R3 | `rules.find_date(_v2)` | `test_r3_*`, Table 8 |
| FR4 | Line items add up to the total or net amount | R4 | `items.reconcile` | `test_r4_*` |
| FR5 | Accept only if R1–R4 all pass; otherwise send to review (fail closed) | G2 | `gate_eval.py` | `test_g2_*`, Tables 6–8 |
| NFR1 | No accepted invoice with a monetary error | G2 | – | Tables 6–8 (lower 95% bounds) |
| NFR2 | Supplier and price data can stay on premises | M7 (local VLM) | `run_typhoon2.py` | Table 4, Section 3.11 |
| NFR3 | Runs without a GPU | M4 (CPU) | `run_paddle.py`, `codes.py` | Table 4 (time) |
| NFR4 | Every result is reproducible | `RULES_VERSION` flag, seeded degradation | `rules.py`, `degrade.py` | this README |
| NFR5 | Every decision can be audited | OCR output stored as JSON | `run_*.py` | `data/README.txt` |
| Gap | Reject documents titled "not a tax invoice"; check the calendar date | – | – | `xfail` tests |

## Traceability: paper results and scripts
| Paper | Research question | Script(s) |
|---|---|---|
| Section 3.4, ground truth | – | `build_adj.py` (entry A vs. entry B), `build_form.py`, `compare_gt.py` |
| Section 3.8, Q2–Q4 images | RQ2 | `degrade.py` |
| Table 4, ablation in Section 4.1 | RQ1 | `eval2.py`, `eval_items.py`, `ablation.py` |
| Table 5 | RQ2 | `eval_quality.py`, `level_a.py` |
| Table 6, Table 7, Figure 4 | RQ3 | `gate_eval.py`, `level_a.py`, `lp_gate.py`, `fig_rc.py` |
| Tolerances, supplier list (Section 4.3) | RQ3 | `analysis2.py` |
| Table 8, held-out months | RQ3 | `test_eval.py` |
| Section 4.5, rules v2 | RQ3 | `eval_v2.py` (`RULES_VERSION = 2`) |
| Section 4.5, cost centers | – | `cost_center.py` |
| Section 4.4, real photographs | RQ2/RQ3 | `upright.py` + `run_paddle.py`, `run_typhoon2.py`, `rules.py`, `items.py` |
| Section 3.6, re-read cut-off | RQ1 | `threshold_sweep.py` |
| Section 4.3, injected errors | RQ3 | `inject_errors.py` |
| Section 3.7, mutation score | – | `tests/mutation_check.py` |
| Rules R1–R4 | – | `rules.py`, `items.py`, tested in `tests/test_rules.py` |

## Run order
```
python src/degrade.py                     # Q2–Q4 images
python src/run_paddle.py pages ocr_paddle # and run_tess.py, run_easy.py, run_typhoon2.py
python src/eval2.py && python src/eval_items.py && python src/eval_quality.py
python src/gate_eval.py && python src/level_a.py && python src/analysis2.py && python src/ablation.py
```
Typhoon OCR 2 (2B, GGUF Q8_0) was served locally with llama.cpp:
`llama-server -hf typhoon-ai/typhoon-ocr2-2b-GGUF:Q8_0 --jinja --reasoning off -c 32768 --image-max-tokens 16384 -ngl 999 --port 8080`

## License
MIT (code).

## Citation
If you use this code, please cite the paper above (citation details will be added after publication).
# Accounting-rule gating for Thai purchase tax invoices — code release

Code for the paper *"Accounting Rules as an Acceptance Gate for OCR and Vision-Language Model Extraction of Thai Construction Purchase Tax Invoices"* (under review at the Journal of Current Science and Technology).

## What is included
| File | Purpose |
|---|---|
| `src/rules.py` | Header extraction and rules R1 (tax-ID checksum), R2 (VAT = 7/107 × total; net = total − VAT), R3 (date). `RULES_VERSION = 1` reproduces the frozen rules; `2` enables the post-hoc rules (Thai month names, date/tax ID next to their labels, 885 barcodes skipped); `DATE_MONTHS` controls the date range |
| `src/items.py` | Line-item solver (qty × price − discount = amount) and R4 sum-check |
| `src/codes.py` | Product-code extraction: text order (M1–M3) and layout-aware M4 |
| `src/run_*.py` | Recognizers: Tesseract (M1), EasyOCR (M2), PaddleOCR (M3/M4), Typhoon OCR local/API (M6/M7) |
| `src/degrade.py` | Image-quality levels Q2–Q4 (seeded per page) |
| `src/eval2.py`, `eval_items.py`, `eval_quality.py` | Extraction accuracy (RQ1, RQ2) |
| `src/gate_eval.py`, `level_a.py` | Gates G0/G1/G2, confidence and agreement baselines, strata, bootstrap, McNemar (RQ3) |
| `src/analysis2.py` | Supplier master-list simulation, tolerance sensitivity, error taxonomy |
| `src/ablation.py` | Incremental ablation of M4 |
| `src/test_eval.py`, `eval_v2.py` | Held-out test (August/September) against the manual reports; rules v1 vs v2 |
| `src/build_adj.py` | Double-entry ground truth: manual report (entry A) vs. image transcription (entry B), list of disagreements for adjudication |
| `src/run_typhoon2_lp.py` | Typhoon OCR 2 with token log-probabilities, temperature 0 (confidence baseline, run-to-run variation) |
| `src/lp_gate.py` | Typhoon OCR 2 token log-probability gates vs. G2, and run-to-run comparison (Table 7) |
| `src/cost_center.py` | Held-out coverage by cost center, rules v2 (Section 4.5) |
| `src/build_form.py`, `compare_gt.py` | Optional double-entry forms for human annotators |
| `src/fig_rc.py` | Figure 4 (risk–coverage) from `gates.json` |
| `src/inject_errors.py` | Injected-error test: changes each digit of each amount of accepted invoices, one at a time, and counts wrong acceptances (Section 4.3; set `S` to the experiment folder and `MR` to the October report) |
| `data/gate_decisions_dev.csv` | Per-invoice G2 decisions for the development month (invoice number 1–78, level, recognizer, single-item/POS/non-tax flags, accepted, monetarily correct); no amounts or supplier identities |
| `src/upright.py` | Photo pre-processing: page detection + perspective correction, 90° orientation, deskew (Section 4.4, real photographs) |

## Data
The invoices are real business documents of a partner company and cannot be released. Supplier names and tax IDs are confidential.
`data/` describes the expected layout: `pages/g-XX.png` (200-dpi grayscale pages), `q/Q2–Q4/` (degraded copies),
`ocr_<engine>/pXX.json` (OCR output with `text`, `sec`, and for PaddleOCR `lines` with `box` and `conf`), `data.py` (ground-truth list `B` of invoices: pages, date, invoice no., supplier, tax ID, net, VAT, total, line items), `reports/` (the company's monthly purchase-tax reports, .xlsx) and `test/<month>/` (held-out pages and OCR outputs).

Scripts are run from `src/` and expect the data under `src/data/` (or set `DATA_DIR`). Set `BUYER_TAX_ID` to your own company's tax ID so that it is not taken as the supplier's.

## Tests
`tests/test_rules.py` checks rules R1–R4 and gate G2 on synthetic text only (no company data):
checksum, VAT rounding, Buddhist Era dates, item sums, fail-closed behaviour, the barcode that passes the tax-ID checksum, and the frozen date rule found on held-out data (Section 4.4).
`tests/mutation_check.py` changes one line of the rules at a time (17 mutants) and checks that the tests fail; the current score is 16/17. The surviving mutant (allowing day 32) reflects the missing calendar check below.
Two known limitations are kept as expected failures (`xfail`): R3 does not check the calendar (e.g. 31/02), and G2 does not read the document title ("not a tax invoice", Section 4.3).
```
pip install pytest
pytest -q                       # 36 passed, 2 xfailed (test_rules.py: 31 + 2 xfailed; test_upright.py: 5)
python tests/mutation_check.py  # mutation score 16/17
```
The workflow in `.github/workflows/tests.yml` runs the tests on every push.

## Requirements traceability
| ID | Requirement | Design element | Code | Evidence |
|---|---|---|---|---|
| FR1 | Supplier tax ID passes the 13-digit checksum and is not the buyer's ID | R1 | `rules.taxid_valid`, `find_taxid(_v2)` | `test_r1_*` |
| FR2 | VAT equals total × 7/107 within 0.06 baht | R2 | `rules.find_vat_total` | `test_r2_*` |
| FR3 | Date is a valid Buddhist Era date | R3 | `rules.find_date(_v2)` | `test_r3_*`, Table 8 |
| FR4 | Line items add up to the total or net amount | R4 | `items.reconcile` | `test_r4_*` |
| FR5 | Accept only if R1–R4 all pass; otherwise send to review (fail closed) | G2 | `gate_eval.py` | `test_g2_*`, Tables 6–8 |
| NFR1 | No accepted invoice with a monetary error | G2 | – | Tables 6–8 (lower 95% bounds) |
| NFR2 | Supplier and price data can stay on premises | M7 (local VLM) | `run_typhoon2.py` | Table 4, Section 3.11 |
| NFR3 | Runs without a GPU | M4 (CPU) | `run_paddle.py`, `codes.py` | Table 4 (time) |
| NFR4 | Every result is reproducible | `RULES_VERSION` flag, seeded degradation | `rules.py`, `degrade.py` | this README |
| NFR5 | Every decision can be audited | OCR output stored as JSON | `run_*.py` | `data/README.txt` |
| Gap | Reject documents titled "not a tax invoice"; check the calendar date | – | – | `xfail` tests |

## Traceability: paper results and scripts
| Paper | Research question | Script(s) |
|---|---|---|
| Section 3.4, ground truth | – | `build_adj.py` (entry A vs. entry B), `build_form.py`, `compare_gt.py` |
| Section 3.8, Q2–Q4 images | RQ2 | `degrade.py` |
| Table 4, ablation in Section 4.1 | RQ1 | `eval2.py`, `eval_items.py`, `ablation.py` |
| Table 5 | RQ2 | `eval_quality.py`, `level_a.py` |
| Table 6, Table 7, Figure 4 | RQ3 | `gate_eval.py`, `level_a.py`, `lp_gate.py`, `fig_rc.py` |
| Tolerances, supplier list (Section 4.3) | RQ3 | `analysis2.py` |
| Table 8, held-out months | RQ3 | `test_eval.py` |
| Section 4.5, rules v2 | RQ3 | `eval_v2.py` (`RULES_VERSION = 2`) |
| Section 4.5, cost centers | – | `cost_center.py` |
| Section 4.4, real photographs | RQ2/RQ3 | `upright.py` + `run_paddle.py`, `run_typhoon2.py`, `rules.py`, `items.py` |
| Section 4.3, injected errors | RQ3 | `inject_errors.py` |
| Section 3.7, mutation score | – | `tests/mutation_check.py` |
| Rules R1–R4 | – | `rules.py`, `items.py`, tested in `tests/test_rules.py` |

## Run order
```
python src/degrade.py                     # Q2–Q4 images
python src/run_paddle.py pages ocr_paddle # and run_tess.py, run_easy.py, run_typhoon2.py
python src/eval2.py && python src/eval_items.py && python src/eval_quality.py
python src/gate_eval.py && python src/level_a.py && python src/analysis2.py && python src/ablation.py
```
Typhoon OCR 2 (2B, GGUF Q8_0) was served locally with llama.cpp:
`llama-server -hf typhoon-ai/typhoon-ocr2-2b-GGUF:Q8_0 --jinja --reasoning off -c 32768 --image-max-tokens 16384 -ngl 999 --port 8080`

## License
MIT (code).

## Citation
If you use this code, please cite the paper above (citation details will be added after publication).
