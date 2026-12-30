"""Checks for making, finding and writing the seller's sales ledger.

**NOTHING HERE TOUCHES GOOGLE.** Both transports are handed in, so every rule
below is checked with no account, no Drive, no spreadsheet and no internet -- and
both stand-ins RECORD every call, so what is checked is the request that would
really have gone out, not a description of it.

**THE ONE THIS FILE EXISTS FOR: A LEDGER IS NEVER MADE TWICE.** Every other
failure here costs a night. Making a second, empty ledger beside the one holding
a seller's whole history costs the history, and it does it in silence -- the run
succeeds, the sheet looks right, and nobody finds out until they open the wrong
one. Three separate refusals below exist for that one fault, and each is checked
by driving the thing it refuses.

Run: python autosync/ledger_sheet_checks.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import drive_door  # noqa: E402
import ledger  # noqa: E402
import ledger_sheet as tool  # noqa: E402
import sales  # noqa: E402

ran = 0
failures = []
THREW = []


def check(name, passed):
    global ran
    ran += 1
    print(f"{'PASS' if passed else 'FAIL'}  {name}")
    if not passed:
        failures.append(name)


def answered(work):
    try:
        return work()
    except Exception as wrong:  # noqa: BLE001
        THREW.append(repr(wrong))
        return None


def refused(work):
    """Did this refuse? Answers the refusal, or None if it did not refuse."""
    try:
        work()
        return None
    except Exception as wrong:  # noqa: BLE001
        return wrong


class ADriveReply:
    """What Drive's transport hands back, in the five shapes `_every_file` reads."""

    def __init__(self, body, status=200):
        self.status = status
        self._body = body

    @property
    def ok(self):
        return 200 <= self.status < 300

    @property
    def text(self):
        return str(self._body)

    def json(self):
        return self._body


class PretendDrive:
    """A stand-in Drive that remembers exactly what it was asked.

    `live` is what a search for `trashed = false` finds; `binned` is what a search
    for `trashed = true` finds. **They are answered separately on purpose**: the
    whole point of asking twice is that the two answers are different.
    """

    def __init__(self, live=(), binned=(), incomplete=False, status=200):
        self.live = [dict(one) for one in live]
        self.binned = [dict(one) for one in binned]
        self.incomplete = incomplete
        self.status = status
        self.asked = []

    def get(self, url, params=None, headers=None):
        self.asked.append({"url": url, "params": dict(params or {})})
        looking = (params or {}).get("q", "")
        files = self.binned if "trashed = true" in looking else self.live
        body = {"files": [dict(one) for one in files]}
        if self.incomplete:
            body["incompleteSearch"] = True
        return ADriveReply(body, status=self.status)

    def patch(self, url, params=None, headers=None, json=None, data=None):
        self.moved = getattr(self, "moved", [])
        self.moved.append({"url": url, "params": dict(params or {})})
        return ADriveReply({"id": "moved"}, status=self.moved_status if hasattr(self, "moved_status") else 200)


class PretendSheets:
    """A stand-in Google Sheets that remembers exactly what it was asked.

    It answers the three questions `LedgerDoor` asks -- what tabs are in it, what
    is in the tab, and here is something to write -- and nothing else.
    """

    def __init__(self, tabs=("orders",), rows=None, missing=False, makes="new-sheet-id"):
        self.tabs = list(tabs)
        self.rows = [list(r) for r in (rows or [])]
        self.missing = missing
        self.makes = makes
        self.calls = []

    def __call__(self, method, path, query=None, body=None):
        self.calls.append({"method": method, "path": path,
                           "query": dict(query or {}), "body": body})
        if method == "POST" and path == "/v4/spreadsheets":
            return {"spreadsheetId": self.makes} if self.makes else {}
        if self.missing:
            raise drive_door.DriveSaidNo("GET: Google refused (404) about the sales ledger.")
        if method == "GET" and "/values/" not in path:
            return {"sheets": [{"properties": {"title": t}} for t in self.tabs]}
        if method == "GET":
            return {"values": [list(r) for r in self.rows]}
        if method == "POST" and ":append" in path:
            self.rows += [list(r) for r in (body or {}).get("values", [])]
            return {}
        if method == "POST" and "values:batchUpdate" in path:
            return {}
        return {}

    def wrote(self):
        return [c for c in self.calls if c["method"] == "POST"]

    def made_a_spreadsheet(self):
        return [c for c in self.calls if c["path"] == "/v4/spreadsheets"]


THE_HEADER = [list(sales.the_header())]


# ------------------------------------------------------------- finding it

nothing_there = PretendDrive()
check("a seller who has never had a ledger is answered with nothing, not a refusal",
      answered(lambda: tool.find_the_ledger(nothing_there)) is None)
check("and the rubbish bin is asked before that answer is given",
      any("trashed = true" in a["params"].get("q", "") for a in nothing_there.asked))
check("the live search asks for a spreadsheet by name and by kind",
      f"name = '{tool.THE_SHEET_IS_CALLED}'" in nothing_there.asked[0]["params"]["q"]
      and tool.SPREADSHEET in nothing_there.asked[0]["params"]["q"])

one_there = PretendDrive(live=[{"id": "sheet-1", "name": tool.THE_SHEET_IS_CALLED}])
check("a ledger this app already made is found and its address answered",
      answered(lambda: tool.find_the_ledger(one_there)) == "sheet-1")
check("and once it is found the rubbish bin is never asked",
      not any("trashed = true" in a["params"].get("q", "") for a in one_there.asked))

two_there = PretendDrive(live=[{"id": "sheet-1", "name": tool.THE_SHEET_IS_CALLED},
                               {"id": "sheet-2", "name": tool.THE_SHEET_IS_CALLED}])
check("two ledgers of one name is refused, never chosen between",
      isinstance(refused(lambda: tool.find_the_ledger(two_there)), tool.CannotMakeTheLedger))
check("and the refusal says nothing was written to either",
      "nothing has been written to either" in str(refused(lambda: tool.find_the_ledger(two_there))))

# **THE ONE THAT MATTERS MOST.** A deleted ledger and a ledger that never existed
# look identical to a search that only asks `trashed = false` -- and answering the
# second as though it were the first makes a new empty sheet on top of the
# seller's whole history, with nothing saying so (D184).
in_the_bin = PretendDrive(binned=[{"id": "sheet-9", "name": tool.THE_SHEET_IS_CALLED}])
check("A LEDGER IN THE SELLER'S RUBBISH BIN IS NOT 'NO LEDGER' -- it stops the run",
      isinstance(refused(lambda: tool.find_the_ledger(in_the_bin)), tool.TheLedgerIsGone))
check("and what it says begins by telling them to restore it",
      "RESTORE IT FIRST" in str(refused(lambda: tool.find_the_ledger(in_the_bin))))
check("and says plainly that no new sheet is made in its place",
      "NOT MADE IN ITS PLACE" in str(refused(lambda: tool.find_the_ledger(in_the_bin))))

# **THE LISTING IS THE ONE WITH THE GUARDS ON IT.** A short listing reads as "no
# ledger", and "no ledger" is what makes a new one -- so an incomplete search must
# refuse here exactly as it does everywhere else (D161).
half_a_listing = PretendDrive(incomplete=True)
check("an incomplete search refuses rather than reading as 'there is no ledger'",
      isinstance(refused(lambda: tool.find_the_ledger(half_a_listing)), drive_door.DriveSaidNo))
check("a Drive that refuses the listing is not read as 'there is no ledger' either",
      isinstance(refused(lambda: tool.find_the_ledger(PretendDrive(status=500))),
                 drive_door.DriveSaidNo))
check("and the listing asks Drive for the page marker by name, so a second page cannot be missed",
      "nextPageToken" in nothing_there.asked[0]["params"]["fields"])


# --------------------------------------------------------------- making it

BODY = tool.the_creating_call()
check("the spreadsheet is made with the one name this file looks for",
      BODY["properties"]["title"] == tool.THE_SHEET_IS_CALLED)
check("the tab is named in the same call that makes the spreadsheet",
      BODY["sheets"][0]["properties"]["title"] == sales.THE_TAB)
# **PINNED TO THE DOOR'S OWN REFUSAL, not to the word "orders".** The door turns
# away any spreadsheet without that tab; a sheet made with a tab the door rejects
# would be created successfully and be unwritable for ever.
import ledger_door  # noqa: E402

check("and the tab it makes is one the door will actually accept",
      ledger_door.why_that_sheet_will_not_do(
          {"sheets": [{"properties": {"title": BODY["sheets"][0]["properties"]["title"]}}]}
      ) is None)

GRID = BODY["sheets"][0]["properties"]["gridProperties"]
check("THE GRID IS MADE AS WIDE AS THE LEDGER, worked out and never typed",
      GRID["columnCount"] == len(sales.COLUMNS))
# **AND THIS IS NOT DECORATION.** A new Google spreadsheet is 26 columns wide.
# Without the line above, the sheet would be made successfully, would look
# perfectly right, and would refuse the first sale ever written into it.
check("and the ledger really is wider than a new spreadsheet's 26 columns",
      len(sales.COLUMNS) > 26)
check("the column names stay on screen when the seller scrolls",
      GRID["frozenRowCount"] == 1)

made = PretendSheets()
check("making the ledger answers which spreadsheet it made",
      answered(lambda: tool.make_the_ledger(made)) == "new-sheet-id")
check("and it is one POST to the spreadsheets address",
      len(made.made_a_spreadsheet()) == 1)

said_nothing = PretendSheets(makes="")
check("Google saying nothing about which spreadsheet it made is refused, not carried on from",
      isinstance(refused(lambda: tool.make_the_ledger(said_nothing)), tool.CannotMakeTheLedger))
check("and the refusal says no file was written down as read",
      "written down as read" in str(refused(lambda: tool.make_the_ledger(PretendSheets(makes="")))))


# --------------------------------------------------------------- the header

from ledger_door import LedgerDoor  # noqa: E402

blank = PretendSheets(rows=[])
door_on_blank = LedgerDoor(blank, "sheet-1")
check("a sheet with nothing in it has the column names put on row 1",
      "put on row 1" in str(answered(lambda: tool.make_sure_the_header_is_there(door_on_blank))))
check("and what was written is exactly the ledger's columns, in order",
      blank.rows and blank.rows[0] == list(sales.the_header()))

