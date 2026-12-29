# Accounting-rule gating for Thai purchase tax invoices — code release

Code for the paper *"Accounting Rules as an Acceptance Gate for OCR and Vision-Language Model Extraction of Purchase Tax Invoices: A Case Study of a Thai Construction Company"*. Table, figure and section numbers below follow the submitted manuscript; numbers with an S are in its Supplementary Material.

## What is included
| File | Purpose |
|---|---|
| `src/rules.py` | Header extraction and rules R1 (supplier tax-ID checksum), R2 (VAT = 7/107 × total; net = total − VAT), R3 (date), R5 (the buyer's own 13-digit tax ID is printed on the page, Revenue Code s. 86/4; spaces, tabs and dashes are ignored, and the rule fails closed when `BUYER_TAX_ID` is not set) and R6 (the page must not say it is not a tax invoice, Revenue Code s. 86/4: after removing whitespace and composing a decomposed sara am, the text must not match `(ไม่|มิ)ใช[่้]?[ใไ]?[บน]?[กค]ำกับ` or contain "NOT A TAX INVOICE"; the title itself is not required). `RULES_VERSION = 1` reproduces the rules of the paper's main results; `2` enables the post-hoc rules (Thai month names, date/tax ID next to their labels, 885 barcodes skipped), and R5 and R6 apply to both; `RULE_R5` and `RULE_R6` switch R5 and R6 off to reproduce the earlier R1–R4 and R1–R5 gates; `DATE_MONTHS` controls the date range ((1, 12) with B.E. 2568–2570 is the final rule) |
| `src/items.py` | Line-item solver (qty × price − discount = amount) and R4 sum-check |
| `src/codes.py` | Product-code extraction: text order (M1–M3) and layout-aware M4 |
| `src/run_*.py` | Recognizers: Tesseract (M1), EasyOCR (M2), PaddleOCR (M3/M4), Typhoon OCR local/API (M6/M7) |
| `src/degrade.py` | Image-quality levels Q2–Q4 (seeded per page) |
| `src/eval2.py`, `eval_items.py`, `eval_quality.py` | Extraction accuracy (RQ1, RQ2) |
| `src/gate_eval.py`, `level_a.py` | Gates G0/G1/G2, confidence and agreement baselines, strata, bootstrap, McNemar (RQ3) |
| `src/analysis2.py` | Supplier master-list simulation, tolerance sensitivity, error taxonomy |
| `src/ablation.py` | Incremental ablation of M4 |
| `src/threshold_sweep.py` | Sensitivity of M4 to the re-read confidence cut-off (0.70–0.95, Table S4) |
| `src/test_eval.py`, `eval_v2.py` | The two further months (August/September) against the manual reports; rules v1 vs v2 |
| `src/build_adj.py` | Double-entry ground truth: manual report (entry A) vs. image transcription (entry B), list of disagreements for adjudication |
| `src/run_typhoon2_lp.py` | Typhoon OCR 2 with token log-probabilities, temperature 0 (confidence baseline, run-to-run variation) |
| `src/lp_gate.py` | Typhoon OCR 2 token log-probability gates vs. G2, and run-to-run comparison (Table 6) |
| `src/sgr_check.py`, `data/m4_conf_gates.json` | Selection with guaranteed risk on PaddleOCR confidence vs G2 (Section 4.3) |
| `src/cost_center.py` | Coverage of the two further months by cost center: rules v2 (Section S8), or G2 with `RULES_VERSION=1` (value shares in Section 4.6). A report row whose amounts equal those of an accepted invoice is counted too, so the row counts can exceed the paper's by one or two; the value shares are the same |
| `src/build_form.py`, `compare_gt.py` | Optional double-entry forms for human annotators |
| `src/fig_rc.py` | Figure 4 (risk–coverage) from `gates.json` and `data/gate_decisions_dev.csv` |
| `src/error_catch.py` | Wrong readings rejected by G2 (Section 4.3.1) and the exact McNemar test of G2 against the confidence gates, also within the invoices that pass G0 (Section 4.3.2), from `data/gate_decisions_dev.csv` and `data/m4_conf_gates.json` |
| `src/header_only.py`, `data/header_only_decisions.csv` | Header-only gate (Section 4.6): per-invoice decisions of G0, the printed-net check and G2 for M4 and M7 on the 192 invoices of the three months; no amounts or supplier identities. The script needs the private data |
| `src/header_only_table.py` | Table 7 from `data/header_only_decisions.csv` |
| `src/supplier_cluster.py`, `data/supplier_clusters.csv` | Lower bounds that allow for several invoices from one supplier (Section 4.4) and the supplier-level test of H3 (Section 4.3.2); the CSV holds only accepted and wrong counts per anonymous supplier cluster |
| `src/bounds_check.py` | Exact zero-error 95% bounds (Table 5, Sections 4.4, 5.3), error-free acceptances needed for an upper bound below 5% (72), and the H1 power note (exact McNemar p for 5 and 6 gains, Section 5.1); inputs are counts from the paper, no data needed |
| `src/inject_errors.py` | Injected-error test (Section 4.3.3, Table S13): raises each digit of each amount of the accepted invoices by one (9 becomes 0), one digit at a time, and counts wrong acceptances. With `ALL_DIGITS=1` every digit is replaced with each of the nine others, and the output also counts errors of 1 baht or more and those left when the net amount must be printed. The paper's counts are from Python 3.13; Python before 3.12 adds floats differently, and three more changes of exactly 0.06 baht then pass for M7. Set `S` to the experiment folder and `MR` to the October report |
| `src/simulate_misreadings.py` | Synthetic stress test of R2 and R4 on 1,000 generated invoices (Section 4.3.3, Table S14); needs no company data |
| `src/fig_quality.py`, `data/accuracy_by_level.csv` | Figure 3 and Table S6: accuracy by image-quality level with 95% intervals |
| `data/gate_decisions_dev.csv` | Per-invoice G2 (R1–R6) decisions for the development month (invoice number 1–78, level, recognizer, flags, accepted, monetarily correct) for all 16 combinations (M1, M4, M6 and M7 at Q1–Q4); no amounts or supplier identities. `single_item` is 1 for the 36 single-item invoices and the 4 POS slips (`pos_slip` = 1); `not_tax_invoice` is 1 for the two documents printed "not a tax invoice", which R6 rejects |
| `data/photo_classification.csv` | The 46 real photographs (Section 4.5): 29 full tax invoices (printed title, machine-printed amounts) and 17 other documents, classified by inspecting each photograph; borderline cases are marked |
| `data/rerun_2026-12-10_R6.md` | Effect of adding R6 on the development month (R1–R5 → R1–R6); the R1–R6 gate gives the numbers in the paper |
| `data/rerun_2026-12-06.md` | Earlier summary of a complete PaddleOCR re-run (pages of the two further months, Q2–Q4, photographs) under the R1–R4 gate; superseded by the R1–R6 numbers, and its table and section numbers are those of an earlier draft |
| `src/eval_photos.py`, `photos_upright.py` | Photo evaluation for any OCR folder (first narrow or widened R3 date window) and the upright.py driver |
| `src/heldout_summary.py`, `dev_union.py`, `compare_archive.py` | August and September results (Table S16) and the either-engine union for the two further months; development-set unions; check that a PaddleOCR re-run reproduces archived output |
| `src/eval_photo_vlm.py`, `data/photo_vlm_decisions_2026-12-10.csv`, `data/photo_vlm_2026-12-10.md` | Exploratory follow-up to Section 4.5 (10 Dec 2026): M6 and M7 on the corrected photographs. With R1–R6, M7 corrected accepts 18 of 26 invoices, M6 raw 12 and M6 corrected 17; all conditions together 22/26 (19/23 without the invoices of g-02, g-04 and g-11), 0 wrong. Chosen after the earlier photo results were known; per-photo decisions without amounts. Results by condition are in Table S19. Photograph g-08 is marked as not correct because its invoice is dated outside the three months and had no reference in the script; a check against the image showed that uncorrected M4 read its net amount, VAT and total correctly |
| `src/upright.py` | Photo pre-processing: page detection + perspective correction, 90° orientation, deskew (Section 4.5, real photographs) |
| `src/photos_rectify.py`, `src/make_photo_split.py`, `data/photo_split.csv` | Exploratory follow-up to Section 4.5 (7 Dec 2026): an edge-based page rectifier developed on a seeded split-half of the 29 invoice photographs (dev 13 / test 13 invoice groups, seed 20261207) and run once on the test half. It gave no gain over `upright.py` (with R1–R5, 3 of 11 unexposed test photographs accepted by both; dev 4 of 13 by both) |

## Note on the two further months
August and September were scored after the rules had been developed on October. The widened date window (R3) and R5 were set after these months had been seen, so they are not an independent test (Section 3.8); the paper pools them with October in a retrospective evaluation (Section 4.4).

## Data
The invoices are real business documents of a partner company and cannot be released. Supplier names and tax IDs are confidential.
`data/` describes the expected layout: `pages/g-XX.png` (200-dpi grayscale pages), `q/Q2–Q4/` (degraded copies),
`ocr_<engine>/pXX.json` (OCR output with `text`, `sec`, and for PaddleOCR `lines` with `box` and `conf`), `data.py` (ground-truth list `B` of invoices: pages, date, invoice no., supplier, tax ID, net, VAT, total, line items), `reports/` (the company's monthly purchase-tax reports, .xlsx) and `test/<month>/` (pages and OCR outputs of the two further months).

Scripts are run from `src/` and expect the data under `src/data/` (or set `DATA_DIR`). Set the environment variable `BUYER_TAX_ID` to your own company's tax ID: it is excluded from the supplier search (R1) and must be printed on the page (R5). If it is not set, R5 rejects every page (fail closed). The ID is read from the environment only and is never stored in this repository.

## Tests
`tests/test_rules.py` checks rules R1–R6 and gate G2 on synthetic text only (no company data; the buyer and supplier tax IDs in the tests are made-up IDs with valid check digits):
checksum, VAT rounding, Buddhist Era dates, item sums, fail-closed behaviour, the barcode that passes the tax-ID checksum, the first narrow date window found on the two further months (Section 4.4), and R5 (buyer ID found or missing; spaces, dashes, tabs and Thai digits; an ID split over two lines or with one wrong digit is rejected; fail closed when `BUYER_TAX_ID` is empty; the buyer ID is still excluded from the supplier search; v2 also applies R5; G2 rejects an invoice issued to another buyer) and R6 ("not a tax invoice" in Thai and English, with spaces, line breaks, zero-width spaces, a decomposed sara am and the OCR variants ใช้/ใช, a dropped final vowel and ก read as ค; ordinary invoices and receipts, and "มิใช่" in other phrases, pass; the title is not required; v2 also applies R6).
`tests/mutation_check.py` changes one line of the rules at a time (27 mutants, 7 of them for R5 and 3 for R6) and checks that the tests fail; the current score is 26/27. The surviving mutant (allowing day 32) reflects the missing calendar check below. Each mutant runs pytest inside its own temporary folder with `--rootdir`, after a baseline check that the unmutated code passes, so that a pytest start-up error cannot be counted as a killed mutant.
One known limitation is kept as an expected failure (`xfail`): R3 does not check the calendar (e.g. 31/02). The former second `xfail` (G2 did not read "not a tax invoice", Section 4.3) now passes with R6.
```
pip install pytest
pytest -q                       # 71 passed, 1 xfailed (test_rules.py: 67 = 66 + 1 xfailed; test_upright.py: 5)
python tests/mutation_check.py  # mutation score 26/27
```
The workflow in `.github/workflows/tests.yml` runs the tests on every push.

## Requirements traceability
| ID | Requirement | Design element | Code | Evidence |
|---|---|---|---|---|
| FR1 | Supplier tax ID passes the 13-digit checksum and is not the buyer's ID | R1 | `rules.taxid_valid`, `find_taxid(_v2)` | `test_r1_*` |
| FR2 | VAT equals total × 7/107 within 0.06 baht | R2 | `rules.find_vat_total` | `test_r2_*` |
| FR3 | Date is a valid Buddhist Era date | R3 | `rules.find_date(_v2)` | `test_r3_*`, Table S16 |
| FR4 | Line items add up to the total or net amount | R4 | `items.reconcile` | `test_r4_*` |
| FR5 | The invoice is issued to the buyer: the buyer's own tax ID is printed on the page | R5 | `rules.extract(_v2)` (`buyer`), `rules.checks` | `test_r5_*`, `test_g2_rejects_*buyer*` |
| FR6 | The document does not say it is not a tax invoice | R6 | `rules.not_tax_invoice`, `rules.extract(_v2)` (`notti`), `rules.checks` | `test_r6_*`, `test_g2_rejects_receipt_marked_not_a_tax_invoice` |
| FR7 | Accept only if R1–R6 all pass; otherwise send to review (fail closed) | G2 | `gate_eval.py` | `test_g2_*`, Tables 5–7 |
| NFR1 | No accepted invoice with a monetary error | G2 | – | Tables 5–7 (lower 95% bounds) |
| NFR2 | Supplier and price data can stay on premises | M7 (local VLM) | `run_typhoon2.py` | Table 4, Section 3.10 |
| NFR3 | Runs without a GPU | M4 (CPU) | `run_paddle.py`, `codes.py` | Table 4 (time) |
| NFR4 | Every result is reproducible | `RULES_VERSION` flag, seeded degradation | `rules.py`, `degrade.py` | this README |
| NFR5 | Every decision can be audited | OCR output stored as JSON | `run_*.py` | `data/README.txt` |
| Gap | Check the calendar date | – | – | `xfail` test |

## Traceability: paper results and scripts
| Paper | Research question | Script(s) |
|---|---|---|
| Section 3.3, ground truth; Section 4.7, errors in the manual report | – | `build_adj.py` (entry A vs. entry B), `build_form.py`, `compare_gt.py` |
| Section 3.7, Q2–Q4 images | RQ2 | `degrade.py` |
| Table 4, ablation in Section 4.1 | RQ1 | `eval2.py`, `eval_items.py`, `ablation.py` |
| Figure 3, Table S6 | RQ2 | `eval_quality.py`, `level_a.py`, `fig_quality.py` |
| Table 5, Table 6, Figure 4 | RQ3 | `gate_eval.py`, `level_a.py`, `lp_gate.py`, `fig_rc.py`, `error_catch.py` |
| Tolerances (Section 4.4.2, Table S15) | RQ3 | `analysis2.py` |
| August and September (Section 4.4, Table S16) | RQ3 | `test_eval.py`, `heldout_summary.py` (also the either-engine union) |
| Table 7, three months and the header-only gate (Section 4.6) | RQ3 | `header_only.py`, `header_only_table.py` |
| Section S8, rules v2 | RQ3 | `eval_v2.py` (`RULES_VERSION = 2`) |
| Sections 4.6 and S8, value shares and cost centers | – | `cost_center.py` |
| Section 4.5, real photographs | RQ2/RQ3 | `upright.py`, `photos_upright.py`, `run_paddle.py`, `run_typhoon2.py`, `eval_photos.py`; classes in `data/photo_classification.csv` |
| Table S4, re-read cut-off | RQ1 | `threshold_sweep.py` |
| Section 4.3.3, injected errors (Tables S13 and S14) | RQ3 | `inject_errors.py`, `simulate_misreadings.py` |
| Section 3.6, mutation score | – | `tests/mutation_check.py` |
| Rules R1–R6 | – | `rules.py`, `items.py`, tested in `tests/test_rules.py` |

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
