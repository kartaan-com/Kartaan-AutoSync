"""Checks for the raw store's reader (table plan step T1): every cell as sent, each row's own day, and a file that is not complete.

Made-up files only, written to a temporary folder. Run: python autosync/raw_rows_checks.py
"""

import csv
import hashlib
import io
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import landing  # noqa: E402
import raw_rows as tool  # noqa: E402
import xls_checks as xls_made  # noqa: E402  (its made-up .xls files)

ran = 0
failures = []


def check(name, passed):
    global ran
    ran += 1
    print(f"{'PASS' if passed else 'FAIL'}  {name}")
    if not passed:
        failures.append(name)


def read(report, name, body, path_of=Path.__truediv__):
    """An exception is an answer no check accepts, so the other checks still run."""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / name).write_bytes(body)
        try:
            said = tool.read(report, path_of(Path(folder), name))
            return {**said, "sheets": said["sheets"]}
        except Exception as why:
            return {"completeness": f"crashed: {why!r}", "name": None, "report_day": None, "sheets": []}


def refused(said):
    """A refusal in words. A crash is not one."""
    return said != "ok" and not said.startswith("crashed")


def sheets_of(report):
    try:
        return tool.main_sheets(report)
    except Exception:
        return ["crashed"]


def day_of(said):
    try:
        return tool.day_of(said)
    except Exception:
        return -1


def only(said):
    return said["sheets"][0] if len(said["sheets"]) == 1 else {}


