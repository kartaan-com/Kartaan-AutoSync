"""A kept report file as the raw store takes it (table plan step T1): header, every row as text, each row's own day.

Nothing is cleaned, trimmed or converted. The completeness check is made here: a file that fails it says why and hands over
no row. Usage: python autosync/raw_rows.py REPORT_ID FILE  (prints the JSON the Bridge's database stores).
"""

import csv
import hashlib
import io
import json
import re
import sys
import zipfile
import zlib
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import header_list  # T0's header list: which line is the header, and each column's key and class
import landing
import orders
import reading
import returns
import sheet
import table
import xls

KNOWN = {(h["report_id"], h["sheet_id"], h["header_hash"]): h["columns"] for h in json.loads(
    Path(header_list.__file__).with_suffix(".json").read_text(encoding="utf-8"))["headers"]}
# Each report's own date column, by its key (table plan section 2). A report not named here goes by the file's day.
DAY_COLUMNS = {
    "fk_orders": ("order_date",), "fk_returns": ("return_requested_date",), "fk_payments": ("payment_date", "purchase_date"),
    "fk_claims": ("created_at", "claim_processing_date"), "fk_views": ("impression_date",), "fk_ads_daily": ("date",),
    "fk_ads_orders": ("date",), "me_orders": ("order_date",), "me_returns": ("return_created_date",),
    "me_payments": ("payment_date", "deduction_date", "date"), "me_ads": ("date",), "me_ads_summary": ("date",),
    "me_ads_catalog": ("date",), "az_orders": ("purchase_date",), "az_settlements": ("posted_date_time", "posted_date", "date_time"),
    "az_returns": ("return_request_date",), "az_claims": ("claim_date",), "az_ads": ("date",),
}
# Sheets of totals by label, not a report's lines: left out on purpose (the platform's own file is kept whole).
NOT_ROWS = ("summary of report",)
# Text reports whose platform writes no line ending after the last line: no ending does not mean the file was cut.
NO_LAST_ENDING = ("az_traffic", "me_ads", "me_ads_summary", "me_ads_catalog")
LAST_ROW = 1048576


def day_of(said):
    said = said.strip()
    utc = re.search(r"\b(\d{1,2}):(\d\d)(?::\d\d)? *([ap]m)? *UTC$", said, re.I)
    # Amazon India's settlement report writes day.month.year (`31.08.2026`). Every day is the India day (D182).
    dotted = re.match(r"^(\d\d)\.(\d\d)\.(\d{4})\b", said)
    if dotted:
        said = "-".join(reversed(dotted.groups()))
    found = orders.the_day_in_india(said) or returns.a_day(said)
    if found and utc:
        hour = int(utc[1]) % 12 + (12 if utc[3].lower() == "pm" else 0) if utc[3] else int(utc[1])
        if hour * 60 + int(utc[2]) >= 18 * 60 + 30:  # India is 5:30 ahead
            found = (date.fromisoformat(found) + timedelta(days=1)).isoformat()
    return int(found.replace("-", "")) if found else 0


def main_sheets(report):
    """The sheets a report cannot do without: those T0 listed a header for, and the one AutoSync's own reader asks for."""
    readers = reading.WHAT_RETURNS_CAN_BE_READ + reading.WHAT_ADS_CAN_BE_READ + reading.WHAT_CAN_BE_READ
    return {s for r, s, _ in KNOWN if r == report} | {h.which_sheet for h in readers if h.report_id == report and h.which_sheet}


def by_row_number(part, rows):
    """A workbook may leave empty rows out: each row is put back at its own number, so the header is found on its real line."""
    numbers = set()
    for row in part.iter(f"{sheet.MAIN}row"):
        said = row.get("r") or ""
        number = int(said) if said.isdigit() else 0
        numbers.add(number or max(numbers, default=0) + 1)
    if max(numbers, default=0) > LAST_ROW:
        raise table.CannotRead("a row outside the sheet")
    out = [[] for _ in range(max(numbers, default=0))]
    for number, row in zip(sorted(numbers), rows):
        out[number - 1] = row
    return out


def text_rows(report, body):
    """A text report's rows from its header line down. Every byte is read as itself or the file is refused."""
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = body.decode("cp1252")
    if report not in NO_LAST_ENDING and not text.endswith(("\n", "\r")):
        raise table.CannotRead("the last line is not whole")
    row, starts = header_list.rule(report, "", ())
    lines = io.StringIO(text, newline="").readlines()
    if starts:
        # The first cell is the words, whole: a definition above the header can start with the same words.
        wanted = {one.strip().lower() for one in starts.split("|")}
        reader, before, row = csv.reader(lines), 0, 0
        for cells in reader:
            if cells and cells[0].split("\t")[0].strip().lower() in wanted:
                row = before + 1
                break
            before = reader.line_num
    if not 0 < row <= len(lines):
        raise table.CannotRead("no header line")
    separator = max(("\t", ",", ";"), key=lines[row - 1].count)
    # Strict: a quote left open (a file cut inside a cell) is an error, not a long cell.
    quoting = csv.QUOTE_NONE if separator == "\t" else csv.QUOTE_MINIMAL
    rows = list(csv.reader(io.StringIO("".join(lines[row - 1:]), newline=""), delimiter=separator, strict=True, quoting=quoting))
    filled = [r for r in rows if any(c.strip() for c in r)]
    if filled and len(filled[-1]) < len(filled[0]):
        raise table.CannotRead("the last line is not whole")
    return rows


