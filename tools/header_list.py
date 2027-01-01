"""Step T0 of the table plan: the header list of the real report files on this PC.

Reads ONLY the header line of one file of each report and sheet (newest file by date). No data row is kept, and no
value from one is written. Usage: python tools/header_list.py OUT.json FOLDER [FOLDER...]
"""

import csv
import hashlib
import io
import itertools
import json
import re
import sys
import zipfile
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "autosync"))
import payments
import reading
import sheet
import table
import xls

# The names the platforms (and AutoSync) give a report's file. A report with no file here is listed as missing.
NAMES = {
    "fk_orders": [], "fk_returns": ["flipkart_fk_returns*"], "fk_payments": ["flipkart_payments*", "settlement_file_*.xlsx"],
    "fk_claims": ["flipkart_claim*", "claim_report*.xlsx"], "fk_views": ["flipkart_fk_views*", "Search Traffic Report*.xlsx"],
    "fk_keywords": [], "fk_quality_insights": ["quality_return_insight_report*"], "fk_listings": ["flipkart_fk_listings*"],
    **{f"fk_ads_{n}": [f"flipkart_fk_ads_{n}_*"] for n in ("daily", "fsn", "placements", "overall", "search", "orders", "kw")},
    "me_orders": ["Orders_*_*_*.csv"], "me_returns": ["meesho_me_returns*"],
    "me_payments": ["meesho_payments*", "meesho_PREVIOUS_PAYMENT*.zip"], "me_claims": [],
    "me_catalog": ["meesho_me_catalog*", "Inventory-Update-File*"], "me_views": ["meesho-catalog-insight*"],
    "me_product_performance": [], "me_pricing": [], "me_quality": ["meesho-catalog-health*"], "me_ads": ["meesho_ads_*"],
    "me_ads_summary": ["meesho_me_ads_summary*"], "me_ads_catalog": ["meesho_me_ads_catalog*"], "az_orders": [],
    "az_settlements": ["amazon_az_settlements*", "*CustomUnifiedTransaction*"], "az_returns": ["amazon_az_returns*"],
    "az_suppressed": ["Listing_Summary_Report*"], "az_traffic": ["BusinessReport*"], "az_claims": [], "az_health": [],
    "az_ads": ["Kartaan_campaign_by_day*.csv"], "az_listings": ["All+Listings+Report*"], "az_fee_preview": ["Referral+Fee+Preview*"],
}
# Reports the platform saves under a name that says nothing: a file of this pattern is the report only when its first line
# (a workbook: its sheet names) holds this text.
BY_CONTENT = {
    "fk_orders": ("*-*-*-*-*_*.xlsx", "Help;Orders"), "az_orders": ("*.txt", "amazon-order-id\t"),
    "az_claims": ("*.csv", "SAFE-T Claim ID"),
}
CLASSES = (
    ("order identifier", r"order.?(item.?)?(id|code)|sub.?order|awb|tracking|shipment.?id|order.?no|order.?number|merchant.?order"),
    ("buyer field", r"buyer|recipient|^name$|(customer|ship).?(name|company|gstin|email|country)|\bcity\b|pin.?code|postal|phone|mobile.?(no\b|number)|address"),
    ("tax field", r"gst|\btax|tcs|tds|(?<!claim )\bstate\b|hsn|invoice"),
    # Reason columns are the platform's fixed lists (a fee's name, an order's status), not words somebody wrote.
    ("free text", r"(?<!item-)note|remark|comment|message|last update\b|additional info"),
)
# A "header" cell that looks like data: a plain number or date, an e-mail, a long run of digits, or a paragraph.
DATA = re.compile(r"^-?[\d.,/: -]+$|@|\d{10}|.{121}", re.S)
# Sheets that explain or hold pick-list values, not a report's lines.
NOT_A_REPORT = ("help", "report help", "disclaimer", "dropdown")
# A header that is not where AutoSync's own readers say: Flipkart's quality workbook has a title and group bands over it.
ROWS = {"fk_quality_insights": 3}


# Which row holds this sheet's column names, and what that line starts with (Amazon), from AutoSync's own readers.
def rule(report, name, names):
    readers = reading.WHAT_RETURNS_CAN_BE_READ + reading.WHAT_ADS_CAN_BE_READ + reading.WHAT_CAN_BE_READ
    how = next((h for h in readers if h.report_id == report), None)
    if how is None:
        return ROWS.get(report, 1), None
    if report in ("fk_payments", "me_payments") and name in payments.other_sheets_of("flipkart" if report[:2] == "fk" else "meesho") + ("GST_Details",):
        return payments.EXTRA_HEADER_ROW, None
    main = how.which_sheet is None or name == how.which_sheet or len(names) == 1
    return (how.header_row, how.header_starts) if main else (1, None)