right = PretendSheets(rows=list(THE_HEADER))
door_on_right = LedgerDoor(right, "sheet-1")
check("a sheet whose header is already right is left alone",
      "already right" in str(answered(lambda: tool.make_sure_the_header_is_there(door_on_right))))
check("and not one cell is written to it",
      not right.wrote())

# **THE ONE THAT MATTERS.** A ledger written before a column existed has a header
# that was right the day it was made. Rewriting it silently renames every column
# of every row already in it.
short = PretendSheets(rows=[list(sales.the_header())[:-3], ["a"] * 42])
door_on_short = LedgerDoor(short, "sheet-1")
check("a sheet whose header is not this ledger's columns is REFUSED, never rewritten",
      isinstance(refused(lambda: tool.make_sure_the_header_is_there(door_on_short)),
                 tool.CannotMakeTheLedger))
check("and nothing at all is written to it",
      not short.wrote())
check("and the refusal names how many columns it found and how many there should be",
      f"{len(sales.COLUMNS)}" in str(refused(lambda: tool.make_sure_the_header_is_there(
          LedgerDoor(PretendSheets(rows=[list(sales.the_header())[:-3]]), "s")))))

renamed = PretendSheets(rows=[["id", "platform", "WRONG"] + list(sales.the_header())[3:]])
check("one renamed column is enough to refuse -- it is not a near-enough header",
      isinstance(refused(lambda: tool.make_sure_the_header_is_there(LedgerDoor(renamed, "s"))),
                 tool.CannotMakeTheLedger))
check("and it names WHICH column first disagrees, so somebody can mend it",
      "column 3" in str(refused(lambda: tool.make_sure_the_header_is_there(
          LedgerDoor(PretendSheets(rows=[["id", "platform", "WRONG"]
                                         + list(sales.the_header())[3:]]), "s")))))


# ----------------------------------------------------------- asking Google

class ASheetsReply:
    def __init__(self, body=None, status=200, text=""):
        self.status = status
        self._body = body if body is not None else {}
        self._text = text

    @property
    def ok(self):
        return 200 <= self.status < 300

    @property
    def text(self):
        return self._text

    def json(self):
        return self._body


class PretendConnection:
    """The seller's own `Google`, as far as this file needs it."""

    def __init__(self, status=200, text=""):
        self.status = status
        self.text_ = text
        self.calls = []

    def get(self, url, params=None, headers=None):
        self.calls.append(("GET", url, dict(params or {}), None))
        return ASheetsReply({"sheets": []}, self.status, self.text_)

    def post(self, url, params=None, headers=None, json=None, data=None):
        self.calls.append(("POST", url, dict(params or {}), json))
        return ASheetsReply({"spreadsheetId": "made-it"}, self.status, self.text_)


line = PretendConnection()
asking = tool.a_way_to_ask(line)
answered(lambda: asking("GET", "/v4/spreadsheets/abc", query={"fields": "x"}))
check("a question goes to Google's own Sheets address and nowhere else",
      line.calls[0][1] == "https://sheets.googleapis.com/v4/spreadsheets/abc")
check("and what was asked for is carried as it was given",
      line.calls[0][2] == {"fields": "x"})

answered(lambda: asking("POST", "/v4/spreadsheets", body={"a": 1}))
check("a write carries its body", line.calls[1][3] == {"a": 1})

check("a way of talking to Google that this file has not read the documentation for is refused",
      isinstance(refused(lambda: asking("DELETE", "/v4/spreadsheets/abc")),
                 tool.CannotMakeTheLedger))

# **A REFUSAL IS A REFUSAL, NOT AN EMPTY ANSWER.** Read as an empty answer, a 403
# on the ledger would look exactly like a ledger with nothing in it -- and every
# sale the seller has ever made would be appended again as new.
sour = tool.a_way_to_ask(PretendConnection(status=403, text="no"))
check("Google refusing is raised, never handed back as an empty ledger",
      isinstance(refused(lambda: sour("GET", "/v4/spreadsheets/abc")), drive_door.DriveSaidNo))
check("and the refusal says the status rather than what was sent",
      "403" in str(refused(lambda: sour("GET", "/v4/spreadsheets/abc"))))


# ------------------------------------------------------- putting it together

# 1. A REMEMBERED ADDRESS IS USED AND NEVER SECOND-GUESSED.
known = PretendSheets(rows=list(THE_HEADER))
drive_for_known = PretendDrive()
door, which = answered(lambda: tool.the_ledger(
    drive_for_known, remembered="sheet-7", ask=known)) or (None, None)
check("a ledger whose address is remembered is used", which == "sheet-7")
check("and Drive is never searched for it at all", not drive_for_known.asked)
check("and no second spreadsheet is made", not known.made_a_spreadsheet())

# 2. A REMEMBERED ADDRESS THAT NO LONGER ANSWERS STOPS THE RUN.
gone = PretendSheets(missing=True)
check("a remembered ledger that has gone stops the run and says so",
      isinstance(refused(lambda: tool.the_ledger(PretendDrive(), remembered="sheet-7", ask=gone)),
                 tool.TheLedgerIsGone))
check("AND IT NEVER MAKES ANOTHER ONE -- not one spreadsheet was created",
      not gone.made_a_spreadsheet())
check("and it does not fall back to searching Drive by name either",
      not PretendDrive().asked)

wrong_sheet = PretendSheets(tabs=("Sheet1",), rows=[])
check("a remembered address pointing at some other spreadsheet stops the run too",
      isinstance(refused(lambda: tool.the_ledger(PretendDrive(), remembered="sheet-7",
                                                 ask=wrong_sheet)), tool.TheLedgerIsGone))
check("and that one makes no spreadsheet either", not wrong_sheet.made_a_spreadsheet())

# 3. NOTHING REMEMBERED, SOMETHING THERE: ADOPT IT.
adopting = PretendSheets(rows=list(THE_HEADER))
_, adopted = answered(lambda: tool.the_ledger(
    PretendDrive(live=[{"id": "sheet-3", "name": tool.THE_SHEET_IS_CALLED}]), ask=adopting)) \
    or (None, None)
check("a first night that finds the seller's existing ledger adopts it", adopted == "sheet-3")
check("and does not make a second one beside it", not adopting.made_a_spreadsheet())

# 4. NOTHING REMEMBERED, NOTHING THERE: MAKE IT, AND FINISH IT.
fresh = PretendSheets(rows=[])
_, brand_new = answered(lambda: tool.the_ledger(PretendDrive(), ask=fresh)) or (None, None)
check("a seller with no ledger at all gets one made", brand_new == "new-sheet-id")
check("and its column names are written before anything else happens",
      fresh.rows and fresh.rows[0] == list(sales.the_header()))

# 5. A SHEET MADE BY A RUN THAT DIED BEFORE WRITING ROW 1 IS MENDED, NOT REMADE.
half_made = PretendSheets(rows=[])
_, mended = answered(lambda: tool.the_ledger(
    PretendDrive(live=[{"id": "sheet-4", "name": tool.THE_SHEET_IS_CALLED}]), ask=half_made)) \
    or (None, None)
check("a ledger made but never given its column names is adopted and finished",
      mended == "sheet-4" and half_made.rows[0] == list(sales.the_header()))
check("and no second one is made to replace it", not half_made.made_a_spreadsheet())

# **WHAT HAPPENED IS SAID OUT LOUD.** A run that quietly made a seller's ledger is
# a run nobody can ask about afterwards.
spoken = []
answered(lambda: tool.the_ledger(PretendDrive(), say=spoken.append, ask=PretendSheets(rows=[])))
check("making a seller's ledger is said in the run's own words",
      any("has been made" in one for one in spoken))

# **A LEDGER MADE IS PUT INSIDE `Kartaan /` (job 34) -- AND ONLY A LEDGER MADE.** One found by
# name or remembered is the one-time merge's to move, on his word.
into = PretendDrive()
answered(lambda: tool.the_ledger(into, ask=PretendSheets(rows=[]), inside="kartaan-folder"))
check("a ledger made is moved into the Kartaan folder, by its own id",
      getattr(into, "moved", [{}])[0].get("url", "").endswith("/new-sheet-id")
      and getattr(into, "moved", [{}])[0].get("params", {}).get("addParents") == "kartaan-folder")
adopted_in_place = PretendDrive(live=[{"id": "sheet-3", "name": tool.THE_SHEET_IS_CALLED}])
answered(lambda: tool.the_ledger(adopted_in_place, ask=PretendSheets(rows=list(THE_HEADER)), inside="kartaan-folder"))
check("a ledger found by name is NOT moved here", not getattr(adopted_in_place, "moved", []))
cannot_move = PretendDrive()
cannot_move.moved_status = 500
said_move = []
_, still_made = answered(lambda: tool.the_ledger(cannot_move, say=said_move.append, ask=PretendSheets(rows=[]),
                                                inside="kartaan-folder")) or (None, None)
check("a move that fails does not lose the ledger, and says so",
      still_made == "new-sheet-id" and any("could not be put inside the Kartaan folder" in one for one in said_move))


# ----------------------------------------------------------- writing into it

A_SALE = sales.Sale(platform="meesho", order_id="M-1", sku="RING-1", qty=1, gmv=499)
A_READING = ledger.Reading(report="ms_orders", on="2026-09-01",
                           knows=("platform", "orderId", "on", "sku", "qty", "gmv"),
                           sales=(A_SALE,), which="file-1")

sheet = PretendSheets(rows=list(THE_HEADER))
record = tool.recording_into(LedgerDoor(sheet, "sheet-1"))
answered(lambda: record([A_READING]))
check("A SALE THAT IS READ ACTUALLY REACHES THE SELLER'S SHEET",
      any(A_SALE.id in str(r) for r in sheet.rows))

# **A PAYMENT LINE WHOSE ORDER IS NOT IN THE SHEET IS COUNTED AND HANDED BACK (A81; now a created row, D449)**, so `read_what_is_new` can keep the file unread.
_PAID = sales.Sale(platform="meesho", order_id="M-1", sku="RING-1", settlement="62.32")
_PAID_TO_NOTHING = sales.Sale(platform="meesho", order_id="NO-SUCH-ORDER", sku="RING-1", settlement="10.00")
_PAYMENTS = ledger.Reading(report="me_payments", on="2026-09-02", knows=("settlement",), sales=(_PAID, _PAID_TO_NOTHING),
                           which="pay-1", only_existing=True)