def sheets(report, body):
    """(sheet name, header line number, rows from line 1) for every sheet that holds a report's lines."""
    if body[:4] == bytes.fromhex("d0cf11e0"):
        names = xls.sheets_in(body)
        for name in names:
            yield name, header_list.rule(report, name, names)[0], xls.rows_in(body, name)
    elif body[:2] == b"PK":
        book = sheet._open(body)
        strings, dates = sheet._shared_strings(book), sheet._which_styles_are_dates(book)
        names = sheet.sheets_in(body)
        for name in names:
            part = sheet._parse(book, sheet._where_that_sheet_lives(book, name))
            yield name, header_list.rule(report, name, names)[0], by_row_number(part, sheet._rows_of(part, strings, dates))
    else:
        yield "", 1, text_rows(report, body)


def check_total(keys, lines):
    """Amazon's settlement states its own total: lines that do not add up to it are not the whole file."""
    if "total_amount" not in keys or "amount" not in keys:
        return
    figures = [[header_list.money(r[keys.index(k)]) for r in lines if r[keys.index(k)].strip()] for k in ("total_amount", "amount")]
    if not figures[0] or None in figures[0] + figures[1] or sum(figures[0]) != sum(figures[1]):
        raise table.CannotRead("the lines do not add up to the file's total-amount")


def read(report, path):
    path = Path(path)
    said = {"report_id": report, "name": path.name, "report_day": 0, "completeness": "ok", "sheets": []}
    day = landing.data_date_in(path.name)
    said["report_day"] = int(day.isoformat().replace("-", "")) if day else 0
    try:
        data = path.read_bytes()
        said["sha256"] = hashlib.sha256(data).hexdigest()   # the store keeps these rows only under this very file
        if not day:
            raise table.CannotRead("no day in the file's name")
        _, body, _ = landing.the_file_that_matters(path.name, data)
        needed = main_sheets(report)
        for name, at, rows in sheets(report, body):
            if name.lower() in header_list.NOT_A_REPORT + NOT_ROWS:
                continue
            header = list(rows[at - 1]) if len(rows) >= at else []
            while header and not header[-1].strip():
                header.pop()
            sheet_id = re.sub(r"^[0-9a-f]{16}-", "", name)
            if sum(1 for c in header if c.strip()) < 2 or any(header_list.DATA.search(c.strip()) for c in header if c.strip()):
                if sheet_id in needed:
                    raise table.CannotRead("no header line" + (f" on sheet {sheet_id}" if sheet_id else ""))
                continue
            # The header's version is what the platform named: unnamed columns a line happens to fill do not change it.
            digest = hashlib.sha256("\x1f".join(header).encode()).hexdigest()
            listed = KNOWN.get((report, sheet_id, digest), [])
            lines = [r for r in rows[at:] if any(c.strip() for c in r)]
            # A line with cells past the last named column (Flipkart's payments file) keeps them under unnamed columns.
            widest = max((i + 1 for r in lines for i, c in enumerate(r) if c), default=0)
            header += [""] * (widest - len(header))
            columns = list(header_list.columns(header))
            for column, known in zip(columns, listed):
                column["class"] = known["class"]
            keys = []
            for column in columns:
                key, number = column["key"], column["occurrence"]
                if number > 1:
                    key = f"{column['key']}_{number}"
                while key in keys:
                    number += 1
                    key = f"{column['key']}_{number}"
                keys.append(key)
            lines = [(list(r) + [""] * len(header))[:len(header)] for r in lines]
            check_total(keys, lines)
            dated = next((keys.index(k) for k in DAY_COLUMNS.get(report, ()) if k in keys), None)
            said["sheets"].append({
                "sheet_id": sheet_id, "header_hash": digest, "header": header, "keys": keys,
                "classes": [c["class"] for c in columns], "rows": lines,
                "days": [(day_of(r[dated]) if dated is not None else 0) or said["report_day"] for r in lines]})
        if not said["sheets"]:
            raise table.CannotRead("no header line")
    except (ValueError, csv.Error, OverflowError, RuntimeError, zipfile.BadZipFile, zlib.error) as why:
        said.update(completeness=str(why), sheets=[])
    return said


if __name__ == "__main__":
    sys.stdout.write(json.dumps(read(sys.argv[1], sys.argv[2])))