def text_header(body, row, starts):
    lines = io.TextIOWrapper(io.BytesIO(body), encoding="utf-8-sig", errors="replace", newline="")
    first = lines.readline()
    if starts:
        wanted, row = tuple(starts.lower().split("|")), 1
        while first and not first.lstrip('"').lower().startswith(wanted):
            first = lines.readline()
    # Title lines above the header are skipped first: the separator is the header line's own.
    for _ in range(row - 1):
        first = lines.readline()
    sep = max(("\t", ",", ";"), key=first.count)
    return next(csv.reader(itertools.chain([first], lines), delimiter=sep), [])


# (row number, row) from `row` down, read as far as the caller asks and no further.
def xlsx_rows(book, name, row):
    with book.open(sheet._where_that_sheet_lives(book, name)) as part:
        for _, node in ElementTree.iterparse(part):
            if node.tag == f"{sheet.MAIN}row" and int(node.get("r", "1")) >= row:
                yield int(node.get("r", "1")), node


def xlsx_header(book, name, strings, dates, row):
    at, node = next(xlsx_rows(book, name, row), (0, []))
    found = {sheet.column_number(c.get("r")): sheet._what_a_cell_says(c, strings, dates) for c in node} if at == row else {}
    return [found.get(i, "") for i in range(max(found, default=-1) + 1)]


def money(text):
    try:
        return Decimal(text.replace(",", ""))
    except InvalidOperation:
        return None


# The money cells under the `wanted` headings, line by line. No other cell of a data line is looked at.
def money_lines(paths, name, header_row, wanted):
    for path in paths:
        book = sheet._open(path.read_bytes())
        strings, dates = sheet._shared_strings(book), sheet._which_styles_are_dates(book)
        head = [" ".join(c.split()).lower() for c in xlsx_header(book, name, strings, dates, header_row)]
        at = [next((i for i, h in enumerate(head) if h.startswith(w.lower())), None) for w in wanted]
        for _, node in xlsx_rows(book, name, header_row + 1) if None not in at else ():
            cells = {sheet.column_number(c.get("r")): c for c in node}
            got = tuple(money(sheet._what_a_cell_says(cells[i], strings, dates)) if i in cells else None for i in at)
            if None not in got:
                yield got


# How a platform rounds: its stated figure against the exact figure its own columns give. `stated` and `base` are
# header beginnings; `factor` turns the base's values into the exact figure. `finer` counts stated figures that
# carry more than two decimals: the platform did not round those to a paisa at all.
def rounding(paths, report, name, header_row, stated, base, factor, wanted=50):
    seen = {"report_id": report, "sheet_id": name, "figure": stated, "lines": 0, "finer": 0, "half": 0,
            **dict.fromkeys(WAYS, 0)}
    once = set()  # the same line sent again in a later file counts once
    for got in money_lines(paths, name, header_row, (stated,) + base):
        exact = factor(*got[1:])
        if got in once or exact == exact.quantize(PAISA, ROUND_DOWN):
            continue  # nothing to round, so the line says nothing
        once.add(got)
        seen["lines"] += 1
        seen["finer"] += got[0] != got[0].quantize(PAISA, ROUND_DOWN)
        seen["half"] += abs(exact - exact.quantize(PAISA, ROUND_DOWN)) == PAISA / 2
        for way, how in WAYS.items():
            # Sign aside: a platform may state a charge as a minus of what it worked out.
            seen[way] += abs(got[0]) == abs(exact).quantize(PAISA, how)
        if seen["lines"] == wanted:
            break
    return seen


# (sheet name, header cells) for each sheet of one file.
def headers_of(report, path):
    body = path.read_bytes()
    if path.suffix == ".zip":
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            body = z.read(next(n for n in z.namelist() if n.lower().endswith((".xlsx", ".csv"))))
    if body[:4] == bytes.fromhex("d0cf11e0"):
        for name in xls.sheets_in(body):
            row, _ = rule(report, name, xls.sheets_in(body))
            try:
                yield name, list(xls.read(body, sheet=name, header_row=row).columns)
            except table.CannotRead:
                yield name, []
    elif body[:2] == b"PK":
        book = sheet._open(body)
        strings, dates = sheet._shared_strings(book), sheet._which_styles_are_dates(book)
        names = sheet.sheets_in(body)
        for name in names:
            yield name, xlsx_header(book, name, strings, dates, rule(report, name, names)[0])
    else:
        yield "", text_header(body, *rule(report, "", ()))


