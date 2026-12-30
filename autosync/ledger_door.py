"""Writing the seller's sales ledger. The doing half of `ledger.py`.

**THE TRANSPORT IS HANDED IN**, exactly as it is for Drive, Amazon and Firestore,
so every line here is checked with no account, no sheet and no internet. Nothing
in this file opens a connection.

**EVERY CALL BELOW IS THE ONE KARTAAN ALREADY MAKES.** They are not worked out
here: they are read off the ERP's own `src/shared/data/sheet-store.js`, which has
been reviewed and whose faults have already been found and fixed. **One fact,
one shape, both halves** -- writing a second, different way of talking to Google
is the duplication D119 exists to prevent.

| What | The call |
|---|---|
| is this our sheet | `GET /v4/spreadsheets/{id}` with `fields=sheets.properties.title` |
| the whole ledger | `GET /v4/spreadsheets/{id}/values/{tab}!A:BB` |
| add rows | `POST .../values/{tab}!A:BB:append`, `valueInputOption=RAW`, `insertDataOption=INSERT_ROWS` |
| change rows | `POST .../values:batchUpdate`, `valueInputOption=RAW`, one range per cell the run changed (never the whole row) |

**IT NEEDS NO PERMISSION THE SELLER HAS NOT ALREADY GIVEN (D137).** Google's own
scope list marks `drive.file` as accepted by the Sheets API, Non-sensitive, and
Recommended; both scopes named for spreadsheets are Sensitive and neither is
asked for. **What that makes load-bearing: KARTAAN MUST HAVE CREATED THE SHEET.**
A spreadsheet the seller made by hand is not a file this app created, so
`drive.file` cannot reach it at all -- which is why a sheet that does not answer
is refused in words rather than retried.

---

**THREE THINGS THIS REFUSES TO DO:**

- **It never removes a row.** A sale that did not happen is a sale in a state
  that says so. A row taken out of a sheet moves every row under it, and every
  remembered row number becomes wrong -- including the ones in the plan it is
  holding.
- **It never writes to row 1.** That row is the column names, and a sale written
  over them makes every later read of the sheet refuse.
- **It never writes a plan it did not build the numbers for.** The row numbers in
  a plan describe the sheet as it was READ; if anything was appended in between,
  they are stale. The append is done LAST for exactly this reason -- appending
  first would move nothing, but reading and planning again would.
"""

from typing import Callable, Dict, List, Optional, Sequence, Tuple

from ledger import LedgerRefused, Plan
from sales import COLUMNS, ERP_OWNED_COLUMNS, NOT_FOR_PLATFORM_WORDS, THE_TAB, column_letter, the_whole_tab

# Where the Sheets API is. Written once so nothing can invent a near-miss.
API = "https://sheets.googleapis.com"

# What is asked for when the sheet is checked. **Only the tab names** -- asking
# for the whole spreadsheet would pull every cell back to answer one question.
JUST_THE_TAB_NAMES = "sheets.properties.title"


def _quote(text: str) -> str:
    """A range as it goes in a path. `orders!A:AB` -> `orders%21A%3AAB`."""
    out = []
    for ch in text:
        if ch.isalnum() or ch in "-._~":
            out.append(ch)
        else:
            out.append("".join(f"%{b:02X}" for b in ch.encode("utf-8")))
    return "".join(out)


def why_that_sheet_will_not_do(about) -> Optional[str]:
    """Why this is not the seller's sales ledger, or nothing at all.

    **THE SAME QUESTION THE ERP ASKS, and it is asked because of a live fault:**
    a stored sheet id once pointed at an unrelated empty spreadsheet, and every
    write failed with *"Unable to parse range"* -- a message about syntax, for a
    problem about identity.

    **AND THE ERP'S OWN VERSION OF THIS EXISTED, WAS CHECKED, AND WAS CALLED BY
    NOTHING** until an independent reviewer found it. It is called here, and a
    check proves it is called.
    """
    if not isinstance(about, dict):
        return (
            "Google said nothing about that spreadsheet, so nothing has been "
            "written to it."
        )
    tabs = []
    for one in about.get("sheets") or []:
        if isinstance(one, dict):
            tabs.append(str((one.get("properties") or {}).get("title") or "").strip())
    if THE_TAB not in tabs:
        return (
            f'That spreadsheet has no "{THE_TAB}" tab in it '
            f"(it has {', '.join(t for t in tabs if t) or 'none'}), so it is not "
            "this business's sales ledger and nothing has been written to it."
        )
    return None


# **THE OLD ROWS' "not for this platform" CELLS GO THIS MANY ROWS TO A WRITE (B5).** The first run after the change owes them to every row the
# seller has: one write that size could be refused or time out. Each part that lands stays, and the next run owes only the rest.
ROWS_A_FILL_WRITE = 500