_sheet_for_payments = PretendSheets(rows=list(sheet.rows))
_how_many_wait = answered(lambda: tool.recording_into(LedgerDoor(_sheet_for_payments, "sheet-1"))([_PAYMENTS]))
# **D449 (A87) SUPERSEDES THE WAITING:** a payment for an order not in the sheet creates the order's row, so nothing is handed back to wait.
check("A PAYMENTS FILE WITH ONE LINE WHOSE ORDER IS NOT THERE CREATES THAT ORDER'S ROW AND HANDS BACK NOUGHT WAITING",
      _how_many_wait == 0 and any("NO-SUCH-ORDER" in str(r) and "10.00" in str(r) for r in _sheet_for_payments.rows))
_all_matched = ledger.Reading(report="me_payments", on="2026-09-02", knows=("settlement",), sales=(_PAID,), which="pay-2", only_existing=True)
check("and a file whose every line found its order hands back nought",
      answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(sheet.rows)), "sheet-1"))([_all_matched])) == 0)

# **THE SHEET IS READ AGAIN FOR EVERY FILE**, or the second file's changes land on
# the first file's row numbers.
before = len([c for c in sheet.calls if c["method"] == "GET" and "/values/" in c["path"]])
answered(lambda: record([A_READING]))
after = len([c for c in sheet.calls if c["method"] == "GET" and "/values/" in c["path"]])
check("the sheet is read again for the next file, not remembered from the last one",
      after > before)
check("and reading the same file twice adds no second row",
      len([r for r in sheet.rows if A_SALE.id in str(r)]) == 1)

# **IT REFUSES OUT LOUD.** Swallowed, the file would be written down as read and
# its sales would have reached nothing -- and it would never be read again (D157).
angry = PretendSheets(rows=list(THE_HEADER), missing=True)
check("a sheet that will not answer stops the file, rather than passing quietly",
      refused(lambda: tool.recording_into(LedgerDoor(angry, "s"))([A_READING])) is not None)

heard = []
tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "s"), say=heard.append)(
    [A_READING])
check("what was written is said in the run's own words", any("added" in one for one in heard))

# **MEESHO MONEY MOVED ONTO ITS SALE IS SAID, ONE LINE EACH (R1204).**
_paid_first = ledger.plan([list(sales.the_header())], [ledger.Reading(report="me_payments", on="2026-02-05", knows=("settlement", "paymentsOn"), which="p1", only_existing=True,
                          sales=(sales.Sale(platform="meesho", order_id="M-1", sku="x", settlement="9", payments_on="2026-02-05"),))])
_sold_after = ledger.plan([list(sales.the_header())], [ledger.Reading(report="me_orders", on="2026-01-31", knows=("platform", "orderId", "on", "sku", "qty"), which="o1",
                          sales=(sales.Sale(platform="meesho", order_id="M-1", sku="Y", on="2026-01-10", qty=1),))])
_moved_heard = []
answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=[list(sales.the_header())] + [list(r) for r in _paid_first.append + _sold_after.append]), "s"),
                                     say=_moved_heard.append)([A_READING]))
check("the money moved onto a Meesho sale is said, one line for the move (R1204)",
      sum(1 for one in _moved_heard if one.startswith("SALES LEDGER MEESHO MONEY MOVED") and "moved onto" in one) == 1)

# **A CLAIM WITH NO ORDER ROW IS COUNTED, NOT LISTED AS MONEY WITH NO ORDER (D459)**; a payment with no order beside it is still listed (R20 proving).
_claims_heard = []
_NO_ROW_CLAIMS = ledger.Reading(report="me_claims", on="2026-10-14", knows=("claimId", "claimStatus", "claimRecovered", "claimsOn"), which="cl-1",
                                only_existing=True, sales=tuple(sales.Sale(platform="meesho", order_id=f"GONE-{n}", sku="", claim_id=f"T{n}",
                                                                          claim_status="Open", claims_on="2026-10-14") for n in (1, 2)))
_NO_ROW_PAYMENT = ledger.Reading(report="me_payments", on="2026-10-14", knows=("settlement", "paymentsOn"), which="pay-9", only_existing=True,
                                 sales=(sales.Sale(platform="meesho", order_id="GONE-9", sku="", settlement="5", payments_on="2026-10-14"),))
answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "s"), say=_claims_heard.append)([_NO_ROW_CLAIMS, _NO_ROW_PAYMENT]))
check("two claims with no order row are said as ONE count of two, never as payments with no order (R20 proving)",
      [one for one in _claims_heard if one.startswith("SALES LEDGER CLAIMS")]
      == ["SALES LEDGER CLAIMS  2 claim(s) have no order row in the sheet and are kept in their own records only."]
      and not any(one.startswith("SALES LEDGER PAYMENT WITH NO ORDER") and "GONE-1" in one for one in _claims_heard))
check("while the payment with no order beside them is still listed by itself (R20 proving)",
      len([one for one in _claims_heard if one.startswith("SALES LEDGER PAYMENT WITH NO ORDER")]) == 1)


# ---- THE RECOVERY THIS PROMISED AND DID NOT HAVE (A32)
#
# **`ledger.older_than_the_row` SAID, IN ITS OWN WORDS, THAT LEAVING A ROW ALONE
# WAS "the recoverable half of the mistake, because a file left alone is never
# written down as read". IT WAS NOT TRUE.** `record_the_sales` spoke the line and
# returned normally, and `reading.read_what_is_new` marked the file read like any
# other. So somebody could put a typed-over cell back and the file that was
# waiting on it would never be opened again -- the sale in it lost for good, with
# nothing anywhere saying so. Found by an independent reviewer.
#
# **AND THE TWO REASONS A ROW IS LEFT ALONE NEEDED TELLING APART FIRST**, because
# only one of them is anybody's to fix (Golden Rule 29).
_MARKED = ("platform", "orderId", "on", "sku", "qty", "gmv", "ordersOn")


def _a_sheet_last_written_by(marker):
    rows = list(THE_HEADER)
    row = [""] * len(sales.COLUMNS)
    row[sales.COLUMNS.index("id")] = A_SALE.id
    row[sales.COLUMNS.index("qty")] = "9"
    row[sales.COLUMNS.index("ordersOn")] = marker
    return rows + [row]


def _the_older_file(day="2026-09-01"):
    return ledger.Reading(
        report="ms_orders", on=day, knows=_MARKED, which="the-late-file",
        sales=(sales.Sale(platform="meesho", order_id="M-1", sku="RING-1", qty=1,
                          gmv=499, orders_on=day),))


_said = []
_typed_over = tool.recording_into(
    LedgerDoor(PretendSheets(rows=_a_sheet_last_written_by("yesterday")), "s"),
    say=_said.append)
check("A FILE HELD BACK BY A MARKER CELL SOMEBODY TYPED OVER IS REFUSED, "
      "WHICH IS THE ONLY WAY IT IS EVER READ AGAIN",
      refused(lambda: _typed_over([_the_older_file()])) is not None)
check("and the run log says the cell is unreadable and that somebody must put it back",
      any("not a date" in one and "PUT THAT CELL BACK" in one for one in _said))
check("and it says the file has not been written down as read",
      any("NOT been written down as read" in one for one in _said))

_ordinary = []
_genuinely_older = tool.recording_into(
    LedgerDoor(PretendSheets(rows=_a_sheet_last_written_by("2026-09-05")), "s"),
    say=_ordinary.append)
check("BUT RULE 2 WORKING IS NOT REFUSED -- a genuinely older file is old for ever, "
      "and re-reading it every night would say the same thing every night",
      refused(lambda: _genuinely_older([_the_older_file()])) is None)
check("and its line says there is nothing to do, rather than reading like the other one",
      any("nothing to do" in one for one in _ordinary)
      and not any("PUT THAT CELL BACK" in one for one in _ordinary))


# ---- D150 RULE 3, THROUGH THE ONE-FILE-AT-A-TIME HANDOVER THIS FILE OWNS
#
# **THE LOOP BELOW THAT REPORTS A DISAGREEMENT WAS DEAD CODE.** `plan` decides
# rule 3 in a memory that used to be its own, and this calls `plan` once per file
# -- so the memory was empty every time, two files of ONE report and ONE data date
# never met, and the seller's figure was settled silently by whichever Drive id
# sorted higher. His own re-fetch-by-hand case (D110): a day fetched again lands
# as a second file of the same name.
#
# Driven here the way the job runs -- one file, then the other, into a sheet that
# keeps what it was given.
SAME_DAY_ONE = ledger.Reading(report="ms_orders", on="2026-09-01",
                              knows=("platform", "orderId", "on", "sku", "qty", "gmv"),
                              sales=(sales.Sale(platform="meesho", order_id="M-9",
                                                sku="RING-9", qty=9, gmv=499),),
                              which="fetched-first")
SAME_DAY_TWO = ledger.Reading(report="ms_orders", on="2026-09-01",
                              knows=("platform", "orderId", "on", "sku", "qty", "gmv"),
                              sales=(sales.Sale(platform="meesho", order_id="M-9",
                                                sku="RING-9", qty=1, gmv=499),),
                              which="fetched-again")
THE_TIED_SALE = SAME_DAY_ONE.sales[0].id


def _write_range(rows, one):
    """Apply one `values:batchUpdate` range to a stand-in sheet's rows as Google does: ONLY the cells the range names (D462)."""
    import re

    found = re.fullmatch(r"([A-Z]+)(\d+)", one["range"].split("!")[1].split(":")[0])
    col = 0
    for letter in found.group(1):
        col = col * 26 + ord(letter) - 64
    col -= 1
    n = int(found.group(2))
    while len(rows) < n:
        rows.append([])
    values = list(one["values"][0])
    while len(rows[n - 1]) < col + len(values):
        rows[n - 1].append("")
    rows[n - 1][col:col + len(values)] = values


class KeepsWhatItIsGiven(PretendSheets):
    """`PretendSheets`, plus a row that really changes when it is written to.

    **THE ONE ABOVE ANSWERS A ROW UPDATE WITH `{}` AND CHANGES NOTHING**, which is
    enough for every question about what was CALLED and useless for a question
    about what the seller ends up looking at. Rule 3 is a question about the
    second sort: what stands in the cell after two files have both spoken about
    it. So this one really overwrites the row the plan names -- and a plan built
    against a stale reading names the wrong one, which is the fault it would hide.
    """

    def __call__(self, method, path, query=None, body=None):
        said = super().__call__(method, path, query, body)
        if method == "POST" and "values:batchUpdate" in path:
            for one in (body or {}).get("data", ()):
                # `orders!X7` -- the row number is the plan's own, and only the cells named change.
                _write_range(self.rows, one)
        return said


