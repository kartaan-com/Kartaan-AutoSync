"""Checks for tools/header_list.py -- the header list of the real report files (table plan step T0).

Every file here is made up. What matters most is asked of the whole output: nothing from a data line reaches it.
"""
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import header_list as h  # noqa: E402  (it puts autosync/ on the path)
    import xls_checks  # noqa: E402  (its made-up old-Excel builder)
except Exception as error:  # a file that cannot even be loaded is a failed check, said as one
    print(f"FAIL  header_list.py loads ({type(error).__name__}: {error})")
    sys.exit(1)

ran = 0
failures = []


def check(name, passed):
    global ran
    ran += 1
    print(f"{'PASS' if passed else 'FAIL'}  {name}")
    if not passed:
        failures.append(name)


def cell(column, row, value):
    ref = f"{chr(65 + column)}{row}"
    if isinstance(value, str):
        return f'<c r="{ref}" t="inlineStr"><is><t>{value}</t></is></c>'
    return f'<c r="{ref}"><v>{value}</v></c>'


def workbook(sheets):
    """A workbook of {sheet name: {row number: [cells]}}; None leaves a cell out."""
    space = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rels = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {space} xmlns:r="{rels}"><sheets>' + "".join(
            f'<sheet name="{n}" sheetId="{i}" r:id="r{i}"/>' for i, n in enumerate(sheets, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(
                       f'<Relationship Id="r{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
                   + "</Relationships>")
        for i, rows in enumerate(sheets.values(), 1):
            body = "".join(f'<row r="{r}">' + "".join(cell(c, r, v) for c, v in enumerate(cells) if v is not None) + "</row>"
                           for r, cells in rows.items())
            z.writestr(f"xl/worksheets/sheet{i}.xml", f"<worksheet {space}><sheetData>{body}</sheetData></worksheet>")
    return out.getvalue()


# Fee, GST on it, offer settled, item GST rate, discount, GST on discount.
PAY_HEAD = ["NEFT ID", "Order ID", "Marketplace Fee (Rs.)", "GST on MP Fees (Rs.)", "Offer amount settled as Discount",
            "Item GST Rate (%)", "Discount in MP fees (Rs.)", "GST on Discount (Rs.)"]


def pay_line(fee, gst):
    return ["N1", "SECRETORDER1", fee, gst, None, None, None, None]


def payments_book(lines):
    return workbook({"Report Help": {1: ["How to read"]}, "Summary of report": {1: ["", "Settlement Report Summary"]},
                     "Orders": {1: ["Payment Details"], 2: PAY_HEAD, **{3 + i: line for i, line in enumerate(lines)}},
                     "Ads": {1: ["band", "band"], 2: ["NEFT ID", "Wallet Redeem"], 3: ["N1", 5]}})


folder = Path(tempfile.mkdtemp(prefix="t0-headers-"))
try:
    def put(name, body, age=0):
        path = folder / name
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8-sig"))
        os.utime(path, (1_700_000_000 - age, 1_700_000_000 - age))
        return path

    put("flipkart_payments_2026-01-02.xlsx", payments_book([pay_line(-170, "-30.6")]))
    # 10.25 * 0.18 = 1.845: a half. 10.35 * 0.18 = 1.863. 12.75 * 0.18 = 2.295: a half.
    put("4147-aaaa-bbbb-cccc-dddd_1.xlsx", payments_book([
        pay_line(-170, "-30.6"), pay_line("10.25", "1.85"), pay_line("10.25", "1.85"), pay_line("10.35", "1.86"),
        pay_line("12.75", "-2.29"), pay_line("10.15", "1.827")]), age=50)
    # An older file of the same report must not be the one read.
    put("flipkart_returns_old.csv", "x\n")
    put("flipkart_fk_returns_2026-01-01.csv", "Old Column,Other\nSECRETOLD,1\n", age=100)
    put("flipkart_fk_returns_2026-01-02.csv", "Order ID,Customer State,Return Reason, SKU ,SKU,,\nSECRETORDER2,SECRETSTATE,x,y,z,,\n")
    put("meesho_me_returns_2026-01-02.csv",
        "\nSupplier,SECRETNAME\nDate,2026-01-01\n\n\n\n\nS No,Suborder Number,AWB Number\n1,SECRETORDER3,SECRETAWB\n")
    put("flipkart_fk_ads_daily_2026-01-02.csv", "Start Time\t2026-01-01\nEnd Time\t2026-01-02\nCampaign ID,date,spend,clicks\n1,2\n")
    put("amazon_az_settlements_2026-01-02.csv", "settlement-id\ttotal-amount\torder-id\nSECRETSETTLE\t1\tSECRETORDER4\n")
    put("2026Jan1CustomUnifiedTransaction.csv", '"Definitions"\n"x"\n"date/time","order id"\n"1","SECRETORDER5"\n', age=100)
    put("flipkart_fk_listings_2026-01-02.xls",
        workbook({"0123456789abcdef-listing": {1: ["Seller SKU Id", "MRP"], 2: ["SECRETSKU", 5]},"dropDown": {1: ["Andorra", "Austria"]},
                  "123_default": {1: ["SECRETLOOKUP"]}, "blank": {}, "bad": {1: ["SECRETBAD", "9812345678901"]},
                  "fedcba9876543210-torn": {}}))
    put("quality_return_insight_report.xlsx", workbook({"Customer Return Insight Report": {
        1: ["Report for SECRETSELLER"], 2: ["band", "band"], 3: ["Listing Id", "SKU Id"], 4: ["SECRETLISTING", "SECRETSKU"]}}))
    zipped = io.BytesIO()
    with zipfile.ZipFile(zipped, "w") as z:
        z.writestr("note.txt", "x")
        z.writestr("meesho.xlsx", workbook({"Disclaimer": {1: ["words", "more"]}, "Order Payments": {
            1: ["band", "band"], 2: ["Sub Order No", "Payment Date", "Net Other Support Service Charges",
                                     "GST on Net Other Support Service Charges"], 3: ["SECRETORDER6", "d", "10.25", "1.84"]},
            "Ads Cost": {1: ["band", "band"], 2: ["Campaign ID", "Total Ads Cost"]}}))
    put("meesho_PREVIOUS_PAYMENT_2026-01-01.zip", zipped.getvalue())
    put("1111-2222-3333-4444-5555_9.xlsx", workbook({"Help": {1: ["h"]}, "Orders": {1: ["ORDER ITEM ID", "SKU"]}}))
    put("6666-2222-3333-4444-5555_9.xlsx", workbook({"Help": {1: ["h"]}, "Returns": {1: ["Return ID", "SKU"]}}), age=-100)
    put("7777-2222-3333-4444-5555_9.xlsx", b"<html>sign in</html>")
    put("123.txt", "amazon-order-id\tsku\nSECRETORDER7\ty\n")
    put("124.txt", "something-else\tsku\n", age=-100)

    out = h.build([folder])
    said = json.dumps(out)
    by = {(e["report_id"], e["sheet_id"]): e for e in out["headers"]}

    def names(report, sheet_name=""):
        return [c["header"] for c in by.get((report, sheet_name), {"columns": []})["columns"]]

    check("nothing from a data line, a title line or a lookup sheet reaches the output", "SECRET" not in said)
    check("the newest file is read, trailing empty cells dropped, spaces kept",
          names("fk_returns") == ["Order ID", "Customer State", "Return Reason", " SKU ", "SKU"])
    cols = by[("fk_returns", "")]["columns"]
    check("a repeated name carries its occurrence number and a safe key",
          [(c["key"], c["occurrence"]) for c in cols[3:]] == [("sku", 1), ("sku", 2)])
    check("each column has its class", [c["class"] for c in cols] ==
          ["order identifier", "tax field", "other", "other", "other"])
    check("the header hash follows the exact header", len(by[("fk_returns", "")]["header_hash"]) == 64
          and by[("fk_returns", "")]["header_hash"] != by[("me_returns", "")]["header_hash"])
    check("Meesho returns: the line starting S No is found under its title lines",
          names("me_returns") == ["S No", "Suborder Number", "AWB Number"])
    check("an ads file: title lines skipped, the separator is the header line's own",
          names("fk_ads_daily") == ["Campaign ID", "date", "spend", "clicks"])
    check("Amazon settlements: tab-separated header", names("az_settlements") == ["settlement-id", "total-amount", "order-id"])
    check("payments: each sheet's own header row", names("fk_payments", "Orders") == PAY_HEAD
          and names("fk_payments", "Ads") == ["NEFT ID", "Wallet Redeem"])
    check("Help, Disclaimer and pick-list sheets are not reports",
          not any(sheet_name.lower() in h.NOT_A_REPORT for _, sheet_name in by))
    check("a Meesho payments zip is opened", names("me_payments", "Order Payments")[:2] == ["Sub Order No", "Payment Date"]
          and names("me_payments", "Ads Cost") == ["Campaign ID", "Total Ads Cost"])
    check("a quality workbook's header is on its third row",
          names("fk_quality_insights", "Customer Return Insight Report") == ["Listing Id", "SKU Id"])
    check("a listing file: the report sheet only", names("fk_listings", "listing") == ["Seller SKU Id", "MRP"]
          and [s for r, s in by if r == "fk_listings"] == ["listing"])
    check("a line that looks like data is refused and named, so is an empty sheet",
          sorted(out["sheets_without_a_header"]) == [
              f"{where}: no header line on the expected row" for where in (
                  "fk_listings sheet '123_default'", "fk_listings sheet 'bad'", "fk_listings sheet 'blank'",
                  "fk_listings sheet 'torn'", "fk_payments sheet 'Summary of report'")])
    kinds = {c["header"]: c["class"] for c in h.columns([
        "ship-city", "ship-postal-code", "ship-country", "recipient-name", "Name", "Customer GSTIN", "buyer-email",
        "Country of Origin ISO code", "Sessions - Mobile App", "order-item-code", "amount-description", "item-description",
        "item-note", "Reason for Credit Entry", "Last Update", "Last updated", "Comments", "SAFE-T claim state"])}
    check("buyer details are classed to be blanked", all(kinds[n] == "buyer field" for n in (
        "ship-city", "ship-postal-code", "ship-country", "recipient-name", "Name", "Customer GSTIN", "buyer-email")))
    check("money, status and the seller's own words are not blanked with them", all(kinds[n] == "other" for n in (
        "Country of Origin ISO code", "Sessions - Mobile App", "amount-description", "item-description", "item-note",
        "Reason for Credit Entry", "Last updated", "SAFE-T claim state")))
    check("Amazon's item code is an order identifier, a note is free text", kinds["order-item-code"] == "order identifier"
          and kinds["Last Update"] == kinds["Comments"] == "free text")
    check("Flipkart's GST details sheet names its columns on the second row",
          h.rule("fk_payments", "GST_Details", ("Orders", "GST_Details")) == (2, None))
    check("a seller's code in a sheet's name is never written out", "fedcba9876543210" not in said
          and "0123456789abcdef" not in said)
    check("a nameless download is known by what it holds", names("fk_orders", "Orders") == ["ORDER ITEM ID", "SKU"]
          and names("az_orders") == ["amazon-order-id", "sku"])
    check("a report with no file is listed as missing", "az_health" in out["missing_reports"]
          and "fk_returns" not in out["missing_reports"])
    check("payment keys: the columns are there", out["payment_keys"] == {
        "fk_payments": {"columns": ["NEFT ID"], "all_present": True},
        "me_payments": {"columns": ["Payment Date"], "all_present": True},
        "az_settlements": {"columns": ["settlement-id"], "all_present": True}})
    fee = next(r for r in out["rounding"] if r["figure"] == "GST on MP Fees")
    # 10.25 once (twice sent), 10.35, 12.75, 10.15: 1.845 -> 1.85 up; 1.863 -> 1.86; 2.295 -> 2.29 cut; 1.827 finer.
    check("rounding: lines that need none are left out, a repeat counts once", fee["lines"] == 4)
    check("rounding: halves and finer figures are counted", (fee["half"], fee["finer"]) == (2, 1))
    check("rounding: each way counted against the stated figure",
          (fee["half_up"], fee["half_even"], fee["cut_off"]) == (2, 1, 2))
    check("rounding: a sheet without the columns says no lines",
          next(r for r in out["rounding"] if r["figure"] == "GST on Net Other Support")["lines"] == 0)

    amazon = h.text_header(b'"Definitions"\n"x"\n"date/time","order id"\n"1","2"\n', 1, "date/time|settlement-id")
    check("Amazon transactions: the header is found by how it starts", amazon == ["date/time", "order id"])
    limit = h.rounding([folder / "4147-aaaa-bbbb-cccc-dddd_1.xlsx"], "fk_payments", "Orders", 2, "GST on MP Fees",
                       ("Marketplace Fee",), lambda f: f * h.GST, wanted=2)
    check("rounding stops at the lines wanted", limit["lines"] == 2)
    check("a figure that is not a number is no line", h.money("N/A") is None and h.money("1,234.50") == 1234.5)

    # Each name a platform saves under is found; a report with no name pattern is listed as missing.
    saved = folder.parent / (folder.name + "-names")
    saved.mkdir()
    for name in ("flipkart_claim_1.csv", "flipkart_fk_views_1.csv", "meesho_me_catalog_1.csv", "meesho-catalog-insight-1.csv",
                 "meesho-catalog-health-1.csv", "meesho_ads_1.csv", "Kartaan_campaign_by_day_1.csv",
                 "All+Listings+Report_1.csv", "Referral+Fee+Preview_1.csv"):
        (saved / name).write_text("Alpha,Beta\n1,2\n", encoding="utf-8")
    (saved / "some-claims.csv").write_text("SAFE-T Claim ID,Beta\n1,2\n", encoding="utf-8")
    named = h.build([saved])
    check("each saved name is matched to its report", {e["report_id"] for e in named["headers"]} == {
        "fk_claims", "fk_views", "me_catalog", "me_views", "me_quality", "me_ads", "az_ads", "az_listings",
        "az_fee_preview", "az_claims"})
    check("a report with no name to look for is listed as missing",
          {"me_claims", "me_product_performance", "me_pricing"} <= set(named["missing_reports"]))

    # An old-format Excel file (.xls) is read too, a sheet with nothing in it is listed.
    old = folder.parent / (folder.name + "-old")
    old.mkdir()
    (old / "flipkart_fk_listings_1.xls").write_bytes(xls_checks.an_old_spreadsheet(xls_checks.a_workbook(
        {"listing": [["Seller SKU Id", "MRP"], ["SECRETSKU", 5]], "blank": []})))
    read_old = h.build([old])
    check("an old-format Excel file gives its header", [[c["header"] for c in e["columns"]] for e in read_old["headers"]]
          == [["Seller SKU Id", "MRP"]] and "SECRET" not in json.dumps(read_old))

    check("the extra payment sheets' rule is for payment reports only",
          h.rule("az_settlements", "GST_Details", ("x",)) != (h.payments.EXTRA_HEADER_ROW, None))
    check("only a report's main sheet takes the reader's header row, even when it was renamed",
          h.rule("fk_payments", "Summary of report", ("Orders", "Summary of report")) == (1, None)
          and h.rule("fk_payments", "Renamed", ("Renamed",))[0] == 2)
    check("rounding: one half line is counted as one half", h.rounding(
        [folder / "4147-aaaa-bbbb-cccc-dddd_1.xlsx"], "fk_payments", "Orders", 2, "GST on MP Fees",
        ("Marketplace Fee",), lambda f: f * h.GST, wanted=1)["half"] == 1)
    check("rounding: all four figures are reported", {r["figure"] for r in out["rounding"]} == {
        "GST on MP Fees", "Discount in MP fees", "GST on Discount", "GST on Net Other Support"})

    # The newest payment file's lines are counted first. Its 60 fees give exact halves, the older file's 60 give none.
    books = folder.parent / (folder.name + "-books")
    # The older file is in the folder listed first, so the order the files are found in is not the order they are read in, on any system.
    for folder_of, name, start, age in (("a", "flipkart_payments_1.xlsx", 1035, 100), ("b", "zzzz-aaaa-bbbb-cccc-dddd_1.xlsx", 1025, 0)):
        (books / folder_of).mkdir(parents=True)
        (books / folder_of / name).write_bytes(payments_book([pay_line(f"{(start + 50 * n) / 100:.2f}", "1.00") for n in range(60)]))
        os.utime(books / folder_of / name, (1_700_000_000 - age, 1_700_000_000 - age))
    newest = next(r for r in h.build([books / "a", books / "b"])["rounding"] if r["figure"] == "GST on MP Fees")
    check("rounding takes the newest payment file first", (newest["lines"], newest["half"]) == (50, 50))

    put("BusinessReport-1.csv", "Quantité,Sessions\n")
    run = [sys.executable, str(Path(h.__file__)), str(folder / "out.json"), str(folder)]
    import subprocess
    said_so = subprocess.run(run, capture_output=True, text=True, timeout=120).stdout
    check("the command writes the file and says what is missing",
          json.loads((folder / "out.json").read_text(encoding="utf-8"))["headers"] and "az_health" in said_so
          and "sheet 'bad'" in said_so)
    check("a header in another script is written as it is", "Quantité" in (folder / "out.json").read_text(encoding="utf-8"))
except Exception as error:  # a change that stops the run is a failed check, not a silent crash
    check(f"every check could be run ({type(error).__name__}: {error})", False)
finally:
    for extra in ("", "-names", "-old", "-books"):
        shutil.rmtree(str(folder) + extra, ignore_errors=True)

print(f"\n{ran} checks, {len(failures)} failed")
sys.exit(1 if failures or not ran else 0)
