# สร้างแบบฟอร์มกรอกเฉลย (double-entry) — ไม่เติมค่าใด ๆ จากระบบ เพื่อกันการเอนเอียง
import sys, os
sys.path.insert(0, os.environ.get("DATA_DIR", "."))
import data
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule
from openpyxl.comments import Comment

FN = "TH SarabunPSK"
def f(b=False, c="000000", s=14): return Font(name=FN, bold=b, color=c, size=s)
YEL = PatternFill("solid", fgColor="FFF9C4")
HEAD = PatternFill("solid", fgColor="DDE7F0")
GREY = PatternFill("solid", fgColor="EEEEEE")
RED = PatternFill("solid", fgColor="F8D0D0")
thin = Side(style="thin", color="BBBBBB"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
NB = len(data.B); NI = 600
TAXW = "{13,12,11,10,9,8,7,6,5,4,3,2}"; TAXP = "{1,2,3,4,5,6,7,8,9,10,11,12}"

def build(path, who):
    wb = Workbook()
    # ---------- คำแนะนำ ----------
    ws = wb.active; ws.title = "คำแนะนำ"
    L = [
        ("แบบกรอกเฉลย (Ground truth) ใบกำกับภาษีซื้อ ต.ค.69 — ผู้กรอก " + who, True),
        ("", False),
        ("ข้อมูลผู้กรอก (ใช้รายงานในบทความ ไม่เปิดเผยชื่อ)", True),
        ("ชื่อ-สกุล:", False), ("ตำแหน่ง / หน้าที่:", False), ("ประสบการณ์งานบัญชี-ภาษี (ปี):", False),
        ("วันที่เริ่มกรอก – วันที่กรอกเสร็จ:", False), ("ดูภาพบิลจาก (จอคอม ขนาดกี่นิ้ว / โน้ตบุ๊ก / พิมพ์กระดาษ):", False),
        ("", False),
        ("กติกา (สำคัญต่อความน่าเชื่อถือของงานวิจัย)", True),
        ("1. กรอกจากภาพบิลในโฟลเดอร์ pages เท่านั้น (g-01.png = หน้า 1 ของ PDF) ห้ามดูผลของระบบ AI ห้ามดูรายงานภาษีซื้อเดิม", False),
        ("2. ห้ามปรึกษา / ห้ามดูไฟล์ของผู้กรอกอีกคน จนกว่าทั้งสองคนจะกรอกเสร็จ", False),
        ("3. กรอกเฉพาะช่องสีเหลือง  ช่องสีเทา = คำนวณอัตโนมัติ (ห้ามแก้)  ช่องตรวจขึ้นสีแดง = ให้ดูภาพซ้ำ แต่ถ้าบิลพิมพ์มาแบบนั้นจริง ให้กรอกตามบิลและเขียนหมายเหตุ", False),
        ("4. กรอกตามที่พิมพ์ในบิล ห้ามแก้ให้ 'ถูก' เอง  ถ้าอ่านไม่ออกจริง ให้กรอกค่าที่น่าจะใช่ที่สุด แล้วใส่ Y ในช่อง 'ไม่แน่ใจ'", False),
        ("5. เวลา: ใส่ 'เวลาที่ใช้ทั้งบิล (วินาที)' ในชีตหัวบิล = เวลาตั้งแต่เปิดดูบิลจนกรอกหัวบิลและรายการของบิลนั้นครบ ไม่นับเวลาพัก/ถูกขัดจังหวะ (ชีตรายการไม่ต้องใส่เวลา)", False),
        ("6. กรอกตามลำดับ B01 → B78 ห้ามเปิดไฟล์เดิมของปีก่อน/บิลซ้ำมาคัดลอก", False),
        ("", False),
        ("รูปแบบข้อมูล", True),
        ("• วันที่: วันที่ออกใบกำกับภาษี (ไม่ใช่วันส่งของ/วันครบกำหนด) รูปแบบ วว/ดด/ปปปป พ.ศ. เช่น 05/10/2569", False),
        ("• เลขที่ใบกำกับ: ตามที่พิมพ์ ถ้ามีเล่มที่ให้กรอก เล่ม/เลขที่ เช่น 74/03692", False),
        ("• เลขผู้เสียภาษี: ของผู้ขาย (ไม่ใช่ของบริษัทเรา) 13 หลัก ไม่มีขีด ไม่มีเว้นวรรค", False),
        ("• สาขา: 'สำนักงานใหญ่' หรือ เลขสาขาตามบิล เช่น 00001  ไม่ระบุ = เว้นว่าง", False),
        ("• เงิน: ตัวเลขล้วน ไม่ต้องใส่ , หรือ บาท  ส่วนลดเป็น % ให้กรอกในช่อง 'ส่วนลด (%)' เป็นตัวเลขไม่ต้องพิมพ์ % (เช่น 0.75)  ส่วนลดเป็นบาทกรอกช่อง 'ส่วนลด (บาท)'", False),
        ("• บิลที่ไม่แยก VAT (ราคารวม VAT เช่น ปั๊มน้ำมัน): กรอกมูลค่าก่อน VAT และ VAT ตามที่พิมพ์ ถ้าไม่ได้พิมพ์ให้เว้นว่างและเขียนหมายเหตุ", False),
        ("• รหัสสินค้า: กรอกตามที่พิมพ์ในคอลัมน์รหัสสินค้าของบิลทุกตัวอักษร (เลข 0 นำหน้าต้องคงไว้)  ไม่มีรหัส = เว้นว่าง  มีรหัส 2 แบบ = กรอกรหัสในคอลัมน์รหัส อีกรหัสใส่หมายเหตุ", False),
        ("• รายการสินค้า: 1 แถว = 1 บรรทัดสินค้าในบิล เรียงตามลำดับในบิล  ส่วนลดท้ายบิล/ค่าขนส่ง ให้กรอกเป็นแถวแยก และเขียนหมายเหตุ  คืนสินค้า = จำนวนเงินติดลบตามบิล", False),
        ("• บิลที่มีหลายหน้า (เช่น สำเนา) ให้กรอกครั้งเดียว  ถ้าเห็นว่าการแบ่งหน้าเป็นบิลไม่ถูก ให้เขียนในหมายเหตุ", False),
        ("• เอกสารที่ไม่ใช่ใบกำกับภาษี (เช่น ใบเสร็จ/บิลเงินสด) ก็ให้กรอก และเลือกประเภทเอกสารให้ตรง", False),
        ("", False),
        ("ตัวอย่างการกรอก (ข้อมูลสมมุติ — ไม่ต้องกรอกในชีตนี้ ให้ไปกรอกในชีต 'หัวบิล' และ 'รายการ')", True),
    ]
    for i, (t, b) in enumerate(L, 1):
        ws.cell(i, 1, t).font = f(b, s=16 if i == 1 else 14)
    for rr in range(4, 9):
        ws.cell(rr, 5).fill = YEL; ws.cell(rr, 5).border = BOX
        ws.merge_cells(start_row=rr, start_column=5, end_row=rr, end_column=8)
    EXH = ["BillID", "หน้าใน PDF", "ประเภทเอกสาร", "วันที่ (พ.ศ.)", "เลขที่ใบกำกับ", "ผู้ขาย", "เลขผู้เสียภาษีผู้ขาย",
           "สาขา", "มูลค่าก่อน VAT", "VAT", "ยอดรวม", "ไม่แน่ใจ (Y)", "หมายเหตุ", "เวลาที่ใช้ทั้งบิล (วินาที)"]
    EXR = ["B99", "9", "ใบกำกับภาษีเต็มรูป", "05/10/2569", "IV6910-0123", "หจก.ตัวอย่างวัสดุ", "1234567890121",
           "สำนักงานใหญ่", 934.58, 65.42, 1000, "", "", 85]
    IXH = ["BillID", "ลำดับในบิล", "รหัสสินค้า", "รายละเอียดสินค้า", "จำนวน", "หน่วย", "ราคา/หน่วย", "ส่วนลด (%)",
           "ส่วนลด (บาท)", "จำนวนเงิน", "ไม่แน่ใจ (Y)", "หมายเหตุ"]
    IXR = [["B99", 1, "8851234567890", "ปูนซีเมนต์ 50 กก.", 5, "ถุง", 160, "", "", 800, "", ""],
           ["B99", 2, "", "ทรายหยาบ", 1, "คิว", 210, "", 10, 200, "", "ไม่มีรหัสในบิล เว้นว่าง"]]
    def block(r, title, head, rows, note):
        ws.cell(r, 1, title).font = f(True, c="2B4C6F"); r += 1
        for c, h in enumerate(head, 1):
            x = ws.cell(r, c, h); x.font = f(True); x.fill = HEAD; x.border = BOX
            x.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
        ws.row_dimensions[r].height = 36; r += 1
        for row in rows:
            for c, v in enumerate(row, 1):
                x = ws.cell(r, c, v); x.font = f(c="333333"); x.border = BOX; x.fill = YEL
            r += 1
        ws.cell(r, 1, note).font = f(c="777777", s=12)
        return r + 2
    r = len(L) + 1
    r = block(r, "ชีต 'หัวบิล' — 1 แถว = 1 บิล (คอลัมน์ A–B มีให้แล้ว เริ่มกรอกที่คอลัมน์ C)", EXH, [EXR],
              "บิล B99 มีมูลค่าก่อน VAT 934.58 + VAT 65.42 = ยอดรวม 1,000.00  ·  ใช้เวลา 85 วินาที (รวมกรอกรายการ 2 บรรทัด)  ·  คอลัมน์ O–T ในชีตจริงเป็นสูตรตรวจอัตโนมัติ")
    r = block(r, "ชีต 'รายการ' — 1 แถว = 1 บรรทัดสินค้า (ใส่ BillID เดียวกับชีตหัวบิล)", IXH, IXR,
              "ตัวอย่างแถว 2: ราคา 210 ลด 10 บาท = 200  ·  ผลรวมรายการ 800 + 200 = 1,000 = ยอดรวมในหัวบิล  ·  คอลัมน์ M–N เป็นสูตรตรวจ")
    for c, w in zip("ABCDEFGHIJKLMNO", (12, 11, 20, 14, 16, 22, 17, 14, 13, 10, 12, 11, 22, 10, 10)):
        ws.column_dimensions[c].width = w
    ws.cell(r, 1, "Legend:  เหลือง = ช่องกรอก   เทา = สูตร (ห้ามแก้)   แดง = ค่าที่ไม่ผ่านการตรวจ").font = f(True)

    # ---------- หัวบิล ----------
    h = wb.create_sheet("หัวบิล")
    cols = ["BillID", "หน้าใน PDF", "ประเภทเอกสาร", "วันที่ (พ.ศ.)", "เลขที่ใบกำกับ", "ผู้ขาย", "เลขผู้เสียภาษีผู้ขาย",
            "สาขา", "มูลค่าก่อน VAT", "VAT", "ยอดรวม", "ไม่แน่ใจ (Y)", "หมายเหตุ", "เวลาที่ใช้ทั้งบิล (วินาที)",
            "ตรวจ: เลขภาษี", "ตรวจ: ก่อนVAT+VAT=รวม", "ตรวจ: VAT≈7%", "จำนวนรายการที่กรอก", "ผลรวมรายการ", "ตรวจ: รายการ=ยอด"]
    widths = [8, 10, 18, 13, 18, 30, 17, 14, 13, 11, 13, 9, 30, 12, 11, 13, 11, 10, 13, 13]
    for c, (t, w) in enumerate(zip(cols, widths), 1):
        x = h.cell(1, c, t); x.font = f(True); x.fill = HEAD; x.border = BOX
        x.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        h.column_dimensions[x.column_letter].width = w
    h.row_dimensions[1].height = 45; h.freeze_panes = "C2"
    dv = DataValidation(type="list", formula1='"ใบกำกับภาษีเต็มรูป,ใบกำกับภาษีอย่างย่อ,ใบเสร็จ/บิลเงินสด (ไม่ใช่ใบกำกับ),อื่น ๆ"', allow_blank=True)
    dvy = DataValidation(type="list", formula1='"Y"', allow_blank=True)
    h.add_data_validation(dv); h.add_data_validation(dvy)
    for i, b in enumerate(data.B):
        r = i + 2
        h.cell(r, 1, f"B{i+1:02d}"); h.cell(r, 2, ",".join(map(str, b["pages"])))
        for c in range(3, 15):
            h.cell(r, c).fill = YEL
        for c in (4, 5, 7):
            h.cell(r, c).number_format = "@"
        for c in (9, 10, 11):
            h.cell(r, c).number_format = "#,##0.00"
        h.cell(r, 14).number_format = "0"
        dv.add(f"C{r}"); dvy.add(f"L{r}")
        G = f"G{r}"
        h.cell(r, 15, f'=IF({G}="","",IF(AND(LEN({G})=13,ISNUMBER(--{G})),IF(MOD(11-MOD(SUMPRODUCT(--MID({G},{TAXP},1),{TAXW}),11),10)=--RIGHT({G},1),"ผ่าน","ไม่ผ่าน"),"ไม่ผ่าน"))')
        h.cell(r, 16, f'=IF(OR(I{r}="",J{r}="",K{r}=""),"",IF(ABS(I{r}+J{r}-K{r})<=0.02,"ผ่าน","ไม่ผ่าน"))')
        h.cell(r, 17, f'=IF(OR(J{r}="",K{r}=""),"",IF(ABS(J{r}-K{r}*7/107)<=0.05,"ผ่าน","ไม่ผ่าน"))')
        h.cell(r, 18, f"=COUNTIF(รายการ!$A$2:$A${NI+1},A{r})")
        h.cell(r, 19, f"=SUMIF(รายการ!$A$2:$A${NI+1},A{r},รายการ!$J$2:$J${NI+1})").number_format = "#,##0.00"
        h.cell(r, 20, f'=IF(OR(R{r}=0,K{r}=""),"",IF(OR(ABS(S{r}-K{r})<=0.05,ABS(S{r}-I{r})<=0.05),"ผ่าน","ไม่ผ่าน"))')
        for c in range(1, 21):
            x = h.cell(r, c); x.font = f(); x.border = BOX
            if c in (1, 2) or c >= 15:
                x.fill = GREY
    last = NB + 1
    h.conditional_formatting.add(f"O2:T{last}", FormulaRule(formula=['O2="ไม่ผ่าน"'], fill=RED))
    s = last + 2
    h.cell(s, 1, "สรุป").font = f(True)
    h.cell(s + 1, 1, "กรอกแล้ว (บิล)").font = f(); h.cell(s + 1, 3, f'=COUNTA(K2:K{last})').font = f()
    h.cell(s + 2, 1, "เวลาเฉลี่ยต่อบิล (วินาที)").font = f(); h.cell(s + 2, 3, f'=IFERROR(AVERAGE(N2:N{last}),"")').font = f()
    h.cell(s + 2, 3).number_format = "0"
    h.cell(s + 3, 1, "ไม่ผ่านการตรวจ (ช่อง)").font = f(); h.cell(s + 3, 3, f'=COUNTIF(O2:T{last},"ไม่ผ่าน")').font = f()
    h.cell(1, 14).comment = Comment("วินาทีที่ใช้กับบิลนี้ทั้งหมด (หัวบิล + รายการสินค้า) ใช้แทนค่าประมาณ 90 วินาที/บิล", "author")

    # ---------- รายการ ----------
    it = wb.create_sheet("รายการ")
    cols = ["BillID", "ลำดับในบิล", "รหัสสินค้า", "รายละเอียดสินค้า", "จำนวน", "หน่วย", "ราคา/หน่วย", "ส่วนลด (%)", "ส่วนลด (บาท)",
            "จำนวนเงิน", "ไม่แน่ใจ (Y)", "หมายเหตุ", "ตรวจ: จำนวน×ราคา−ส่วนลด", "ตรวจ: BillID มีจริง"]
    widths = [8, 8, 17, 40, 9, 9, 12, 9, 12, 13, 9, 25, 14, 12]
    for c, (t, w) in enumerate(zip(cols, widths), 1):
        x = it.cell(1, c, t); x.font = f(True); x.fill = HEAD; x.border = BOX
        x.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        it.column_dimensions[x.column_letter].width = w
    it.row_dimensions[1].height = 45; it.freeze_panes = "A2"
    dvb = DataValidation(type="list", formula1=f"หัวบิล!$A$2:$A${last}", allow_blank=True)
    dvy2 = DataValidation(type="list", formula1='"Y"', allow_blank=True)
    dvp = DataValidation(type="decimal", operator="between", formula1="0", formula2="100", allow_blank=True,
                         error="ใส่ตัวเลข 0–100 โดยไม่พิมพ์เครื่องหมาย % (เช่น 0.75)", showErrorMessage=True)
    it.add_data_validation(dvb); it.add_data_validation(dvy2); it.add_data_validation(dvp)
    for r in range(2, NI + 2):
        for c in range(1, 13):
            x = it.cell(r, c); x.fill = YEL; x.border = BOX; x.font = f()
        it.cell(r, 3).number_format = "@"
        for c in (5, 7, 9, 10):
            it.cell(r, c).number_format = "#,##0.00##"
        it.cell(r, 8).number_format = "0.00##"
        dvb.add(f"A{r}"); dvy2.add(f"K{r}"); dvp.add(f"H{r}")
        it.cell(r, 13, f'=IF(OR(E{r}="",G{r}="",J{r}=""),"",IF(ABS(E{r}*G{r}*(1-N(H{r})/100)-N(I{r})-J{r})<=0.5,"ผ่าน","ไม่ผ่าน"))')
        it.cell(r, 14, f'=IF(A{r}="","",IF(COUNTIF(หัวบิล!$A$2:$A${last},A{r})>0,"ผ่าน","ไม่ผ่าน"))')
        for c in (13, 14):
            x = it.cell(r, c); x.fill = GREY; x.border = BOX; x.font = f()
    it.conditional_formatting.add(f"M2:N{NI+1}", FormulaRule(formula=['M2="ไม่ผ่าน"'], fill=RED))
    wb.active = 1
    wb.save(path)

if __name__ == "__main__":
    out = sys.argv[1]
    for who in ("A", "B"):
        build(f"{out}/เฉลย_ต.ค.69_ผู้กรอก{who}.xlsx", who)