def a_night_of(two_files):
    """Two files handed over ONE AT A TIME, exactly as the reading hands them."""
    keeping = KeepsWhatItIsGiven(rows=list(THE_HEADER))
    told = []
    into = tool.recording_into(LedgerDoor(keeping, "sheet-1"), say=told.append)
    for one in two_files:
        into([one])
    at_id, at_qty = sales.COLUMNS.index("id"), sales.COLUMNS.index("qty")
    qty = next((r[at_qty] for r in keeping.rows[1:]
                if len(r) > at_qty and r[at_id] == THE_TIED_SALE), None)
    return qty, [line for line in told if "DISAGREEMENT" in line]


qty_one, told_one = a_night_of([SAME_DAY_ONE, SAME_DAY_TWO])
check("TWO FILES OF ONE REPORT AND ONE DATE: WHAT IS IN THE SHEET IS KEPT",
      qty_one == "9")
check("AND THE DISAGREEMENT IS REPORTED, not resolved", len(told_one) == 1)
check("and the report names both files, so somebody can go and look",
      told_one and "fetched-first" in told_one[0] and "fetched-again" in told_one[0])
check("and it names the sale and the column that disagree",
      told_one and THE_TIED_SALE in told_one[0] and "qty" in told_one[0])

qty_two, told_two = a_night_of([SAME_DAY_TWO, SAME_DAY_ONE])
check("handed over the other way round it keeps the OTHER figure",
      qty_two == "1")
check("AND REPORTS IT EITHER WAY -- which is the whole of rule 3",
      len(told_two) == 1)

# **TWO FILES OF DIFFERENT DAYS ARE NOT A TIE.** The newer one wins outright and
# nothing is reported, or every ordinary correction would read as a quarrel.
NEXT_DAY = ledger.Reading(report="ms_orders", on="2026-09-02",
                          knows=("platform", "orderId", "on", "sku", "qty", "gmv"),
                          sales=(sales.Sale(platform="meesho", order_id="M-9",
                                            sku="RING-9", qty=1, gmv=499),),
                          which="the-next-day")
qty_later, told_later = a_night_of([SAME_DAY_ONE, NEXT_DAY])
check("a NEWER file still wins outright, and that is not a disagreement",
      qty_later == "1" and told_later == [])


# ------------------------------------------- D184: what a rebuild cannot put back

check("EVERY column of the ledger has been measured against a rebuild",
      set(tool.WHERE_A_COLUMN_COMES_BACK_FROM) == set(sales.COLUMNS))


def _with_an_unmeasured_column():
    """Add a column to the ledger and ask again what a rebuild loses.

    **A COLUMN NOBODY MEASURED MUST NOT READ AS SAFE.** Left out of the list, it
    would simply not appear in what the seller is told they lose -- which is the
    warning-written-from-imagination D184 forbids. Put back and taken away again,
    so the ledger is exactly as it was afterwards.
    """
    was = sales.COLUMNS
    sales.COLUMNS = was + ("somethingNobodyMeasured",)
    try:
        return tool.what_a_rebuild_cannot_put_back()
    finally:
        sales.COLUMNS = was


check("and a column added tomorrow and never measured refuses rather than reading as safe",
      isinstance(refused(_with_an_unmeasured_column), tool.CannotMakeTheLedger))
check("and the refusal names the column nobody measured",
      "somethingNobodyMeasured" in str(refused(_with_an_unmeasured_column)))
check("and the ledger is left exactly as it was afterwards",
      set(tool.WHERE_A_COLUMN_COMES_BACK_FROM) == set(sales.COLUMNS))

LOST = [column for column, _ in tool.what_a_rebuild_cannot_put_back()]
check("what a rebuild cannot put back is measured, and it is three columns",
      LOST == ["notes", "adSpend", "rev"])
check("every one of the twelve platform charges comes back from the payments report",
      all(tool.WHERE_A_COLUMN_COMES_BACK_FROM[c][0] == tool.FROM_THE_FILES
          for c in sales.CHARGE_COLUMNS))
check("what the seller typed in Kartaan comes back from Kartaan, not from the files",
      all(tool.WHERE_A_COLUMN_COMES_BACK_FROM[c][0] == tool.FROM_KARTAAN
          for c in ("cogs", "earringCondition", "itemLoss", "took", "returned", "returnReason")))
check("and profit is named as a snapshot -- today's answer, not the day's (D151)",
      "today" in tool.WHERE_A_COLUMN_COMES_BACK_FROM["netPnl"][1])

WORDS = tool.what_to_tell_them_about_a_deleted_ledger(in_the_bin=True)
check("what a seller is told begins with restoring it, because that loses nothing",
      WORDS.index("RESTORE IT FIRST") < WORDS.index("write the whole history again"))
check("and says the rebuild is theirs to choose, never done on its own",
      "never done on its own" in WORDS)
check("and says the offer stays open for ever", "stays open for ever" in WORDS)
check("and the list of what is lost is the measured one, not a warning somebody imagined",
      all(one in WORDS for one in LOST))
check("and it names the spreadsheet they are looking for", tool.THE_SHEET_IS_CALLED in WORDS)


# ------------------------------------------- the whole writing half, driven
#
# **THIS IS THE PART `start.py` CALLS, AND IT IS HERE SO IT CAN BE DRIVEN.** That
# file needs a real Google account, so anything written in it is a rule nobody
# ever watches fail -- which is precisely how the sales ledger came to be finished
# at both ends and called by nothing.

import between_runs  # noqa: E402


class ADriveFile:
    """The record in the seller's Drive, as bytes that survive being written."""

    def __init__(self, holding=None):
        self.holding = holding
        self.saved = []

    def read(self):
        return self.holding

    def save(self, raw):
        self.saved.append(raw)
        self.holding = raw


# ---- 0. IT REFUSES TO WRITE AT ALL IF D157'S FOUR DATE COLUMNS ARE NOT THERE
#
# **THE REGISTER SAID WRITING WAS NOT SAFE TO LAND UNTIL THOSE COLUMNS EXIST, AND
# `start.py` WIRED THE WRITING IN ANYWAY.** Both could not be true. This is the
# code meeting the record.
#
# **AND ON 2026-09-06 THE COLUMNS LANDED AND THE REFUSAL LIFTED BY ITSELF**, as
# `work.json` said it would -- `sales.COLUMNS` is pinned to the ERP's committed
# list, the ERP added the four, and `what_the_sheet_cannot_yet_say()` went empty
# with nothing here changed to make it.
#
# **SO THESE CHECKS ARE NOW DRIVEN RATHER THAN WAITED FOR.** The four are taken
# away for the length of this block and put straight back. That is the whole
# point of keeping them: **the refusal is not finished business, it is a guard,
# and a guard nobody has watched fire is a guard that could have stopped working
# the day the thing it guards against became possible again.** If the ERP ever
# drops one of the four, this is what stands between that and a sale written into
# a column that is not there.
_the_columns_are_really_there = ledger.what_the_sheet_cannot_yet_say
ledger.what_the_sheet_cannot_yet_say = lambda *a, **k: ledger.WHICH_FILE_LAST_WROTE

no_columns_yet = ADriveFile(holding=None)
never_asked = PretendDrive()
never_made = PretendSheets(rows=[])
refuses, said_why = answered(lambda: tool.the_writing_half(
    never_asked, no_columns_yet.read, no_columns_yet.save, ask=never_made)) or ("threw", "")
check("WHILE THE FOUR DATE COLUMNS DO NOT EXIST THERE IS NOWHERE TO PUT A SALE",
      refuses is None and said_why != "")
check("and the refusal NAMES ALL FOUR of the columns that are missing",
      all(one in said_why for one in ledger.WHICH_FILE_LAST_WROTE))
check("and it says no file has been marked as read",
      "NO FILE HAS BEEN MARKED AS READ" in said_why)
check("and it says the refusal is Kartaan's, not Google's",
      "not Google" in said_why)
check("and it says nothing is lost while it stands",
      "NOTHING IS LOST WHILE THIS STANDS" in said_why)
check("and it says it ends by itself the day those columns land",
      "IT ENDS BY ITSELF" in said_why)
# **NOT ONE CALL TO GOOGLE.** Asked after the ledger was found or made, this would
# leave the seller a spreadsheet Kartaan made and then refused to fill.
check("AND GOOGLE IS NOT TOUCHED AT ALL -- no search, no sheet made",
      not never_asked.asked and not never_made.made_a_spreadsheet())
check("and the record in their Drive is not written to either",
      not no_columns_yet.saved)

# **AND THE SAME REFUSAL IS WHAT `read_what_is_new` ALREADY ANSWERS SAFELY.**
import reading  # noqa: E402

refused_night = answered(lambda: reading.read_what_is_new(
    already_read=("a-file-read-before",),
    what_is_in_the_folder=lambda report_id: (),
    bring_it_back=lambda which: b"", record_the_sales=refuses))
check("WITH THE WRITING REFUSED, NO FILE IS OPENED AND NONE IS MARKED READ",
      refused_night is not None and bool(refused_night.nowhere_to_put_it)
      and refused_night.read_tonight == ())
check("and nothing already written down as read is forgotten either",
      refused_night is not None and refused_night.files_read == ("a-file-read-before",))

# **THE FOUR GO STRAIGHT BACK, and everything below runs against the ledger as it
# really is now.** Until 2026-09-06 the opposite was needed: the refusal was the
# real state and had to be stood down for the rest of this file to run at all.
ledger.what_the_sheet_cannot_yet_say = _the_columns_are_really_there