class LedgerDoor:
    """The seller's sales ledger, as something a run can read and write.

    `ask` is handed in and is the only thing that touches Google. It is called
    as `ask(method, path, query=..., body=...)` and answers what Google said.
    """

    def __init__(self, ask: Callable, sheet_id: str):
        if not callable(ask):
            raise LedgerRefused("The sales ledger needs a way of asking Google.")
        if not str(sheet_id or "").strip():
            raise LedgerRefused(
                "The sales ledger needs the id of the seller's own sheet. "
                "Kartaan creates that sheet at set-up (D137); a pasted id is "
                "refused, because a file this app did not create cannot be "
                "reached with the permission the seller has given."
            )
        self._ask = ask
        self._sheet_id = str(sheet_id).strip()
        self._checked = False

    # ------------------------------------------------------------- reading

    def make_sure_it_is_ours(self) -> None:
        """Asked ONCE, before a single cell is read or written.

        It costs a request, and the answer cannot change without somebody editing
        the sheet -- at which point the column check catches it anyway.
        """
        if self._checked:
            return
        about = self._ask(
            "GET",
            f"/v4/spreadsheets/{self._sheet_id}",
            query={"fields": JUST_THE_TAB_NAMES},
        )
        wrong = why_that_sheet_will_not_do(about)
        if wrong:
            raise LedgerRefused(wrong)
        self._checked = True

    def everything(self) -> List[List[str]]:
        """The whole ledger, in ONE call, whatever it holds.

        **THAT IS THE WHOLE REASON SALES ARE IN A SHEET (D126)**: thirty thousand
        of them come back in one request, where thirty thousand documents would
        be thirty thousand reads.
        """
        self.make_sure_it_is_ours()
        said = self._ask(
            "GET",
            f"/v4/spreadsheets/{self._sheet_id}/values/{_quote(the_whole_tab())}",
        )
        values = (said or {}).get("values") if isinstance(said, dict) else None
        return [list(r) for r in (values or [])]

    # ------------------------------------------------------------- writing

    def write_the_header(self) -> None:
        """Put the column names on row 1 of an empty sheet.

        **ONLY EVER ON AN EMPTY SHEET.** Written over a sheet that already holds
        sales, this would replace the first sale with the column names.
        """
        self._ask(
            "POST",
            f"/v4/spreadsheets/{self._sheet_id}/values/{_quote(the_whole_tab())}:append",
            query={"valueInputOption": "RAW", "insertDataOption": "INSERT_ROWS"},
            body={"values": [list(COLUMNS)]},
        )

    def the_header_row(self) -> List[str]:
        """Row 1 as it stands, and only row 1.

        **ASKED FOR ON ITS OWN, NOT CUT OUT OF `everything()`**, because `everything()` asks for every column the ledger has TODAY, which
        on a ledger one column short is a range past the sheet's own edge.
        """
        self.make_sure_it_is_ours()
        said = self._ask(
            "GET",
            f"/v4/spreadsheets/{self._sheet_id}/values/{_quote(THE_TAB + '!1:1')}",
        )
        values = (said or {}).get("values") if isinstance(said, dict) else None
        return [str(c) for c in (values[0] if values else [])]

    def move_to_the_present_columns(self) -> None:
        """Widen the tab to the ledger's present width and write the present header over row 1. **Only ever called on a header already
        checked to be exactly the present one minus its trailing columns** (`ledger_sheet.move_an_older_ledger`), so the names it
        writes over are the same names.

        **TWO STEPS IN THIS ORDER, EACH SAFE TO DO AGAIN.** The tab is widened first (a cell cannot be written past the sheet's
        edge), then the header is written. A run that died between the two finds the sheet already wide and the header still short,
        and does only the second.
        """
        self.make_sure_it_is_ours()
        about = self._ask(
            "GET",
            f"/v4/spreadsheets/{self._sheet_id}",
            query={"fields": "sheets.properties(sheetId,title,gridProperties.columnCount)"},
        )
        mine = None
        for one in (about or {}).get("sheets") or []:
            props = (one or {}).get("properties") or {}
            if str(props.get("title") or "").strip() == THE_TAB:
                mine = props
        if mine is None or not isinstance(mine.get("sheetId"), int):
            raise LedgerRefused(
                f'Google did not say which tab is "{THE_TAB}", so the ledger was not widened and nothing was written to it.'
            )
        have = int(((mine.get("gridProperties") or {}).get("columnCount")) or 0)
        if have < len(COLUMNS):
            self._ask(
                "POST",
                f"/v4/spreadsheets/{self._sheet_id}:batchUpdate",
                body={"requests": [{"appendDimension": {
                    "sheetId": mine["sheetId"], "dimension": "COLUMNS", "length": len(COLUMNS) - have,
                }}]},
            )
        self._ask(
            "POST",
            f"/v4/spreadsheets/{self._sheet_id}/values:batchUpdate",
            body={
                "valueInputOption": "RAW",
                "data": [{"range": f"{THE_TAB}!A1:{column_letter(len(COLUMNS))}1", "values": [list(COLUMNS)]}],
            },
        )

    def carry_out(self, plan: Plan) -> Dict[str, int]:
        """Do what the plan says: change rows first, add rows last.

        **THE ORDER IS THE POINT.** A plan's row numbers describe the sheet as it
        was read. Appending first adds rows at the bottom, which moves nothing --
        but any later re-read would renumber, and a plan is not re-read. Changing
        first and appending last keeps every number in the plan true at the
        moment it is used.

        **NOTHING IS SENT WHEN THERE IS NOTHING TO SEND.** A run on a quiet day
        makes no write call at all, rather than a call that changes nothing.
        """
        if not isinstance(plan, Plan):
            raise LedgerRefused(
                f"The ledger is written from a plan, and this is a "
                f"{type(plan).__name__}."
            )
        self.make_sure_it_is_ours()

        for row, _ in plan.update:
            if row <= 1:
                raise LedgerRefused(
                    f"Something asked to write a sale over row {row}. Row 1 is the "
                    "column names, and writing a sale there makes every later "
                    "read of the sheet refuse."
                )
        # **ONLY THE CELLS THE RUN CHANGED ARE SENT (D462).** A row changed with no cells named is refused, and so is a cell that is the ERP's.
        said_cells = {row for row, those in plan.cells if those}
        for row, _ in plan.cells:
            if row not in {r for r, _ in plan.update}:
                raise LedgerRefused(f"Cells were named on row {row} which the plan does not change, so nothing was written.")
        for row, _ in plan.update:
            if row not in said_cells:
                raise LedgerRefused(
                    f"Row {row} was to be changed but the plan does not say which cells, and writing the whole row could put back what the ERP "
                    "wrote since it was read, so nothing was written."
                )
        # Row 1 needs no lock of its own here: a row with cells must be a changed row (above), and a changed row 1 is refused first.
        for row, those in plan.cells:
            for column, _ in those:
                if column not in COLUMNS or column in ERP_OWNED_COLUMNS:
                    raise LedgerRefused(f"The run may not write {column!r}: it is not a column of the run's, so nothing was written.")
        for cells in plan.append:
            if len(cells) != len(COLUMNS):
                raise LedgerRefused(
                    f"A row to be added has {len(cells)} cells where the ledger "
                    f"has {len(COLUMNS)} columns, so it would be written into the "
                    "wrong columns."
                )

        for row, those in plan.fills:
            if row <= 1 or any(c not in COLUMNS or c in ERP_OWNED_COLUMNS or cell != NOT_FOR_PLATFORM_WORDS for c, cell in those):
                raise LedgerRefused(f"Row {row} was to be marked as not for its platform with something else, so nothing was written.")

        changed = 0
        if plan.update:
            # **ONE CALL FOR EVERY CHANGED ROW, not one call each.** A settlement
            # landing for three hundred sales is one request, not three hundred.
            self._ask(
                "POST",
                f"/v4/spreadsheets/{self._sheet_id}/values:batchUpdate",
                body={
                    "valueInputOption": "RAW",
                    "data": [one for row, those in plan.cells for one in _ranges_of(row, those)],
                },
            )
            changed = len(plan.update)

        added = 0
        if plan.append:
            self._ask(
                "POST",
                f"/v4/spreadsheets/{self._sheet_id}/values/"
                f"{_quote(the_whole_tab())}:append",
                query={"valueInputOption": "RAW", "insertDataOption": "INSERT_ROWS"},
                body={"values": [list(cells) for cells in plan.append]},
            )
            added = len(plan.append)

        # **AFTER THE FILE'S OWN CHANGES, NEVER IN THE SAME WRITE (B5).** Appending moved no row, so these numbers still hold.
        for start in range(0, len(plan.fills), ROWS_A_FILL_WRITE):
            self._ask(
                "POST",
                f"/v4/spreadsheets/{self._sheet_id}/values:batchUpdate",
                body={
                    "valueInputOption": "RAW",
                    "data": [one for row, those in plan.fills[start:start + ROWS_A_FILL_WRITE] for one in _ranges_of(row, those)],
                },
            )

        return {"added": added, "changed": changed}


def _ranges_of(row: int, those) -> List[Dict]:
    """The ranges that change these cells of one row, adjacent columns joined into one range. Letters are worked out from `COLUMNS`, never typed."""
    at = [(COLUMNS.index(column), cell) for column, cell in those]
    out: List[Dict] = []
    run: List[Tuple[int, str]] = []
    for index, cell in at + [(None, None)]:
        if run and (index is None or index != run[-1][0] + 1):
            first, last = run[0][0], run[-1][0]
            where = f"{column_letter(first + 1)}{row}" + (f":{column_letter(last + 1)}{row}" if last != first else "")
            out.append({"range": f"{THE_TAB}!{where}", "values": [[c for _, c in run]]})
            run = []
        if index is not None:
            run.append((index, cell))
    return out
