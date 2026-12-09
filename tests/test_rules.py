"""Unit tests for the accounting rules R1-R6 and the G2 gate.

All inputs are synthetic; no company data is used. Run from the repository root:
    pip install pytest && pytest -q
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import items  # noqa: E402
import rules  # noqa: E402


def make_taxid(prefix12):
    """Append the Thai tax-ID check digit to a 12-digit prefix."""
    s = sum(int(prefix12[i]) * (13 - i) for i in range(12))
    return prefix12 + str((11 - s % 11) % 10)


SUPPLIER = make_taxid("010555512347")   # synthetic supplier
BUYER = make_taxid("057556698761")      # synthetic buyer (own company)
BARCODE = make_taxid("885123456789")    # EAN-13-like code that also passes the tax-ID checksum


@pytest.fixture(autouse=True)
def reset_rules():
    v, m, b, r5, r6 = rules.RULES_VERSION, rules.DATE_MONTHS, rules.BUYER_TAXID, rules.RULE_R5, rules.RULE_R6
    rules.BUYER_TAXID = BUYER
    rules.RULE_R5 = True
    rules.RULE_R6 = True
    yield
    rules.RULES_VERSION, rules.DATE_MONTHS, rules.BUYER_TAXID, rules.RULE_R5, rules.RULE_R6 = v, m, b, r5, r6


def invoice(total="1,070.00", vat="70.00", base="1,000.00", date="15/10/2569", taxid=SUPPLIER, extra="", buyer=BUYER):
    return (f"ใบกำกับภาษี/ใบเสร็จรับเงิน\nเลขประจำตัวผู้เสียภาษี {taxid}\nวันที่ {date}\n"
            f"ผู้ซื้อ เลขประจำตัวผู้เสียภาษี {buyer}\n{extra}"
            f"มูลค่าสินค้า {base}\nภาษีมูลค่าเพิ่ม {vat}\nรวมทั้งสิ้น {total}\n")


def g2(text, amounts):
    f = rules.extract(text)
    its = [{"amount": a} for a in amounts]
    ok_sum = bool(its) and f["total"] is not None and items.reconcile(its, f["total"], f["base"])[1]
    return not rules.checks(f) and ok_sum


# ---------------- R1: tax-ID checksum ----------------
def test_r1_valid_checksum():
    assert rules.taxid_valid(SUPPLIER)

@pytest.mark.parametrize("bad", [SUPPLIER[:-1] + str((int(SUPPLIER[-1]) + 1) % 10), SUPPLIER[:12], "abc", None])
def test_r1_rejects_invalid(bad):
    assert not rules.taxid_valid(bad)

def test_r1_buyer_id_is_not_taken_as_supplier():
    text = f"ผู้ซื้อ เลขประจำตัวผู้เสียภาษี {BUYER}\n" + invoice()
    assert rules.find_taxid(text) == SUPPLIER

@pytest.mark.parametrize("prefix", ["010555512347", "057399912345", "310990012345", "123456789012"])
def test_r1_checksum_matches_revenue_department_formula(prefix):
    good = make_taxid(prefix)
    assert rules.taxid_valid(good)
    assert not rules.taxid_valid(good[:-1] + str((int(good[-1]) + 1) % 10))


# ---------------- R2: VAT = total x 7/107 ----------------
def test_r2_finds_consistent_total_and_vat():
    f = rules.extract(invoice())
    assert (f["total"], f["vat"], f["base"]) == (1070.0, 70.0, 1000.0)

def test_r2_accepts_satang_rounding():
    f = rules.extract(invoice(total="251.00", vat="16.42", base="234.58"))   # 251 x 7/107 = 16.4206
    assert f["vat"] == 16.42 and not rules.checks(f)

def test_r2_rejects_vat_off_by_half_a_baht():
    f = rules.extract(invoice(total="1,070.00", vat="70.50", base="999.50"))
    assert f["vat"] is None

def test_r2_rejects_inconsistent_vat():
    f = rules.extract(invoice(total="1,000.00", vat="80.00", base="920.00"))
    assert f["vat"] is None and "ไม่พบยอดรวม/VAT" in rules.checks(f)


# ---------------- R3: date ----------------
def test_r3_buddhist_era_date():
    assert rules.extract(invoice(date="15/10/2569"))["date"] == "15/10/2569"

def test_r3_christian_era_is_converted():
    assert rules.extract(invoice(date="15/10/2026"))["date"] == "15/10/2569"

def test_r3_first_date_window_encodes_development_months():
    """Regression test for the hidden dependency found on the two further months (Section 4.4)."""
    rules.DATE_MONTHS = (8, 10)
    assert rules.extract(invoice(date="15/05/2569"))["date"] is None
    rules.DATE_MONTHS = (1, 12)
    assert rules.extract(invoice(date="15/05/2569"))["date"] == "15/05/2569"

def test_r3_rejects_year_outside_window():
    rules.DATE_MONTHS = (1, 12)
    assert rules.extract(invoice(date="15/10/2560"))["date"] is None

def test_r3_v2_reads_thai_month_names_and_skips_due_date():
    rules.RULES_VERSION = 2
    text = invoice(date="15 พ.ค. 2569", extra="วันครบกำหนดชำระ 30/06/2569\n")
    assert rules.extract(text)["date"] == "15/05/2569"

@pytest.mark.xfail(strict=True, reason="known limitation: R3 checks day <= 31, not the calendar")
def test_r3_rejects_impossible_calendar_date():
    rules.DATE_MONTHS = (1, 12)
    assert rules.extract(invoice(date="31/02/2569"))["date"] is None


# ---------------- R4: item sum ----------------
def test_r4_items_sum_to_net():
    assert items.reconcile([{"amount": 600.0}, {"amount": 400.0}], 1070.0, 1000.0)[1]

def test_r4_items_sum_to_total():
    assert items.reconcile([{"amount": 1070.0}], 1070.0, 1000.0)[1]

def test_r4_rejects_missing_item():
    assert not items.reconcile([{"amount": 600.0}], 1070.0, 1000.0)[1]

def test_r4_drops_one_extra_row_such_as_a_discount_line():
    its, ok = items.reconcile([{"amount": 600.0}, {"amount": 400.0}, {"amount": 51.0}], 1070.0, 1000.0)
    assert ok and len(its) == 2


# ---------------- R5: buyer's own tax ID printed on the page ----------------
R5_MSG = "ไม่พบเลขผู้ซื้อ (R5)"

def test_r5_buyer_found():
    f = rules.extract(invoice())
    assert f["buyer"] is True and not rules.checks(f)

def test_r5_rejects_page_without_buyer_id():
    f = rules.extract(invoice(buyer="-"))
    assert f["buyer"] is False and R5_MSG in rules.checks(f)

@pytest.mark.parametrize("fmt", [
    lambda b: f"{b[0]} {b[1:5]} {b[5:10]} {b[10:12]} {b[12]}",      # spaced, as printed on many forms
    lambda b: f"{b[0]}-{b[1:5]}-{b[5:10]}-{b[10:12]}-{b[12]}",      # dashed
    lambda b: f"{b[:6]}\t{b[6:]}",                                   # tab from OCR layout
])
def test_r5_ignores_spaces_tabs_and_dashes(fmt):
    assert rules.extract(invoice(buyer=fmt(BUYER)))["buyer"]

def test_r5_reads_thai_digits():
    thai = BUYER.translate(str.maketrans("0123456789", "๐๑๒๓๔๕๖๗๘๙"))
    assert rules.extract(invoice(buyer=thai))["buyer"]

def test_r5_id_split_over_two_lines_is_not_found():
    assert not rules.extract(invoice(buyer=BUYER[:6] + "\n" + BUYER[6:]))["buyer"]

def test_r5_one_wrong_digit_is_rejected():
    bad = BUYER[:5] + str((int(BUYER[5]) + 1) % 10) + BUYER[6:]
    assert R5_MSG in rules.checks(rules.extract(invoice(buyer=bad)))

def test_r5_fails_closed_when_buyer_id_is_not_configured():
    rules.BUYER_TAXID = ""
    f = rules.extract(invoice())
    assert f["buyer"] is False and R5_MSG in rules.checks(f)

def test_r5_buyer_id_is_still_excluded_from_supplier_search():
    f = rules.extract(invoice(taxid="-"))
    assert f["buyer"] and f["taxid"] is None

def test_r5_can_be_switched_off():
    rules.RULE_R5 = False
    assert not rules.checks(rules.extract(invoice(buyer="-")))

def test_r5_applies_to_rules_v2():
    rules.RULES_VERSION = 2
    assert rules.extract(invoice())["buyer"]
    assert R5_MSG in rules.checks(rules.extract(invoice(buyer="-")))

def test_r5_missing_buyer_field_fails_closed():
    f = rules.extract(invoice()); del f["buyer"]
    assert R5_MSG in rules.checks(f)


# ---------------- R6: page printed "not a tax invoice" (Revenue Code s.86/4) ----------------
R6_MSG = "ระบุว่าไม่ใช่ใบกำกับภาษี (R6)"

@pytest.mark.parametrize("title", [
    "ไม่ใช่ ใบกำกับภาษี",
    "มิใช่ใบกำกับภาษี",
    "ไม่ใช่ใบก\u0e4d\u0e32กับภาษี",      # sara am typed as nikhahit + sara aa (decomposed)
    "ไม่ใช้ใบกำกับภาษี",                    # OCR: wrong tone mark
    "ไม่ใชใบกำกับภาษ",                      # OCR: tone mark and final vowel dropped
    "ไม่ใช่ใบคำกับภาษี",                    # OCR: ก read as ค
    "ไม่ใช่\u200bใบกำกับภาษี",             # zero-width space between words
    "NOT A TAX INVOICE",
    "Not a tax\ninvoice",
])
def test_r6_catches_not_a_tax_invoice(title):
    assert rules.not_tax_invoice(title)
    f = rules.extract(invoice(extra=title + "\n"))
    assert f["notti"] is True and R6_MSG in rules.checks(f)

@pytest.mark.parametrize("text", ["ใบกำกับภาษี", "ใบเสร็จรับเงิน", "ผู้รับเงินมิใช่ผู้จ่าย", "TAX INVOICE", "", None])
def test_r6_passes_ordinary_pages(text):
    assert not rules.not_tax_invoice(text)

def test_r6_passes_ordinary_invoice():
    f = rules.extract(invoice())
    assert f["notti"] is False and R6_MSG not in rules.checks(f)

def test_r6_does_not_need_the_title():
    text = invoice().replace("ใบกำกับภาษี/ใบเสร็จรับเงิน\n", "")
    assert not rules.checks(rules.extract(text))

def test_r6_can_be_switched_off():
    rules.RULE_R6 = False
    assert not rules.checks(rules.extract(invoice(extra="ไม่ใช่ใบกำกับภาษี\n")))

def test_r6_applies_to_rules_v2():
    rules.RULES_VERSION = 2
    assert R6_MSG in rules.checks(rules.extract(invoice(extra="มิใช่ใบกำกับภาษี\n")))


# ---------------- G2 = R1-R6, fail closed ----------------
def test_g2_accepts_consistent_invoice():
    assert g2(invoice(), [600.0, 400.0])

def test_g2_fails_closed_on_empty_text():
    assert rules.checks(rules.extract("")) and not g2("", [])

def test_g2_rejects_single_misread_digit_in_total():
    assert not g2(invoice(total="1,076.00"), [600.0, 400.0])

def test_g2_rejects_when_an_item_is_missed():
    assert not g2(invoice(), [600.0])

def test_g2_rejects_missing_date():
    assert not g2(invoice(date="--"), [600.0, 400.0])

def test_g2_rejects_page_without_buyer_id():
    assert not g2(invoice(buyer="-"), [600.0, 400.0])

def test_g2_rejects_invoice_issued_to_another_buyer():
    other = make_taxid("010555599990")
    assert not g2(invoice(buyer=other), [600.0, 400.0])

def test_g2_rejects_invalid_supplier_tax_id():
    bad = SUPPLIER[:-1] + str((int(SUPPLIER[-1]) + 1) % 10)
    assert not g2(invoice(taxid=bad), [600.0, 400.0])

def test_v2_never_returns_an_unlabelled_barcode():
    rules.RULES_VERSION = 2
    assert rules.extract(f"{BARCODE} สินค้า\nรวม 1,070.00\n")["taxid"] is None

def test_v2_skips_barcode_that_passes_tax_id_checksum():
    assert rules.taxid_valid(BARCODE)
    text = f"{BARCODE} สินค้า\n" + invoice()
    rules.RULES_VERSION = 1
    assert rules.extract(text)["taxid"] == BARCODE       # v1 can be fooled
    rules.RULES_VERSION = 2
    assert rules.extract(text)["taxid"] == SUPPLIER      # v2 reads the labelled ID

def test_g2_rejects_receipt_marked_not_a_tax_invoice():   # R6
    text = invoice().replace("ใบกำกับภาษี/ใบเสร็จรับเงิน", "ใบเสร็จรับเงิน (ไม่ใช่ใบกำกับภาษี)")
    assert not g2(text, [600.0, 400.0])