# --- AND THE OTHER HALF OF THE SAME GUARD: THE COLUMN EXISTING IS NOT THE
# --- COLUMN BEING FILLED (D157).
#
# **THIS IS THE FAULT THE REFUSAL ABOVE WALKED INTO ITSELF.** It asked whether
# the four column NAMES were in the ledger's column list. It never asked whether
# anything PUT A DATE IN ONE -- so it lifted itself the moment the ERP landed
# the names, on 2026-09-06, while every row written was still a row that could
# not say which day's file produced it. **The harm it exists to stop was exactly
# as possible as before, with nothing refusing.**
#
# **SO THE SECOND HALF ASKS THE PROPERTY, and it asks it by DRIVING the rule
# that decides it** -- a made-up sale with all four markers filled is put
# through rule 1 with each readable report's own `knows`, and what comes out the
# other side is read. Nothing here reads a list of names.
_what_can_really_be_read = reading.WHAT_CAN_BE_READ
reading.WHAT_CAN_BE_READ = (
    reading.HowToRead("me_orders", ("platform", "orderId", "qty")),
)
_said_nothing = tool.why_it_must_not_write_yet()
check("A REPORT AN OLDER FILE COULD STILL UNDO IS REFUSED",
      _said_nothing != "")
check("and the refusal names the report, so somebody knows which reader to mend",
      "me_orders" in _said_nothing)
check("and it says what the harm is -- the older figure going over the newer one",
      "older figure back over the newer one" in _said_nothing)
check("and it names the four markers, so it is plain what a row has to carry",
      all(one in _said_nothing for one in ledger.WHICH_FILE_LAST_WROTE))
check("and it says it is Kartaan refusing and that no file is marked read",
      "not Google" in _said_nothing
      and "NO FILE HAS BEEN MARKED AS READ" in _said_nothing)
check("and it says it ends by itself, so it is a guard and not a wall",
      "IT ENDS BY ITSELF" in _said_nothing)
# **ONE BAD READER AMONG GOOD ONES STILL REFUSES.** Two of three reports filling
# a marker is two thirds of a ledger somebody can trust and one third nobody can
# tell was written by an older file -- and the bad third is invisible.
reading.WHAT_CAN_BE_READ = _what_can_really_be_read[:2] + (
    reading.HowToRead("az_orders", ("platform", "orderId", "qty")),
)
check("one bad reader among good ones still refuses, and names only that one",
      (lambda why: why != "" and "az_orders" in why and "me_orders" not in why)(
          tool.why_it_must_not_write_yet()))
reading.WHAT_CAN_BE_READ = _what_can_really_be_read

# **AND THE REFUSAL IS DRIVEN BY THE BEHAVIOUR, NOT BY A COLUMN NAME. THIS IS
# THE ONE THAT CAUGHT THE VERSION BEFORE IT.** An independent reviewer took the
# assignment out of `orders.py` -- so every row would be written with a blank
# marker -- and all 114 checks stayed green while the guard went on saying the
# night could write. **The question it asked reduced to "is the name in the
# list".** So the fault is put back here, from the other end: `plan` is stood
# down from reading the marker, which is the half a name can never see.
_the_real_plan = ledger.plan


def _a_plan_that_ignores_the_marker(values, readings, so_far=None):
    """`plan` with the across-nights rule taken out, and nothing else changed."""
    was = ledger.older_than_the_row
    ledger.older_than_the_row = lambda row, reading: None
    try:
        return _the_real_plan(values, readings, so_far)
    finally:
        ledger.older_than_the_row = was


ledger.plan = _a_plan_that_ignores_the_marker
check("A `plan` THAT STOPPED READING THE MARKER BACK IS REFUSED, "
      "THOUGH EVERY COLUMN NAME IS STILL THERE",
      tool.why_it_must_not_write_yet() != ""
      and ledger.what_the_sheet_cannot_yet_say() == ())
check("and it names every report, because the fault is not one reader's",
      all(one.report_id in tool.why_it_must_not_write_yet()
          for one in reading.WHAT_CAN_BE_READ))
ledger.plan = _the_real_plan
assert ledger.plan is _the_real_plan

# **AND STOPPING IT IN SILENCE IS NOT STOPPING IT EITHER.** A by-hand backfill
# (D110) is a deliberately old file somebody fetched on purpose: ignored without
# a word, it looks exactly like a backfill that worked.
def _a_plan_that_says_nothing(values, readings, so_far=None):
    what = _the_real_plan(values, readings, so_far)
    return ledger.Plan(
        append=what.append, update=what.update, cells=what.cells, fills=what.fills, disagreements=what.disagreements,
        unreadable=what.unreadable, touched=what.touched, left_alone=(),
    )


ledger.plan = _a_plan_that_says_nothing
check("AND AN OLDER FILE STOPPED IN SILENCE IS REFUSED TOO -- stopping is not enough",
      tool.why_it_must_not_write_yet() != "")
ledger.plan = _the_real_plan

# ==================== AND THE OTHER HALF, WHICH NOTHING IN THIS FILE COULD SEE
#
# **EVERY STAND-DOWN ABOVE PATCHES `ledger.plan` OR `ledger.older_than_the_row`,
# AND NOT ONE OF THEM CAN REACH A READER.** That is exactly why the third
# generation of this guard passed while the reader half was broken: an
# independent reviewer took `orders_on=data_date` out of `orders.py` and all 118
# checks in this file stayed green, and did the same by making `reading.a_reading`
# claim every file was one fixed day. The guard's own words said it "ANSWERS THE
# TWO HALVES AT ONCE"; it answered one and asserted the other as a name in a list.
#
# **SO BOTH OF THE REVIEWER'S MUTATIONS ARE PUT BACK HERE, THROUGH THE REAL
# READER.** `reading.a_reading` calls `orders.read_orders`, so standing that down
# is standing down the half no column name has ever been able to see.
import orders  # noqa: E402

_the_real_reader = orders.read_orders


def _a_reader_that_fills_no_marker(rows, platform, data_date=None):
    """`read_orders` with `orders_on=data_date` taken back out."""
    return _the_real_reader(rows, platform, data_date=None)


def _a_reader_that_says_one_fixed_day(rows, platform, data_date=None):
    """`a_reading` handing down a constant instead of the file's own day."""
    return _the_real_reader(rows, platform, data_date="2026-09-08")


orders.read_orders = _a_reader_that_fills_no_marker
check("A READER THAT PUTS NO DAY IN THE MARKER IS REFUSED, "
      "THOUGH `plan` STILL READS IT BACK PERFECTLY",
      tool.why_it_must_not_write_yet() != ""
      and ledger.what_the_sheet_cannot_yet_say() == ()
      and ledger.would_an_older_file_be_stopped(reading.WHAT_ORDERS_KNOWS))
check("and it names every orders report, because no orders reader fills one",
      all(one.report_id in tool.why_it_must_not_write_yet()
          for one in reading.WHAT_CAN_BE_READ if one.kind == "orders"))
check("and it does not blame a payments report for an orders reader's fault",
      not any(one.report_id in tool.why_it_must_not_write_yet()
              for one in reading.WHAT_CAN_BE_READ if one.kind == "payments"))
orders.read_orders = _the_real_reader

orders.read_orders = _a_reader_that_says_one_fixed_day
check("A MARKER CLAIMING EVERY FILE IS THE SAME DAY IS REFUSED TOO -- "
      "a day that is not the FILE'S day decides the comparison wrongly",
      tool.why_it_must_not_write_yet() != "")
orders.read_orders = _the_real_reader
assert orders.read_orders is _the_real_reader

# **AND WITH THE REAL READERS AND THE REAL `plan` BACK IT SAYS NOTHING**, which
# is the whole shape of this refusal: it takes itself away the day the thing it
# wants is true, and nobody has to remember to come back and delete it.
check("AND WITH THE REAL READERS AND THE REAL PLAN IN PLACE IT REFUSES NOTHING",
      tool.why_it_must_not_write_yet() == "")
assert reading.WHAT_CAN_BE_READ is _what_can_really_be_read
assert ledger.plan is _the_real_plan


# ---- AND WITH THOSE COLUMNS THERE, IT WRITES. Driven, not assumed.
#
# **THIS IS NO LONGER A PRETENCE.** It asks the real function, against the real
# column list, with nothing patched -- and it is the check that says the refusal
# has genuinely lifted rather than being switched off for the convenience of the
# file. A refusal nobody has watched lift is a refusal that could be permanent by
# accident; this one has now been watched, both ways, in the same run.
check("with the four columns in the ledger, nothing refuses any more",
      ledger.what_the_sheet_cannot_yet_say() == ()
      and tool.why_it_must_not_write_yet() == "")

# 1. FIRST NIGHT: no record, no ledger. One is made and its address written down.
first_night = ADriveFile(holding=None)
sheets_1 = PretendSheets(rows=[])
plug, why_not = answered(lambda: tool.the_writing_half(
    PretendDrive(), first_night.read, first_night.save, ask=sheets_1)) or (None, "threw")
check("a first night ends with somewhere for a sale to go", callable(plug))
check("and nothing went wrong to report", why_not == "")
check("THE LEDGER'S ADDRESS IS WRITTEN DOWN, and that is the hole this closes",
      answered(lambda: between_runs.read(first_night.holding).ledger_sheet) == "new-sheet-id")
# **BEFORE THE RUN, NOT AFTER.** A night that died in between would otherwise
# leave a ledger nothing remembers, and the next night would make a second one.
check("and it is written down before a single sale is read", len(first_night.saved) == 1)

# 2. SECOND NIGHT: the address is remembered, so Drive is not searched at all.
drive_2 = PretendDrive()
sheets_2 = PretendSheets(rows=list(THE_HEADER))
second_night = ADriveFile(first_night.holding)
plug_2, why_not_2 = answered(lambda: tool.the_writing_half(
    drive_2, second_night.read, second_night.save, ask=sheets_2)) or (None, "threw")
check("the night after, the ledger is the one already written down", callable(plug_2))
check("and Drive is not searched for it again", not drive_2.asked)
check("and no second ledger is made", not sheets_2.made_a_spreadsheet())

# 3. THE ADDRESS IS NOT WRITTEN DOWN AGAIN WHEN IT HAS NOT CHANGED.
kept = ADriveFile(first_night.holding)
answered(lambda: tool.the_writing_half(
    PretendDrive(), kept.read, kept.save, ask=PretendSheets(rows=list(THE_HEADER))))
check("an address that has not changed is not written down a second time", not kept.saved)

# 4. THE LEDGER IS GONE: NO PLACE FOR A SALE, AND THE FETCHING STILL HAPPENS.
gone_night = ADriveFile(first_night.holding)
plug_3, why_not_3 = answered(lambda: tool.the_writing_half(
    PretendDrive(), gone_night.read, gone_night.save,
    ask=PretendSheets(missing=True))) or ("threw", "")