PAISA = Decimal("0.01")
WAYS = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN, "cut_off": ROUND_DOWN}
GST = Decimal("0.18")
# The figures each platform works out from columns of the same line. Amazon's files state no rate, so it has none.
FIGURES = (
    ("fk_payments", "Orders", "GST on MP Fees", ("Marketplace Fee",), lambda fee: fee * GST),
    ("fk_payments", "Orders", "Discount in MP fees", ("Offer amount settled", "Item GST Rate"),
     lambda amount, rate: amount / (1 + rate / 100)),
    ("fk_payments", "Orders", "GST on Discount", ("Discount in MP fees",), lambda discount: discount * GST),
    ("me_payments", "Order Payments", "GST on Net Other Support", ("Net Other Support",), lambda charge: charge * GST),
)
# A payment line's `payment_ref` (table plan, section 3): the columns each platform's key needs. The rest of the key (line kind,
# occurrence number, source row) is counted by the reader, not a column.
PAYMENT_BOOKS = {"fk_payments": "Report Help;Summary of report;Orders;", "me_payments": "Disclaimer;Order Payments;"}
PAYMENT_KEYS = {
    ("fk_payments", "Orders"): ["NEFT ID"], ("me_payments", "Order Payments"): ["Payment Date"],
    ("az_settlements", ""): ["settlement-id"],
}


# Each cell exactly as stated, with a safe key, its occurrence number and its class.
def columns(cells):
    seen = {}
    for text in cells:
        key = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "blank"
        seen[key] = seen.get(key, 0) + 1
        kind = next((c for c, pattern in CLASSES if re.search(pattern, text, re.I)), "other")
        yield {"header": text, "key": key, "occurrence": seen[key], "class": kind}


# What BY_CONTENT looks in: a workbook's sheet names, or a text file's first line.
def opening(path):
    if path.suffix == ".xlsx":
        try:
            return ";".join(sheet.sheets_in(path.read_bytes()))
        except table.CannotRead:
            return ""  # a file of that name that is not a workbook is not the report looked for
    with path.open(encoding="utf-8-sig", errors="replace") as lines:
        return lines.readline(4000)


def build(folders):
    found = [p for f in folders for p in Path(f).rglob("*") if p.is_file()]
    out, missing, refused, rounded = [], [], [], []
    for report, patterns in NAMES.items():
        # The first pattern that finds a file wins, then the newest of those files.
        hits = next((h for h in ([p for p in found if p.match(x)] for x in patterns) if h), [])
        if report in BY_CONTENT:
            pattern, text = BY_CONTENT[report]
            hits = [p for p in found if p.match(pattern) and text in opening(p)]
        if not hits:
            missing.append(report)
            continue
        path = max(hits, key=lambda p: p.stat().st_mtime)
        books = [p for p in found if report in PAYMENT_BOOKS and p.suffix == ".xlsx"
                 and opening(p).startswith(PAYMENT_BOOKS[report])]
        books.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        for of, name, stated, base, factor in FIGURES:
            if of == report:
                rounded.append(rounding(books, of, name, rule(of, name, (name,))[0], stated, base, factor))
        for name, cells in headers_of(report, path):
            # A sheet naming one column or none is listed as having no header: a title line above a report is not lost.
            if name.lower() in NOT_A_REPORT:
                continue
            while cells and not cells[-1].strip():
                cells = cells[:-1]
            sheet_id = re.sub(r"^[0-9a-f]{16}-", "", name)  # Flipkart puts the seller's own code in a sheet's name
            if sum(1 for c in cells if c.strip()) < 2 or any(DATA.search(c.strip()) for c in cells if c.strip()):
                refused.append(f"{report} sheet {sheet_id!r}: no header line on the expected row")
                continue
            digest = hashlib.sha256("\x1f".join(cells).encode()).hexdigest()
            out.append({"report_id": report, "sheet_id": sheet_id, "header_hash": digest, "columns": list(columns(cells))})
    keys = {}
    for (report, name), needed in PAYMENT_KEYS.items():
        have = [c["header"].strip() for h in out if (h["report_id"], h["sheet_id"]) == (report, name) for c in h["columns"]]
        keys[report] = {"columns": needed, "all_present": all(k in have for k in needed)}
    return {"headers": out, "payment_keys": keys, "rounding": rounded, "missing_reports": missing,
            "sheets_without_a_header": refused}


if __name__ == "__main__":
    result = build(sys.argv[2:])
    Path(sys.argv[1]).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(result['headers'])} header lines; missing {len(result['missing_reports'])}: {result['missing_reports']}")
    print("\n".join(result["sheets_without_a_header"]))