def a_workbook(sheets):
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        book, rels = [], []
        for at, (name, rows) in enumerate(sheets, 1):
            book.append(f'<sheet name="{name}" sheetId="{at}" r:id="r{at}"/>')
            rels.append(f'<Relationship Id="r{at}" Target="worksheets/s{at}.xml"/>')
            body = "".join(f'<row r="{n}">' + "".join(
                f'<c r="{chr(65 + i)}{n}" t="inlineStr"><is><t>{said}</t></is></c>' for i, said in enumerate(row) if said) + "</row>"
                for n, row in enumerate(rows, 1))
            z.writestr(f"xl/worksheets/s{at}.xml", f"<worksheet {ns}><sheetData>{body}</sheetData></worksheet>")
        z.writestr("xl/workbook.xml", f"<workbook {ns}><sheets>{''.join(book)}</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(rels)}</Relationships>')
    return out.getvalue()


NAME = "meesho_me_orders_2027-04-02.csv"
GOOD = ('﻿Order Date,SKU,Note,Note\r\n2027-03-31 23:00:00,"A,1",  kept ,\r\n\r\n2027-04-01,B,₹,two\r\n,C,,x\r\n').encode()
said = read("me_orders", NAME, GOOD)
one = only(said)
check("a whole file is complete and says its report day", (said["completeness"], said["report_day"], said["name"]) == ("ok", 20270402, NAME))
check("every cell is kept exactly as sent and a blank line is not a row",
      one.get("rows") == [["2027-03-31 23:00:00", "A,1", "  kept ", ""], ["2027-04-01", "B", "₹", "two"], ["", "C", "", "x"]])
check("a repeated column gets its own key", one.get("keys") == ["order_date", "sku", "note", "note_2"])
check("what was read is named by its digest", said.get("sha256") == hashlib.sha256(GOOD).hexdigest())
check("each row has its own day, and the file's where it has none", one.get("days") == [20270331, 20270401, 20270402])
check("the exact header is handed over", one.get("header") == ["Order Date", "SKU", "Note", "Note"] and len(one.get("header_hash", "")) == 64)

check("a file cut inside its last line is refused, with no row",
      read("me_orders", NAME, b"Order Date,SKU,Note\n2027-04-01,A,x\n2027-04-01,B")["completeness"] == "the last line is not whole")
cut = read("me_orders", NAME, b'Order Date,SKU\n2027-04-01,"A\n2027-04-01,B\n')
check("a file cut inside a quoted cell is refused", refused(cut["completeness"]) and cut["sheets"] == [])
check("a file with no header line is refused", read("me_orders", NAME, b"just one word\n")["completeness"] == "no header line")
check("a file refused for its name is still named by its digest",
      read("me_orders", "orders.csv", GOOD).get("sha256") == hashlib.sha256(GOOD).hexdigest())
check("a file with no day in its name is refused", read("me_orders", "orders.csv", GOOD)["completeness"] == "no day in the file's name")
check("a sign-in page is refused", refused(read("me_orders", NAME, b"<!DOCTYPE html><html></html>")["completeness"]))

tabs = read("az_settlements", "amazon_az_settlements_2027-04-02.csv",
            b'settlement-id\tposted-date\tnote\n1\t31.03.2027\ta "quote\n1\t\t\n')
check("a tab file keeps a lone quote as a letter, and reads day.month.year",
      only(tabs).get("rows") == [["1", "31.03.2027", 'a "quote'], ["1", "", ""]] and only(tabs).get("days") == [20270331, 20270402])

below = read("az_settlements", "amazon_az_settlements_2027-04-02.csv", b"")
check("an empty file is refused", refused(below["completeness"]))

book = a_workbook([("Help", [["a", "b"]]), ("0123456789abcdef-Orders", [
    ["order_item_id", "order_date", ""], ["1", "2027-03-31", "", "extra"], ["2", "2027-04-01"]])])
xlsx = only(read("fk_orders", "flipkart_fk_orders_2027-04-02.xlsx", book))
check("a workbook's help sheet is not a report's lines, and the seller's code leaves a sheet's name", xlsx.get("sheet_id") == "Orders")
check("cells past the last named column are kept under unnamed ones",
      xlsx.get("header") == ["order_item_id", "order_date", "", ""] and xlsx.get("keys") == ["order_item_id", "order_date", "blank", "blank_2"]
      and xlsx.get("rows") == [["1", "2027-03-31", "", "extra"], ["2", "2027-04-01", "", ""]])

listed_report, listed_sheet, listed_hash = next(k for k in tool.KNOWN if k[0] == "me_orders")
header = [c["header"] for c in tool.KNOWN[(listed_report, listed_sheet, listed_hash)]]
known = only(read("me_orders", NAME, (",".join(f'"{h}"' for h in header) + "\n" + ",".join("v" for _ in header) + "\n").encode()))
check("a header T0 listed takes T0's classes",
      known.get("header_hash") == listed_hash and known.get("classes") == [c["class"] for c in tool.KNOWN[(listed_report, listed_sheet, listed_hash)]])

# A text file with no line ending at its end is cut, except from the platforms' reports that never write one.
def why(report, body, ending="csv"):
    return read(report, f"x_{report}_2027-04-02.{ending}", body)["completeness"]


check("a text file with no ending on its last line is refused",
      why("me_orders", b"Order Date,SKU\n2027-04-01,A") == "the last line is not whole")
check("a report whose platform writes no last ending is taken",
      [why(r, b"Date,SKU\n2027-04-01,A") for r in ("az_traffic", "me_ads", "me_ads_summary", "me_ads_catalog")] == ["ok"] * 4)

SETTLE = "settlement-id\ttotal-amount\tamount\tposted-date\tdate-time\n"
check("a settlement whose lines add up to its total is taken",
      why("az_settlements", (SETTLE + "1\t30.5\t\t\t\n1\t\t10\t\t\n1\t\t20.5\t\t\n").encode()) == "ok")
check("a settlement whose lines do not add up is refused, and so is one with no total",
      all(why("az_settlements", (SETTLE + body).encode()) == "the lines do not add up to the file's total-amount"
          for body in ("1\t30.5\t\t\t\n1\t\t10\t\t\n", "1\t\t10\t\t\n", "1\tx\t\t\t\n1\t\t10\t\t\n")))
dated = only(read("az_settlements", "amazon_az_settlements_2027-04-02.csv", b"settlement-id\tdate-time\n1\t9 Sept 2026 1:00:00 am UTC\n"))
check("a unified transaction line takes its day from date-time", dated.get("days") == [20260909])

check("a damaged file is refused, not a crash",
      refused(read("fk_orders", "x_fk_orders_2027-04-02.xlsx", b"PK\x03\x04 torn")["completeness"])
      and refused(read("fk_orders", "x_fk_orders_2027-04-02.xlsx", a_workbook([("Orders", [["a", "b"]])])[:-40])["completeness"]))
for raised in (ValueError, zipfile.BadZipFile, tool.zlib.error, landing.TooBig, RuntimeError, NotImplementedError, OverflowError, csv.Error):
    def broken(*_, kind=raised):
        raise kind("made up")
    real, tool.sheets = getattr(tool, "sheets", None), broken
    said = why("me_orders", b"a,b\n")
    tool.sheets = real
    check(f"{raised.__name__} is a reason, not a crash", said == "made up")

UNIFIED = b'Definitions\n"date/time: when it was posted, in words"\ndate/time,type\n1 Sep 2026 1:00:00 am UTC,Order\n'
one = only(read("az_settlements", "amazon_az_settlements_2027-04-02.csv", UNIFIED))
check("the header is the line whose whole first cell matches, not a definition that starts with the words",
      (one.get("header"), one.get("rows")) == (["date/time", "type"], [["1 Sep 2026 1:00:00 am UTC", "Order"]]))

two = a_workbook([("Orders", [["band"], ["order_item_id", "order_date"], ["1", "2027-04-01"]]), ("Fines", [["just a title"], ["x"]])])
check("a listed sheet with no header fails the file", why("fk_payments", two, "xlsx") == "no header line on sheet Fines")
main = a_workbook([("Help", [["a", "b"]]), ("Orders", []), ("Other", [["a", "b"]])])
check("the main sheet with nothing in it fails the file", why("fk_orders", main, "xlsx") == "no header line on sheet Orders")
total = a_workbook([("Orders", [["band"], ["order_item_id", "order_date"], ["1", "2027-04-01"]]), ("Summary of report", [["x", "y"], ["1", "2"]])])
check("the summary sheet of totals is left out on purpose",
      [s["sheet_id"] for s in read("fk_payments", "x_fk_payments_2027-04-02.xlsx", total)["sheets"]] == ["Orders"])

check("text that is not UTF-8 is read as cp1252, with no replaced letter",
      only(read("me_orders", NAME, b"Order Date,SKU\n2027-04-01,caf\xe9\n")).get("rows") == [["2027-04-01", "caf\u00e9"]])
check("text that is neither is refused", refused(why("me_orders", b"Order Date,SKU\n2027-04-01,\x81\n")))

gap = a_workbook([("Orders", [[], ["a", "b"], ["1", "2"]])]).replace(b"x", b"x")
torn = io.BytesIO()
with zipfile.ZipFile(io.BytesIO(gap)) as old, zipfile.ZipFile(torn, "w") as new:
    for item in old.namelist():
        new.writestr(item, old.read(item).replace(b'<row r="1"></row>', b""))
rule, tool.header_list.rule = tool.header_list.rule, lambda *_: (2, None)
absent = only(read("fk_views", "x_fk_views_2027-04-02.xlsx", torn.getvalue()))
tool.header_list.rule = rule
check("a row left out of a workbook does not move the header", (absent.get("header"), absent.get("rows")) == (["a", "b"], [["1", "2"]]))
check("a header that looks like data is refused",
      why("me_orders", b"Order Date,9876543210\n2027-04-01,A\n") == "no header line")

one = only(read("me_orders", NAME, b"Note,Note,Note 2\n1,2,3\n"))
check("two columns never share a key", one.get("keys") == ["note", "note_2", "note_2_2"])
narrow = only(read("me_orders", NAME, b"a,b\n1,2\n"))
wide = only(read("me_orders", NAME, b"a,b\n1,2,extra\n"))
check("a line past the named columns does not change the header's version",
      narrow.get("header_hash") == wide.get("header_hash") and wide.get("header") == ["a", "b", ""])

holed = a_workbook([("Orders", [["order_item_id", "order_date"], ["1", "2027-04-01"]])])
check("a workbook with bytes gone from its middle is refused, not a crash", refused(why("fk_orders", holed[:200] + holed[231:], "xlsx")))
check("a cell of spaces past the named columns is kept, whatever the other lines hold",
      only(read("me_orders", NAME, b"a,b\n1,2, \n")).get("rows") == [["1", "2", " "]])

check("a time in UTC late in the evening is the next day in India, in both of Amazon's forms",
      [day_of(s) for s in ("31 Mar 2027 11:30:00 pm UTC", "31.03.2027 18:30:00 UTC", "31 Mar 2027 12:10:00 am UTC", "31.03.2027 18:29:59 UTC")]
      == [20270401, 20270401, 20270331, 20270331])
late = only(read("az_settlements", "amazon_az_settlements_2027-04-02.csv",
                 b"settlement-id\tposted-date\tposted-date-time\n1\t31.03.2027\t31.03.2027 23:30:00 UTC\n"))
check("a settlement line goes by its posted time, not its posted day alone", late.get("days") == [20270401])

# Each report's own date column (table plan section 2), written out again here: the file's day is 02, the column's is 15.
DAY_BY = {
    "fk_orders": "order_date", "fk_returns": "return_requested_date", "fk_payments": "payment_date purchase_date",
    "fk_claims": "created_at claim_processing_date", "fk_views": "impression_date", "fk_ads_daily": "date", "fk_ads_orders": "date",
    "me_orders": "order_date", "me_returns": "return_created_date", "me_payments": "payment_date deduction_date date",
    "me_ads": "date", "me_ads_summary": "date", "me_ads_catalog": "date", "az_orders": "purchase_date",
    "az_settlements": "posted_date_time posted_date date_time", "az_returns": "return_request_date", "az_claims": "claim_date",
    "az_ads": "date",
}
rule, tool.header_list.rule = tool.header_list.rule, lambda *_: (1, None)
wrong = [f"{report}.{column}" for report, columns in DAY_BY.items() for column in columns.split()
         if only(read(report, f"x_{report}_2027-04-02.csv", f"{column},note\n2027-03-15,x\n".encode())).get("days") != [20270315]]
tool.header_list.rule = rule
check("every report's rows take the day from its own date column", not wrong)

check("spaces around a day do not lose it", day_of("  31.03.2027 ") == 20270331)
check("a report cannot do without the sheets T0 listed and the one AutoSync's reader asks for, and no other",
      (sheets_of("fk_orders"), sheets_of("nothing"), len(sheets_of("fk_payments"))) == ({"Orders"}, set(), 14))
again = only(read("az_settlements", "amazon_az_settlements_2027-04-02.csv",
                  b"date/time,type\n1 Sep 2026 1:00:00 am UTC,Order\ndate/time,type\n2 Sep 2026 1:00:00 am UTC,Order\n"))
check("the first header line is the header, even where its words come again", len(again.get("rows", [])) == 3)
check("a file with only one of amount and total-amount is not totalled", why("az_settlements", b"settlement-id\tamount\n1\t5\n") == "ok")
check("the file can be named by plain words, not only a path",
      read("me_orders", NAME, GOOD, lambda folder, name: str(folder / name))["completeness"] == "ok")
extra = a_workbook([("Orders", [["order_item_id", "order_date"], ["1", "2027-04-01"]]), ("Extra", [["just a title"], ["x"]])])
check("a sheet with no header that the report can do without is left out",
      [s["sheet_id"] for s in read("fk_orders", "x_fk_orders_2027-04-02.xlsx", extra)["sheets"]] == ["Orders"])
short = only(read("me_orders", NAME, b"a,b,c\n1\n2,3,4\n"))
check("a short line is filled out to the header's width", short.get("rows") == [["1", "", ""], ["2", "3", "4"]])
old = xls_made.an_old_spreadsheet(xls_made.a_workbook({"Orders": [["order_item_id", "order_date"], ["1", "2027-04-01"]]}))
check("an old .xls report is read like any other",
      only(read("fk_orders", "x_fk_orders_2027-04-02.xls", old)).get("rows") == [["1", "2027-04-01"]])

EXPECTED = 54
if ran != EXPECTED:
    print(f"FAIL  checks went missing or were added -- {ran} ran, {EXPECTED} expected")
    failures.append("count")

print(f"\n{len(failures)} FAILED ({ran} checks)" if failures else f"\nall {ran} checks passed")
sys.exit(1 if failures else 0)