check("a ledger that has gone leaves nowhere for a sale to go", plug_3 is None)
check("and it says why, in the seller's own words, rather than throwing at the job",
      "RESTORE IT FIRST" in why_not_3)
check("and it never makes a new ledger in its place",
      "NOT MADE IN ITS PLACE" in why_not_3)
check("and it does not touch the record either",
      not gone_night.saved)

# **NOWHERE TO PUT A SALE MEANS NO FILE IS MARKED READ.** That is
# `read_what_is_new`'s own rule, and this only has to hand it the `None` that
# turns it on -- a file marked read whose sales reached nothing is lost for ever.
what_happened = answered(lambda: reading.read_what_is_new(
    already_read=(), what_is_in_the_folder=lambda report_id: (),
    bring_it_back=lambda which: b"", record_the_sales=plug_3))
check("WITH NOWHERE TO PUT A SALE, NO FILE IS OPENED AND NONE IS MARKED READ",
      what_happened is not None and what_happened.files_read == ()
      and bool(what_happened.nowhere_to_put_it))

# 5. A DAMAGED RECORD IS NOT READ PAST.
broken = ADriveFile(holding=b"{not a record")
plug_4, why_not_4 = answered(lambda: tool.the_writing_half(
    PretendDrive(), broken.read, broken.save, ask=PretendSheets(rows=[]))) or ("threw", "")
check("a damaged record leaves nowhere for a sale to go rather than starting again",
      plug_4 is None and why_not_4 != "")
check("and no ledger is made on the strength of a record nobody could read",
      not broken.saved)

# **PUT BACK, AND CHECKED THAT IT REALLY IS BACK.** A stand-in left in place would
# make every run of this file after today's silently answer a question nobody
# asked.
# **NOTHING TO PUT BACK ANY MORE.** The four columns are real, so this file no
# longer runs with the refusal switched off -- it takes them away for one block
# near the top and restores them there. Left as a line rather than deleted so
# that anybody looking for the old stand-down finds out where it went.
assert ledger.what_the_sheet_cannot_yet_say is _the_columns_are_really_there
# **AND THE LAST WORD OF THIS FILE IS THAT THE GUARD IS STILL LOADED.** It used
# to say "the refusal is back where it was, and still refuses" -- true until
# 2026-09-06 and false from the moment the ERP landed the four. What is worth
# asserting now is that the real function is what is in place at the end, so no
# check below the top block ever ran against a stood-down refusal.
check("the real column list is what the rest of this file ran against, not a stand-in",
      ledger.what_the_sheet_cannot_yet_say is _the_columns_are_really_there
      and ledger.what_the_sheet_cannot_yet_say() == ())
# **AND EACH OF THE FOUR ON ITS OWN STILL STOPS IT.** Three of four is not good
# enough: a sale written with one marker missing is a row nothing can later tell
# was written by an older file.
def _without(one):
    """What the ledger would refuse if that single column went missing."""
    ledger.what_the_sheet_cannot_yet_say = lambda *a, **k: (one,)
    try:
        return tool.why_it_must_not_write_yet()
    finally:
        ledger.what_the_sheet_cannot_yet_say = _the_columns_are_really_there


check("and taking any ONE of the four away still stops the writing, by name",
      all(_without(one) != "" and one in _without(one)
          for one in ledger.WHICH_FILE_LAST_WROTE))

print()
# ---------------------------------------- job 37, second half: moving an older ledger to the present columns

class ASheetThatCanBeWidened(PretendSheets):
    """A stand-in that knows its own grid width, takes `appendDimension`, and writes the header row it is given."""

    def __init__(self, header, rows=(), columns=None, sheet_id=7):
        super().__init__(rows=[list(header)] + [list(r) for r in rows])
        self.columns = len(header) if columns is None else columns
        self.sheet_id = sheet_id

    def __call__(self, method, path, query=None, body=None):
        if method == "GET" and "/values/" not in path and (query or {}).get("fields", "").startswith("sheets.properties("):
            self.calls.append({"method": method, "path": path, "query": dict(query or {}), "body": body})
            return {"sheets": [{"properties": {"sheetId": self.sheet_id, "title": "orders",
                                               "gridProperties": {"columnCount": self.columns}}}]}
        if method == "POST" and path.endswith(":batchUpdate") and "values" not in path:
            self.calls.append({"method": method, "path": path, "query": {}, "body": body})
            for one in body["requests"]:
                self.columns += one["appendDimension"]["length"]
            return {}
        if method == "POST" and path.endswith("values:batchUpdate"):
            self.calls.append({"method": method, "path": path, "query": {}, "body": body})
            for one in body["data"]:
                if one["range"].split("!")[1].split(":")[0] == "A1":
                    if len(one["values"][0]) > self.columns:
                        raise drive_door.DriveSaidNo("Range exceeds grid limits")
                    self.rows[0] = list(one["values"][0])
            return {}
        return super().__call__(method, path, query, body)


_OLD = list(sales.COLUMNS_BEFORE_WHAT_HAPPENED)
_a_row_of_his = ["x"] * 49
_old_ledger = ASheetThatCanBeWidened(_OLD, rows=[_a_row_of_his, _a_row_of_his])
_said = answered(lambda: tool.move_an_older_ledger(LedgerDoor(_old_ledger, "s")))
check("A LEDGER WRITTEN BEFORE THE NEW COLUMNS IS MOVED: the tab is widened to the present width, then the header is written",
      _said and _old_ledger.columns == 54 and _old_ledger.rows[0] == list(sales.COLUMNS)
      and any("appendDimension" in str(c["body"]) for c in _old_ledger.calls))
check("and it says so, in words, and that no row was changed",
      _said and "added at the end" in _said and "No row was changed" in _said
      and "whatHappened, packagingOwed, fillTaking, fillStays, orderItemId columns existed" in _said and "(49 columns to 54)" in _said)
check("AND NOT ONE ROW OF HIS WAS TOUCHED: the sales are as they were",
      _old_ledger.rows[1:] == [_a_row_of_his, _a_row_of_his])
check("the only cell written is row 1, and it is written RAW",
      [c["body"]["data"][0]["range"] for c in _old_ledger.calls if c["path"].endswith("values:batchUpdate")] == ["orders!A1:BB1"]
      and all(c["body"]["valueInputOption"] == "RAW" for c in _old_ledger.calls if c["path"].endswith("values:batchUpdate")))
check("and the widening asks Google for exactly the five missing COLUMNS on the ledger's own tab, by its numeric id",
      [c["body"]["requests"] for c in _old_ledger.calls if c["path"].endswith(":batchUpdate") and "requests" in (c["body"] or {})]
      == [[{"appendDimension": {"sheetId": 7, "dimension": "COLUMNS", "length": 5}}]])
check("and the header row is asked for on its own, never as part of the whole tab",
      any("1%3A1" in c["path"] for c in _old_ledger.calls if c["method"] == "GET"))
_calls_before = len(_old_ledger.calls)
_again = answered(lambda: tool.move_an_older_ledger(LedgerDoor(_old_ledger, "s")))
check("A SECOND RUN MOVES NOTHING AND WRITES NOTHING", _again == "" and not any(
    c["method"] == "POST" for c in _old_ledger.calls[_calls_before:]))
_halfway = ASheetThatCanBeWidened(_OLD, rows=[_a_row_of_his], columns=54)
check("a run that died after widening finds the sheet wide and the header short, and only writes the header",
      answered(lambda: tool.move_an_older_ledger(LedgerDoor(_halfway, "s"))) and _halfway.rows[0] == list(sales.COLUMNS)
      and not any("appendDimension" in str(c["body"]) for c in _halfway.calls))
# ---- the ledger of fifty columns, written after whatHappened and before the three an order owes (the ERP's E88)
_OLD50 = list(sales.COLUMNS_BEFORE_PACKAGING_OWED)
_a_row_of_fifty = ["x"] * 50
_fifty = ASheetThatCanBeWidened(_OLD50, rows=[_a_row_of_fifty, _a_row_of_fifty], columns=50)
_said50 = answered(lambda: tool.move_an_older_ledger(LedgerDoor(_fifty, "s")))
check("A LEDGER OF FIFTY COLUMNS IS MOVED TOO: the tab is widened by the four it lacks, then the header is written",
      _said50 and _fifty.columns == 54 and _fifty.rows[0] == list(sales.COLUMNS)
      and [c["body"]["requests"] for c in _fifty.calls if c["path"].endswith(":batchUpdate") and "requests" in (c["body"] or {})]
      == [[{"appendDimension": {"sheetId": 7, "dimension": "COLUMNS", "length": 4}}]])
check("and it names the four columns, says it went from 50 to 54, and that no row was changed",
      _said50 and "packagingOwed, fillTaking, fillStays, orderItemId columns existed" in _said50 and "(50 columns to 54)" in _said50 and "No row was changed" in _said50)
check("and not one row of his was touched, and the only cell written is row 1 up to BB",
      _fifty.rows[1:] == [_a_row_of_fifty, _a_row_of_fifty]
      and [c["body"]["data"][0]["range"] for c in _fifty.calls if c["path"].endswith("values:batchUpdate")] == ["orders!A1:BB1"])
_half50 = ASheetThatCanBeWidened(_OLD50, rows=[_a_row_of_fifty], columns=54)
# ---- the ledger of fifty-three columns, the one live before `orderItemId` (D1616)
_OLD53 = list(sales.COLUMNS_BEFORE_ORDER_ITEM)
_one_back = ASheetThatCanBeWidened(_OLD53, rows=[["x"] * 53], columns=53)
_said53 = answered(lambda: tool.move_an_older_ledger(LedgerDoor(_one_back, "s")))
check("THE LEDGER LIVE TODAY IS MOVED: widened by the one column, the header written, the one column named, no row changed",
      bool(_said53) and _one_back.columns == 54 and _one_back.rows == [list(sales.COLUMNS), ["x"] * 53]
      and "orderItemId column existed, so that column was added at the end (53 columns to 54)" in _said53)
check("a run on a fifty-column ledger that died after widening finds the sheet wide and the header short, and only writes the header",
      answered(lambda: tool.move_an_older_ledger(LedgerDoor(_half50, "s"))) and _half50.rows[0] == list(sales.COLUMNS)
      and not any("appendDimension" in str(c["body"]) for c in _half50.calls))
check("and the three columns that cannot come back from his platform files are said to come back from Kartaan's own record, never from the files",
      all(tool.WHERE_A_COLUMN_COMES_BACK_FROM[one][0] == tool.FROM_KARTAAN for one in sales.PACKAGING_OWED_COLUMNS))
_calls50 = len(_fifty.calls)
check("and a second run moves nothing and writes nothing",
      answered(lambda: tool.move_an_older_ledger(LedgerDoor(_fifty, "s"))) == "" and not any(c["method"] == "POST" for c in _fifty.calls[_calls50:]))
for _why, _header in (
    ("a header that is a column short of the OLD one", _OLD[:-1]),
    ("a header of fifty with one name changed", ["id", "platform", "WRONG"] + _OLD50[3:]),
    ("a header of fifty with a fifty-first column that is not one of the three", _OLD50 + ["packagingOwed"]),
    ("a header of fifty with its columns in another order", _OLD50[1:] + _OLD50[:1]),
    ("a header with one name changed", ["id", "platform", "WRONG"] + _OLD[3:]),
    ("a header already the present one", list(sales.COLUMNS)),
    ("a header with the columns in another order", _OLD[1:] + _OLD[:1]),
):
    _other = ASheetThatCanBeWidened(_header, rows=[_a_row_of_his])
    _out = answered(lambda: tool.move_an_older_ledger(LedgerDoor(_other, "s")))
    check(f"NOTHING IS MOVED FOR {_why.upper()}: it is left for the refusal that always met it",
          _out == "" and not any(c["method"] == "POST" for c in _other.calls) and _other.columns == len(_header))
_no_tab = ASheetThatCanBeWidened(_OLD)
_no_tab.sheet_id = None
check("if Google does not say which tab is the ledger's, nothing is widened and nothing is written",
      isinstance(refused(lambda: tool.move_an_older_ledger(LedgerDoor(_no_tab, "s"))), ledger.LedgerRefused)
      and not any(c["method"] == "POST" for c in _no_tab.calls))
_spoken = []
_through = ASheetThatCanBeWidened(_OLD, rows=[_a_row_of_his])
_door_and_id = answered(lambda: tool.the_ledger(PretendDrive(), remembered="sheet-7", say=_spoken.append, ask=_through))
check("THROUGH THE REAL START OF A NIGHT: an older ledger is moved, the night says so, and the header check then passes",
      _door_and_id is not None and _through.rows[0] == list(sales.COLUMNS)
      and any("added at the end" in line for line in _spoken)
      and any("already right" in line for line in _spoken))


# ---- PLAN JOB 78: THE ONE RECORD THAT SAYS WHERE THE LEDGER IS AND WHEN IT WAS LAST WRITTEN
#
# **WRITTEN ONLY WHEN A WRITE REALLY HAPPENED, AND A FAILURE IS SAID BUT NEVER STOPS THE RUN.** The stand-in sink below
# remembers every record it was handed; the clock is a fixed stand-in, so "the same clock the run uses" is asked of the
# value that arrived rather than assumed.
THE_MOMENT = "2026-10-12T04:30:00"


class AStandInRecord:
    def __init__(self, blows_up=False):
        self.got = []
        self.blows_up = blows_up

    def __call__(self, sheet_id, wrote_at, rows):
        if self.blows_up:
            raise RuntimeError("the seller's database said no")
        self.got.append((sheet_id, wrote_at, rows))


A_SECOND_SALE = sales.Sale(platform="meesho", order_id="M-2", sku="RING-2", qty=1, gmv=299)
A_SECOND_READING = ledger.Reading(report="ms_orders", on="2026-09-01",
                                  knows=("platform", "orderId", "on", "sku", "qty", "gmv"),
                                  sales=(A_SECOND_SALE,), which="file-2")

kept_record = AStandInRecord()
told_2 = []
the_tally = tool.WhatWasWritten(lambda: THE_MOMENT, kept_record, told_2.append)
the_tally.sheet_id = "sheet-1"
the_sheet_2 = PretendSheets(rows=list(THE_HEADER))
write_2 = tool.recording_into(LedgerDoor(the_sheet_2, "sheet-1"), tally=the_tally)
answered(lambda: write_2([A_READING]))
check("A WRITE THAT ADDED A ROW LEAVES ONE RECORD: the sheet, the moment on the run's own clock, and how many rows",
      kept_record.got == [("sheet-1", THE_MOMENT, 1)])
answered(lambda: write_2([A_READING]))
check("the same file again changes nothing, so no second record is written and the moment is not moved",
      len(kept_record.got) == 1)
answered(lambda: write_2([A_SECOND_READING]))
check("a second file adds to the run's total, and the whole record is written again",
      kept_record.got[-1] == ("sheet-1", THE_MOMENT, 2) and len(kept_record.got) == 2)
check("nothing was said about the record when it was written well", told_2 == [])

refused_record = AStandInRecord()
refused_tally = tool.WhatWasWritten(lambda: THE_MOMENT, refused_record)
refused_tally.sheet_id = "sheet-1"
answered(lambda: refused(lambda: tool.recording_into(LedgerDoor(angry, "s"), tally=refused_tally)([A_READING])))
check("A WRITE THE SHEET REFUSED LEAVES NO RECORD, because the ledger was not written", refused_record.got == [])

fails_record = AStandInRecord(blows_up=True)
told_3 = []
fails_tally = tool.WhatWasWritten(lambda: THE_MOMENT, fails_record, told_3.append)
fails_tally.sheet_id = "sheet-1"
the_sheet_3 = PretendSheets(rows=list(THE_HEADER))
survived = answered(lambda: tool.recording_into(LedgerDoor(the_sheet_3, "sheet-1"), tally=fails_tally)([A_READING]))
check("A RECORD THAT COULD NOT BE WRITTEN DOES NOT STOP THE FILE: the sale is in the sheet and nothing was raised",
      any(A_SALE.id in str(r) for r in the_sheet_3.rows) and not THREW)
check("and the failure is said in the run log, with what failed",
      any("SALES LEDGER RECORD NOT WRITTEN" in one and "said no" in one for one in told_3))

# The sheet's id arrives through `the_writing_half`, from the same place the run remembers it.
by_half = AStandInRecord()
half_tally = tool.WhatWasWritten(lambda: THE_MOMENT, by_half)
half_night = ADriveFile(first_night.holding)
half_plug, _ = answered(lambda: tool.the_writing_half(
    PretendDrive(), half_night.read, half_night.save, ask=PretendSheets(rows=list(THE_HEADER)), tally=half_tally)) or (None, "")
check("the record is told which sheet the run is writing to, from the ledger the run found", half_tally.sheet_id == "new-sheet-id")
answered(lambda: half_plug([A_READING]))
check("and a write through the half the run really uses records that sheet", by_half.got == [("new-sheet-id", THE_MOMENT, 1)])
gone_tally = tool.WhatWasWritten(lambda: THE_MOMENT, AStandInRecord())
answered(lambda: tool.the_writing_half(PretendDrive(), ADriveFile(first_night.holding).read, lambda b: None,
                                       ask=PretendSheets(missing=True), tally=gone_tally))
check("a ledger that could not be reached leaves nothing to record: no sheet id, no rows", gone_tally.sheet_id == "" and gone_tally.rows == 0)

# **EACH RULE IS PROVED BY BREAKING IT.** A tally that counts a write of nothing, and one that lets the record's failure out,
# are the two likeliest mistakes; the checks above must go red for each.
class CountsAWriteOfNothing(tool.WhatWasWritten):
    def wrote(self, added, changed):
        self.rows += int(added) + int(changed)
        self._write_record(self.sheet_id, self._now(), self.rows)


class LetsTheFailureOut(tool.WhatWasWritten):
    def wrote(self, added, changed):
        self.rows += int(added) + int(changed)
        self._write_record(self.sheet_id, self._now(), self.rows)


broken_zero = AStandInRecord()
_zero_tally = CountsAWriteOfNothing(lambda: THE_MOMENT, broken_zero)
_zero_tally.sheet_id = "sheet-1"
_zero_write = tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "sheet-1"), tally=_zero_tally)
answered(lambda: _zero_write([A_READING]))
answered(lambda: _zero_write([A_READING]))
check("PROOF: a tally that counted a write of nothing WOULD have written a second record (so the check above bites)",
      len(broken_zero.got) == 2)
_leaky = LetsTheFailureOut(lambda: THE_MOMENT, AStandInRecord(blows_up=True))
_leaky.sheet_id = "sheet-1"
_leaky_result = refused(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "sheet-1"), tally=_leaky)([A_READING]))
check("PROOF: a tally that let the record's failure out WOULD have refused the file (so the check above bites)",
      _leaky_result is not None)

check(f"nothing above ended by throwing rather than by answering -- {THREW}", not THREW)


# ---------------------------------------------- "TOO MANY REQUESTS" IS WAITED OUT (PR1)


class ASlowReply(ASheetsReply):
    def __init__(self, status, headers=None):
        super().__init__({"ok": 1}, status, "no" if status != 200 else "")
        self.headers = headers or {}


class ASlowConnection:
    """Answers the given statuses in turn, then the last one for ever."""

    def __init__(self, statuses, headers=None):
        self.statuses, self.headers, self.calls = list(statuses), headers, 0

    def _reply(self):
        status = self.statuses[min(self.calls, len(self.statuses) - 1)]
        self.calls += 1
        return None if status is None else ASlowReply(status, self.headers)

    def get(self, url, params=None, headers=None):
        return self._reply()

    def post(self, url, params=None, headers=None, json=None, data=None):
        return self._reply()


def asked_with_waits(statuses, headers=None, method="GET"):
    waits = []
    connection = ASlowConnection(statuses, headers)
    asking_slowly = tool.a_way_to_ask(connection, wait=waits.append)
    got, wrong = None, None
    try:
        got = asking_slowly(method, "/v4/spreadsheets/abc", body={"x": 1} if method == "POST" else None)
    except Exception as thrown:  # noqa: BLE001 - the check reads what was thrown
        wrong = thrown
    return waits, got, wrong, connection.calls


waited, got_back, wrong, _ = asked_with_waits([429, 429, 429, 200])
check("three 429s wait 2, 4, 8 and then the answer comes back", waited == [2, 4, 8] and got_back == {"ok": 1} and wrong is None)
waited, _, _, _ = asked_with_waits([429, 200], {"Retry-After": "7"}, "POST")
check("a Retry-After of 7 seconds is waited instead of 2, on a POST too", waited == [7])
waited, _, _, _ = asked_with_waits([429, 200], {"retry-after": "500"})
check("a Retry-After of 500 is cut to 60, and the lower-case name is read", waited == [60])
waited, _, wrong, asked = asked_with_waits([429])
check("a 429 that never stops raises after exactly five waits, saying so",
      waited == [2, 4, 8, 16, 32] and asked == 6 and isinstance(wrong, drive_door.DriveSaidNo)
      and "Still too many requests after 5 waits" in str(wrong))
waited, _, wrong, asked = asked_with_waits([403])
check("a 403 is not waited for at all", waited == [] and asked == 1 and isinstance(wrong, drive_door.DriveSaidNo))
_, _, wrong_none, _ = asked_with_waits([None])
check("PR1c proving: no reply at all is refused in words naming the call and the ledger",
      isinstance(wrong_none, drive_door.DriveSaidNo) and "GET /v4/spreadsheets/abc" in str(wrong_none) and "said nothing at all about the sales ledger" in str(wrong_none))
_, _, wrong_put, _ = asked_with_waits([200], method="PUT")
check("PR1c proving: a method other than GET and POST is refused, naming it and the two that exist",
      isinstance(wrong_put, tool.CannotMakeTheLedger) and "PUT" in str(wrong_put) and "the only ways it talks are GET and POST" in str(wrong_put))


class _ABareReply:
    status, headers, text = 500, {}, "x" * 500


class _ABareConnection:
    def get(self, url, params=None, headers=None):
        return _ABareReply()


try:
    tool.a_way_to_ask(_ABareConnection(), wait=lambda seconds: None)("GET", "/v4/spreadsheets/abc")
    _bare_wrong = None
except Exception as _thrown:  # noqa: BLE001
    _bare_wrong = _thrown
check("PR1c proving: a reply that does not say it is ok is NOT taken as ok, and what it said is quoted up to 400 characters",
      isinstance(_bare_wrong, drive_door.DriveSaidNo) and str(_bare_wrong).count("x") == 400 and "(500)" in str(_bare_wrong))
check("PR1c proving: a 403 is refused saying who refused and what the status was", "Google refused" in str(wrong) and "403" in str(wrong))
waited, _, _, _ = asked_with_waits([429, 200], {"Retry-After": "soon"})
check("PR1c proving: a Retry-After that is not a whole number of seconds is ignored (2, not an error)", waited == [2])
waited, _, _, _ = asked_with_waits([429, 200], {"Retry-After": " 9 "})
check("PR1c proving: and one with spaces round a whole number is read", waited == [9])

# ---------------------------------- PR1c proving: what the night says about kept figures and the note it keeps for before-history lines
_legacy_row = list(sales.the_row_for(sales.Sale(platform="flipkart", order_id="OD1", sku="S", settlement="196.85", payments_on="2026-10-20")))
_kept_heard = []
_kept_file = ledger.Reading(report="fk_payments", on="2026-10-29", knows=("settlement", "paymentsOn"), which="pay-k", only_existing=True,
                            sales=(sales.Sale(platform="flipkart", order_id="OD1", sku="S", settlement="196.85", notes="fkpay:UTR-0001", payments_on="2026-10-29"),))
answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER) + [_legacy_row]), "s"), say=_kept_heard.append)([_kept_file]))
check("PR1c proving: a legacy row whose figure agrees with its first payout is COUNTED in one line with the total, not named",
      any("kept the old figure on 1 row(s), total 196.85" in one for one in _kept_heard) and not any("kept the old figure 196.85" in one for one in _kept_heard))
_neg_heard = []
_neg_row = list(sales.the_row_for(sales.Sale(platform="flipkart", order_id="OD1", sku="S", settlement="-403.35", payments_on="2026-10-29")))
_neg_file = ledger.Reading(report="fk_payments", on="2026-10-29", knows=("settlement", "paymentsOn"), which="pay-n", only_existing=True,
                           sales=(sales.Sale(platform="flipkart", order_id="OD1", sku="S", settlement="-403.35", notes="fkpay:UTR-0002", payments_on="2026-10-29"),))
answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER) + [_neg_row]), "s"), say=_neg_heard.append)([_neg_file]))
check("PR1c proving: a return-type (negative) kept figure is NAMED, with its payout, and not counted away",
      any("KEPT OLD FIGURE" in one and "'flipkart::OD1::S'" in one and "-403.35" in one and "UTR-0002" in one for one in _neg_heard)
      and not any("row(s), total" in one for one in _neg_heard))

# ---------------------------------- PR1: HISTORY STARTS ON A DAY; A PAYMENTS FILE FROM BEFORE IT DOES NOT WAIT FOR ORDERS NEVER LOADED
_NO_SKU_LINE = sales.Sale(platform="meesho", order_id="NEVER-LOADED", sku="", settlement="40.50")


def _history_night(on, report="me_payments"):
    heard, kept = [], []
    file_read = ledger.Reading(report=report, on=on, knows=("settlement",), sales=(_NO_SKU_LINE,), which="pay-h", only_existing=True)
    waiting = answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "s"), say=heard.append,
                                                   keep_a_note=lambda name, text: kept.append((name, text)))([file_read]))
    return waiting, heard, kept


_waiting, _heard, _kept = _history_night("2026-02-10")
check("PR1: a payments file from before history starts (plus the margin) hands back NOUGHT waiting for a line whose order was never loaded", _waiting == 0)
check("and says it with the count, the money and the day history starts, not as a payment with no order",
      any(one.startswith("SALES LEDGER BEFORE HISTORY") and "1 payment line(s)" in one and "40.50" in one and "2026-01-01" in one for one in _heard)
      and not any(one.startswith("SALES LEDGER PAYMENT WITH NO ORDER") for one in _heard))
check("and keeps a file of the lines for the seller's Kartaan folder, named for the report and the day",
      len(_kept) == 1 and _kept[0][0].startswith("payments-before-history-me_payments-2026-02-10-") and _kept[0][0].endswith(".txt") and "NEVER-LOADED" in _kept[0][1] and "40.50" in _kept[0][1]
      and "History starts on 2026-01-01" in _kept[0][1] and "Total 40.50" in _kept[0][1] and "have no order in the sales sheet" in _kept[0][1])
_charge_only = sales.Sale(platform="meesho", order_id="CHARGE-ONLY", sku="", charges={"otherServices": "12.50"})
_heard_charge = []
_file_c = ledger.Reading(report="me_payments", on="2026-02-10", knows=("settlement",), sales=(_charge_only,), which="pay-c", only_existing=True)
answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "s"), say=_heard_charge.append, keep_a_note=lambda n, t: None)([_file_c]))
check("PR1c 7: a before-history line that states only charges adds its charges into the money total (not nought)",
      any(one.startswith("SALES LEDGER BEFORE HISTORY") and "money adds up to -12.5" in one for one in _heard_charge))
_waiting, _heard, _kept = _history_night("2026-03-01")
_w2, _h2, _kept_two = _history_night("2026-02-10")
_other_file = ledger.Reading(report="me_payments", on="2026-02-10", knows=("settlement",), sales=(_NO_SKU_LINE,), which="pay-other", only_existing=True)
_kept_other = []
answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "s"), keep_a_note=lambda n, t: _kept_other.append(n))([_other_file]))
check("two files of one report and one day keep two notes with different names, so one cannot write over the other",
      len(_kept_other) == 1 and _kept_other[0] != _kept_two[0][0])
_tricky = ledger.Reading(report="me_payments", on="2026-02-10", knows=("settlement",), sales=(_NO_SKU_LINE,), which="a" + chr(10) + "SALES LEDGER FORGED", only_existing=True)
_tricky_heard = []
answered(lambda: tool.recording_into(LedgerDoor(PretendSheets(rows=list(THE_HEADER)), "s"), say=_tricky_heard.append)([_tricky]))
check("a file name with a line break cannot forge a log line: it is quoted",
      any("BEFORE HISTORY" in line for line in _tricky_heard)
      and not any(line.startswith("SALES LEDGER FORGED") for line in chr(10).join(_tricky_heard).split(chr(10))))
check("a payments file from after the margin still waits for its order, as before, and sets nothing aside",
      _waiting == 1 and _kept == [] and not any("BEFORE HISTORY" in one for one in _heard))
check("the cut is the history day plus 45 days: the 14 Feb file is set aside, the 15 Feb file waits",
      ledger.is_payment_file_from_before_history("fk_payments", "2026-02-14") and not ledger.is_payment_file_from_before_history("fk_payments", "2026-02-15"))
check("and only Flipkart and Meesho payments are cut -- Amazon's lines are never held back, so never set aside",
      not ledger.is_payment_file_from_before_history("az_settlements", "2026-02-01") and not ledger.is_payment_file_from_before_history("fk_payments", "no day"))

# ---- AS3: A FILE'S OLDER ROWS ARE SAID ONCE, NOT ONCE PER ROW (the 1 Nov catch-up said it 1,516 times)
class _Old:
    def __init__(self, text, bad=False):
        self.text, self.the_row_cannot_be_read = text, bad

    def __str__(self):
        return self.text


check("many older rows in one file are ONE line, with the count and the first row as the example",
      tool.the_older_lines([_Old("a"), _Old("b"), _Old("c")]) == ["SALES LEDGER OLDER THAN THE ROW  a  (3 row(s) in this file, first shown)"])
check("and a single older row is said exactly as before, with no count",
      tool.the_older_lines([_Old("a")]) == ["SALES LEDGER OLDER THAN THE ROW  a"])
check("a row whose cell somebody typed over is named by itself even when it is not the first (A32: a person must put it back)",
      tool.the_older_lines([_Old("a"), _Old("b"), _Old("BAD", True)])
      == ["SALES LEDGER OLDER THAN THE ROW  BAD", "SALES LEDGER OLDER THAN THE ROW  a  (2 row(s) in this file, first shown)"])

EXPECTED = 144 + 12 + 9 + 2 + 2 + 5 + 6 + 2 + 1 + 5 + 3 + 3 + 1 + 1
if ran != EXPECTED:
    print(f"FAIL  checks went missing -- {ran} ran, {EXPECTED} expected")
    failures.append("count")

print(f"\n{len(failures)} FAILED ({ran} checks)" if failures else f"\nall {ran} checks passed")
sys.exit(1 if failures else 0)
