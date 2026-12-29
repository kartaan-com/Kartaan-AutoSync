"""What to write into the seller's sales ledger, and what to leave alone.

**THIS IS WHERE D150 AND D152 LIVE.** It decides; `ledger_door.py` does. Nothing
here touches the network, so every rule below is checked with no Google, no
sheet and no internet.

**THE LEDGER EXISTS SO ONE ROW EXPLAINS ONE ORDER.** His words (D152): *"If
somebody only wants to understand about the orders they can use the Google
Sheet. They don't need to refer to the entire ERP."* Everything below is
answered against that.

---

**A ROW IS ONE LINE OF AN ORDER, NOT ONE ORDER (D152).** A sale is named
`platform::orderId::sku`, so an order of three SKUs is three rows. The reference
kept one row per ORDER, which smeared a return of one item across everything else
in that order. **Here the loss lands on the exact item that came back.**

---

**THE TWO RULES THAT DECIDE EVERY WRITE (D150):**

1. **EACH REPORT WRITES ONLY THE COLUMNS IT KNOWS ABOUT.** Orders knows the
   status; returns knows the return; payments knows the money. **They never
   write each other's columns.** The cost of getting this wrong is not
   hypothetical: a payments file landing three weeks after the sale would wipe a
   delivery date it knows nothing about, and nothing would say so.

2. **WHERE TWO REPORTS CLAIM THE SAME COLUMN, THE NEWEST FILE WINS -- and
   "newest" is the file's own DATA DATE**, the one `landing.py` puts in its name,
   **not when it was downloaded.** A payments file dated 28 August speaking about
   a 1 August order is a newer statement about that order, whenever it arrived.

3. **TWO FILES OF THE SAME DATE DISAGREEING: KEEP WHAT IS THERE AND REPORT IT.**
   Never a silent pick. A silent choice between two equally-current claims is a
   figure nobody can trace; a reported one is a question somebody can answer.

---

**RULE 3 NEEDS A MEMORY THAT OUTLIVES ONE CALL, AND FOR A WHILE IT DID NOT HAVE
ONE. That is the fault this file was repaired for.**

The rule is decided in `decided_on`: which file last claimed each column of each
sale, and on what day. Written as state inside `plan`, it started empty on every
call -- and **the job calls `plan` once per file**, because a sale lands one file
at a time and that is what makes marking a file read safe. So `before` was always
`None`, the tie could never be seen, and the two files that make a tie were never
in one call to be compared. **The seller's figure was decided silently by which
Drive id happened to sort higher, and no disagreement was ever reported.**
Measured through the real chain, not reasoned about.

**So the memory is now the RUN'S, not the call's.** `plan` takes
`WhatTheNightHasDecided` and writes into it; whoever runs the night makes ONE and
hands the same one to every file. **The handover did not change** -- one file at
a time, still -- and the rule now sees both halves of a tie because what the
first file decided is still there when the second arrives.

---

**THE LIMIT OF RULE 2, STATED RATHER THAN GLOSSED -- and it needs four columns
that do not exist.**

Recency is enforced **within one run**, exactly: the readings are sorted by data
date and applied oldest first, and what the run has already decided is carried
from file to file, so the newest genuinely wins whatever order the files were
fetched in.

**Across runs it cannot be.** The ledger's 54 columns hold no record of WHICH
FILE last wrote each value, so a run tomorrow cannot tell whether what is in a
cell came from a file older or newer than the one it is holding. Today that is
almost always harmless -- a new file is newer than what came before it, by
construction. **It is NOT harmless for a by-hand backfill (D110)**, where a
deliberately old file is fetched after newer ones have already written.

**Nothing here pretends otherwise.** A backfill's readings are applied like any
other, and the one thing that would fix it is D157's four date-marker columns --
`WHICH_FILE_LAST_WROTE` below. Until they exist, **writing to the seller's sheet
is refused rather than done badly**: see `what_the_sheet_cannot_yet_say`.

---

**NOTHING IS EVER REMOVED FROM THE LEDGER**, matching the ERP's own rule: a sale
that did not happen is a sale in a state that says so, and a row taken out of a
sheet moves every row under it, so every remembered row number becomes wrong.
"""

import re
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Sequence, Tuple

# **THE ONE READER OF 'IS THIS A DAY' IN THIS PACKAGE.** A second way of
# deciding it here would be a second answer waiting to disagree, and what it
# decides is whether an older file may put its figure over a newer one.
from orders import CAME_BACK, CANCELLED, DELIVERED, NOT_UNDERSTOOD_YET, the_day_in
from payments import PAYOUT_KEY, a_decimal, as_text, is_payout_key, shared_by_value, two_sales_of_one_row
from sales import CHARGE_COLUMNS, COLUMNS, ERP_OWNED_COLUMNS, FROM_FIELD, Paid, Sale, a_cell, name_for, the_row_for
from table import CannotRead

# The first row of the sheet is the column names, so a sale is on row 2 or later.
THE_HEADER_IS_ROW = 1

# Payments reports whose lines wait for their order (A81).
PAYMENTS_THAT_WAIT_FOR_THEIR_ORDERS = ("fk_payments", "me_payments")

# **HISTORY STARTS ON THIS DAY, THE SAME FOR EVERY SELLER AND NOTHING FOR ANYONE TO SET (PR1, D842).** No order before it was ever loaded, so a
# payment line for one has no order to wait for. A payments file carries no order date, so the cut is made on the FILE's day: a file dated
# before this day PLUS the margin may hold lines for orders from before it (a payout comes up to 45 days after the order), and its lines
# with no order are set aside and said, not waited for for ever. A later file's lines are waited for as before.
HISTORY_STARTS_ON = date(2026, 1, 1)
HISTORY_MARGIN_DAYS = 45


def is_payment_file_from_before_history(report: str, on: str) -> bool:
    """Is this payments file one whose unmatched lines could belong to orders from before history started?"""
    said = the_day_in(str(on or ""))
    return (report in PAYMENTS_THAT_WAIT_FOR_THEIR_ORDERS and said is not None
            and date.fromisoformat(said) < HISTORY_STARTS_ON + timedelta(days=HISTORY_MARGIN_DAYS))

# **D157'S FOUR DATE-MARKER COLUMNS, NAMED HERE SO THAT THEIR ABSENCE CAN BE
# CHECKED RATHER THAN REMEMBERED.**
#
# Each one holds the data date of the newest file OF THAT KIND that has touched
# the row. With them, a run tomorrow can tell whether the file in its hand is
# older than what is already in the cell, and rule 2 holds across nights as well
# as within one. Without them it cannot, and a late file dated the 4th quietly
# puts its figure over a correction the 5th made -- **in the money, with nothing
# anywhere saying so.**
#
# **THE NAMES ARE THE ERP'S TO SET, AND THESE ARE THE NAMES THIS LOOKS FOR.**
# `sales.COLUMNS` is pinned to the ERP's committed column list, so the day the
# ERP adds these four, this side follows and the refusal below goes away by
# itself. If the ERP lands them under different names, this keeps refusing and
# says exactly what it was looking for -- which is the loud answer, and the one
# to want.
# **IN THE ERP'S OWN ORDER, WHICH IS THE ORDER THE COLUMNS ARE IN.** Nothing
# here reads them by position -- the refusal below asks only whether each name
# is PRESENT -- so this tuple could be in any order and still be correct.
# **IT IS IN THIS ONE BECAUSE IT IS PRINTED TO A PERSON.** `ledger_sheet` joins
# it straight into the nightly alarm that tells somebody which columns to add,
# and that sentence is copied. It said `paymentsOn` before `returnsOn` until
# 2026-09-06, and that order had already been copied out of this repository into
# an instruction once (A26R5 found it still being printed). A sheet is read by
# column POSITION: swapped, every returns date lands in the payments column.
# Read off `Kartaan-ERP` `fc82dc7:src/shared/data/sheet-store.js:219-222`.
WHICH_FILE_LAST_WROTE = ("ordersOn", "returnsOn", "paymentsOn", "claimsOn")


def what_the_sheet_cannot_yet_say(columns: Sequence[str] = COLUMNS) -> Tuple[str, ...]:
    """Which of D157's four date markers the ledger still has no column for.

    **EMPTY MEANS THE SHEET CAN BE WRITTEN TO SAFELY**, and that is the whole
    reason this is a function and not a sentence in a report: a sentence has to
    be remembered, and this is asked every night by the thing it stops.
    """
    return tuple(one for one in WHICH_FILE_LAST_WROTE if one not in tuple(columns))


class WhatTheNightHasDecided:
    """Which file last claimed each column of each sale, for THIS run.

    **IT BELONGS TO THE RUN, NOT TO ONE CALL, AND THAT IS THE WHOLE POINT.**
    Kept inside `plan`, it began empty every time -- and the job calls `plan` once
    per file, because a sale lands one file at a time and that is what makes
    marking a file read safe. Two files of one report and one date therefore never
    met, rule 3 never fired, and which figure the seller ended up with was decided
    by which Drive id happened to sort higher. **Nothing said a word about it.**

    So the caller makes ONE of these for the night and hands the same one to every
    file. The handover is unchanged; the memory is what crosses it.
    """

    def __init__(self):
        self._by: Dict[Tuple[str, str], Tuple[str, str]] = {}

    def what_decided(self, name: str, column: str) -> Optional[Tuple[str, str]]:
        """The day and the file that last claimed this column, or None."""
        return self._by.get((name, column))

    def now_decided(self, name: str, column: str, on: str, statement: str) -> None:
        self._by[(name, column)] = (on, statement)

    def __len__(self) -> int:
        return len(self._by)


class LedgerRefused(CannotRead):
    """The ledger will not be written to, and here is why.

    **THE SAME KIND AS A FILE THAT CANNOT BE READ**, so whatever is running the
    night catches one thing rather than two.
    """


@dataclass(frozen=True)
class Unreadable:
    """A row already in the sheet that cannot be understood.

    **`name` IS CARRIED RATHER THAN PARSED BACK OUT OF `why`.** The first version
    of this dug the sale's name out of the sentence with `why.split()[1]` and got
    the word "sale" -- so the rule that stops a doubled name being written to
    silently did nothing. Reading a fact back out of a message meant for a person
    is the shape this project keeps paying for.
    """

    row: int
    why: str
    name: str = ""


@dataclass(frozen=True)
class Disagreement:
    """Two equally-current statements about one column, neither picked.

    **KEPT AND REPORTED, NEVER RESOLVED (D150).** What is in the sheet stays.

    **AND BOTH FILES ARE NAMED, because the whole worth of reporting a tie is
    that somebody can go and answer it.** The two sides of a tie are the same
    report of the same day -- that is what makes it a tie -- so saying only
    `me_orders of 2026-09-05` says it twice and points at neither. `kept_from`
    and `also_from` are Drive's own ids, which is what a person opens.
    """

    name: str
    column: str
    kept: str
    also_said: str
    from_report: str
    on: str
    # Which file wrote what is standing, and which file disagrees with it. Left
    # empty by a caller that does not know, and then simply not said.
    kept_from: str = ""
    also_from: str = ""

    def __str__(self) -> str:
        said = (
            f"{self.name}: {self.column} says {self.kept!r} and {self.from_report} "
            f"of {self.on} says {self.also_said!r}. Both are as current as each "
            "other, so nothing was changed."
        )
        if self.kept_from and self.also_from:
            said += (
                f" The two files are {self.kept_from} (which is the one standing) "
                f"and {self.also_from}."
            )
        return said


@dataclass(frozen=True)
class Reading:
    """What one file said, and what it is entitled to say it about.

    `knows` is the ledger columns this report may write -- **rule 1, made
    impossible to forget rather than remembered.** A report cannot touch a column
    it does not name here, however much a sale carries.

    `on` is the FILE'S OWN DATA DATE, not when it was fetched.
    """

    report: str
    on: str
    knows: Tuple[str, ...]
    sales: Tuple[Sale, ...]
    # **WHICH FILE THIS CAME FROM, and it is not decoration.**
    #
    # Two files of the SAME report and the SAME data date are two separate
    # statements -- a day fetched again lands as a new file under the same name
    # (D110), and `whats_new` correctly calls it new. Told apart only by report
    # and date they looked like ONE statement, so the second silently overwrote
    # the first and D150's rule 3 never fired. Which of them won depended on the
    # order they happened to be handed over in: the exact thing rule 2 exists to
    # stop. Found by reviewing this file against D150.
    #
    # `whats_new.InTheFolder.which` is what goes here. Left empty, the report's
    # name stands in and two files of one report and one date are indistinguishable
    # again -- so the caller that has it should pass it.
    #
    # **AND CARRYING IT IS ONLY HALF THE RULE.** It tells two files apart; it does
    # not put them in front of each other. The job hands one file per call to
    # `plan`, so the other half is `so_far` -- the run's own memory of what has
    # been decided, which is what makes a tie visible at all.
    which: str = ""

    # **A PAYMENTS FILE PUTS ITS MONEY ON THE ROW OF ITS OWN ORDER AND SKU (job 36), AND CREATES THAT ROW WHEN THE LEDGER KNOWS
    # NOTHING OF THE ORDER (D449, A87):** platform, order, SKU and the money, no quantity, price or date until the orders file lands.
    # A line with no SKU to key a row by is kept out of the sheet and SAID
    # (`Plan.unmatched`) -- never dropped, never put on another item's row.
    only_existing: bool = False
    # **A READING THAT CORRECTS WHAT AN EARLIER READING OF THE SAME DAY GOT WRONG (A81).** Set only on the one night every file is read
    # again because the reading rules changed. Rule 3 keeps what is there when two statements of ONE day disagree -- right for two
    # files fetched by hand (D110), wrong for the same file read by a better reader, which would leave the three Amazon rows dated a
    # day early exactly as they were. On such a night a tie with what the SHEET holds is resolved by this reading; a tie with a file
    # read EARLIER THE SAME NIGHT is still a disagreement, and a NEWER file's figure is still never undone (`older_than_the_row`).
    corrects: bool = False
    # **WHAT THE FILE CARRIED THAT IS NOT ABOUT AN ORDER**, one sentence per kind, for the run to say (a payout, a service fee, a
    # line the platform has not released). Carried here because only the reader knows what it set aside.
    set_aside: Tuple[str, ...] = ()
    # **WHAT A FLIPKART FILE STATES BESIDE THE MONEY (R1313 B1, B4).** `paid` is from a payments file, one per item of an order; `prices` and `rates` are
    # the listing file's selling price (for a sale no payment has priced yet) and tax code (D2228) of each SKU.
    paid: Tuple[Paid, ...] = ()
    prices: Dict[str, str] = field(default_factory=dict)
    rates: Dict[str, str] = field(default_factory=dict)

    @property
    def one_statement(self) -> str:
        """What counts as ONE statement for rule 3: this file, not this report."""
        return self.which or self.report

    def __post_init__(self):
        if not self.report.strip():
            raise LedgerRefused("A reading has to say which report it came from.")
        if not self.on.strip():
            raise LedgerRefused(
                f"The reading from {self.report} does not say what day its file is "
                "for. Without that, which of two statements is newer cannot be "
                "decided, and the newest is supposed to win."
            )
        unknown = [c for c in self.knows if c not in COLUMNS]
        if unknown:
            raise LedgerRefused(
                f"{self.report} says it knows about "
                + ", ".join(repr(c) for c in sorted(unknown))
                + ", which is not a column of the ledger. It has: "
                + ", ".join(COLUMNS)
                + "."
            )
        if not self.knows:
            raise LedgerRefused(
                f"{self.report} names no columns it can write, so reading it would "
                "change nothing. That is a mistake, not a quiet no-op."
            )
        # **A DATE MARKER DECLARED AND NOT CARRIED IS REFUSED (D157).**
        #
        # **THIS IS THE FAULT THE FOUR COLUMNS THEMSELVES ALREADY WALKED INTO
        # ONCE.** They landed in the ERP's column list on 2026-09-06; every
        # refusal built on their NAMES lifted itself the same day; and nothing
        # anywhere put a date in one. So a declaration that nothing fills reads,
        # downstream and to any reviewer, exactly like the marker being handled
        # -- and every row written still could not say which day's file produced
        # it. **Naming a marker is now a promise this refuses to let be empty.**
        #
        # **ONE SALE IS ENOUGH TO REFUSE THE WHOLE READING.** A file of sixty
        # rows where one carries no marker leaves one row in the sheet that
        # nothing can later tell was written by an older file, sitting invisibly
        # among the fifty-nine that are right.
        #
        # **REFUSED HERE, WHERE THE READING IS BUILT, SO THE FILE IS NEVER
        # MARKED AS READ.** `read_what_is_new` catches this like any other file
        # it cannot read: it names the file, leaves it in the folder and opens it
        # again tomorrow. Nothing is lost.
        for marker in WHICH_FILE_LAST_WROTE:
            if marker not in self.knows:
                continue
            field = FROM_FIELD[marker]
            for one in self.sales or ():
                if a_cell(getattr(one, field, None)).strip() == "":
                    raise LedgerRefused(
                        f"{self.report} says it writes {marker!r}, and the sale "
                        f"{one.id} carries nothing in it. A row that cannot say "
                        "which day's file produced it is a row a file arriving "
                        "late puts its older figure over, in the money, with "
                        "nothing anywhere saying so -- which is the whole reason "
                        f"{marker!r} exists. Nothing in this file was read."
                    )


@dataclass(frozen=True)
class OlderThanTheRow:
    """A file older than the one that last wrote this sale. Left alone, and said.

    **THIS IS WHAT D157'S FOUR COLUMNS WERE ASKED FOR, and until they were filled
    it could not exist.** Rule 2 says the newest file wins. Within one run that
    was enforced by sorting; across two nights the sheet held no record of WHICH
    day's file had written a cell, so a file for the 4th arriving after the 5th's
    correction was already in the sheet put its older figure straight back over
    it -- **in the money, with nothing anywhere saying so.**

    **IT IS REPORTED, NOT SWALLOWED.** A by-hand backfill (D110) is a deliberately
    old file fetched on purpose, and a night that quietly ignored it would look
    exactly like a night that applied it.
    """

    name: str
    report: str
    on: str
    marker: str
    the_row_says: str
    from_file: str = ""
    # **WHICH OF THE TWO REASONS IT WAS, and they are not the same event (A32).**
    #
    # One is rule 2 working: the row really was written by a newer file, nothing
    # is wrong, and there is nothing for anybody to do. The other is that the
    # cell holding the marker is not a date at all -- somebody typed over it --
    # so it was treated as newer because that is the safe direction, and **the
    # only way out is a person putting the cell back.**
    #
    # Said with one sentence between them in the run log, those two read as the
    # same line, and the one that needs a person looks like the one that does
    # not. Golden Rule 29.
    the_row_cannot_be_read: bool = False

    def __str__(self) -> str:
        if self.marker == "orderItemId":
            said = (
                f"{self.name}: the orderItemId cell of this order's first row holds {self.the_row_says!r}, which is not an order item number, "
                "so nothing was written: this item might be the one that row already shows. SOMEBODY HAS TO CLEAR THAT CELL; the next "
                "newer orders file then fills it."
            )
        elif self.the_row_cannot_be_read:
            said = (
                f"{self.name}: the {self.marker} cell of this row holds "
                f"{self.the_row_says!r}, which is not a date. It decides whether an "
                "older file may put its figure back over a newer one, so it has "
                "been treated as newer and nothing was written. SOMEBODY HAS TO "
                "PUT THAT CELL BACK TO A DATE -- until they do, this row cannot "
                f"be written to. {self.report} is for {self.on}, and this file has "
                "NOT been written down as read, so it is opened again the night "
                "after the cell is corrected."
            )
        else:
            said = (
                f"{self.name}: {self.report} is for {self.on}, and this row was last "
                f"written by a {self.marker} file of {self.the_row_says}. The older "
                "file has not been applied, because the newer statement is the one "
                "that stands. Nothing is wrong and there is nothing to do."
            )
        if self.from_file:
            said += f" The older file is {self.from_file}."
        return said


@dataclass(frozen=True)
class Unmatched:
    """A payment line for an order the ledger has no row for -- or no one row for. Said, never written, never lost (job 36)."""

    name: str
    why: str
    from_report: str
    on: str
    from_file: str = ""
    amount: str = ""

    def __str__(self) -> str:
        # The name comes out of a platform's file, so it is said with its control characters shown, not acted on.
        said = f"{self.name!r}: {self.why} ({self.from_report} of {self.on}"
        return said + (f", file {self.from_file})" if self.from_file else ")")


@dataclass(frozen=True)
class SharedCharge:
    """A charge Amazon took with no SKU, shared across its order's rows by each row's sale value (D563). Said, one line each."""

    order_id: str
    amount: str
    rows: Tuple[str, ...]
    from_report: str
    on: str

    def __str__(self) -> str:
        return (f"{self.order_id!r}: {self.amount} shared over {len(self.rows)} rows by sale value "
                f"({self.from_report} of {self.on}); split may change when more items land")


@dataclass(frozen=True)
class Restated:
    """A newer payments file put a different settlement over one an earlier file had written. Said, so it can be looked at (job 36).

    **THE NEWEST STATEMENT STILL WINS (D150 rule 2) -- BUT A FILE MAY STATE ONLY PART OF AN ORDER'S MONEY** (a refund line in a
    later settlement, a deferred line released later), and then the figure it puts over the earlier one is that part, not the
    whole. Nothing here can tell which, so the replacement is named: whoever reads the log can open both files.
    """

    name: str
    was: str
    now: str
    from_report: str
    on: str
    from_file: str = ""

    def __str__(self) -> str:
        return (
            f"{self.name!r}: settlement was {self.was} and {self.from_report} of {self.on} says {self.now}"
            + (f" (file {self.from_file})" if self.from_file else "")
        )


@dataclass(frozen=True)
class KeptFigure:
    """A Flipkart row written before payouts were keyed held a figure, and the first payout file now read for it says the same thing.

    **NOTHING CHANGES, SO NOTHING WOULD HAVE BEEN SAID -- BUT THE ROW'S OLD FIGURE MAY HAVE COME FROM A PAYOUT WHOSE FILE IS NO LONGER IN THE
    FOLDER (PR1, A10).** Such an order's earlier payout cannot be added back, so the figure stays as it was and is named here with the payout
    that agreed with it, for whoever looks at the order to open both.
    """

    name: str
    figure: str
    payout: str
    from_report: str
    on: str
    from_file: str = ""

    def __str__(self) -> str:
        return (
            f"{self.name!r}: kept the old figure {self.figure} for payout {self.payout} "
            f"({self.from_report} of {self.on}" + (f", file {self.from_file})" if self.from_file else ")")
        )


def _worth_naming(one: "KeptFigure", now: Dict[str, Dict[str, str]]) -> bool:
    """Is a kept old figure one somebody should look at: a return-type sale (nought or less), or an order that ended the night with a later payout?"""
    figure = a_decimal(one.figure)
    later = len([k for k in (now.get(one.name, {}).get("notes", "") or "").split() if is_payout_key(k)]) > 1
    return figure is None or figure <= 0 or later


@dataclass(frozen=True)
class Plan:
    """What the door should do, and what nobody could decide."""

    append: Tuple[Tuple[str, ...], ...] = ()
    update: Tuple[Tuple[int, Tuple[str, ...]], ...] = ()
    # **WHAT IS WRITTEN OF AN UPDATED ROW: ONLY THE CELLS THE RUN CHANGED (D462).** `(row, ((column, cell), ...))`, in the sheet's column order, never `rev`. `update` is what the row will look like; this is what is sent. A row the ERP wrote to since the run read it keeps the ERP's cells.
    cells: Tuple[Tuple[int, Tuple[Tuple[str, str], ...]], ...] = ()
    disagreements: Tuple[Disagreement, ...] = ()
    unreadable: Tuple[Unreadable, ...] = ()
    touched: Tuple[str, ...] = ()
    # **WHAT AN OLDER FILE WAS NOT ALLOWED TO UNDO.** Never a count on its own.
    left_alone: Tuple[OlderThanTheRow, ...] = ()
    # **MONEY THAT HAS NO ORDER TO GO ON (job 36).** Never a count on its own: each line is named.
    unmatched: Tuple[Unmatched, ...] = ()
    # **A SETTLEMENT A NEWER PAYMENTS FILE CHANGED** (job 36). Never a count on its own: each is named.
    restated: Tuple[Restated, ...] = ()
    # **A FLIPKART ROW'S OLD FIGURE THAT A PAYOUT FILE AGREED WITH (PR1, A10).** Each is named, never a count on its own.
    kept: Tuple["KeptFigure", ...] = ()
    # **THE ORDINARY ONES, COUNTED NOT NAMED (PR1c finding 5):** a single-payout row re-read on the repair night is almost every Flipkart order. They are
    # said as one count and one total; `kept` names only a return-type row (a sale of nought or less) or one that ended the night with a later payout.
    kept_quietly: Tuple["KeptFigure", ...] = ()
    # **A CHARGE SHARED ACROSS AN ORDER'S ROWS (D563).** The ledger has no column to mark a share, so each is named here and in the night's lines.
    shared: Tuple[SharedCharge, ...] = ()
    # **MEESHO MONEY MOVED ONTO ITS SALE'S ROW, OR LEFT AND WHY (R1204).** One line each, never a count on its own.
    moves: Tuple[str, ...] = ()

    def says(self) -> str:
        """One line for the run log. **Every count, even the noughts.**"""
        return (
            f"{len(self.append)} sales added, {len(self.update)} updated, "
            f"{len(self.disagreements)} disagreements reported, "
            f"{len(self.left_alone)} left alone as older than the row, "
            f"{len(self.unreadable)} rows in the sheet unreadable, "
            f"{len(self.unmatched)} payment lines with no order to go on, "
            f"{len(self.restated)} settlements restated by a newer payments file"
        )

    @property
    def changes_anything(self) -> bool:
        return bool(self.append or self.update)

    @property
    def somebody_has_to_put_a_cell_back(self) -> bool:
        """Was anything left alone because a marker cell is not a date? (A32)

        **THIS IS THE HALF OF `left_alone` THAT IS RECOVERABLE**, and it is only
        recoverable if the file is NOT written down as read -- otherwise the cell
        gets corrected and the file that was waiting on it is never opened again.
        `ledger_sheet.recording_into` reads this and refuses the file, which is
        the one path that leaves it unread.
        """
        return any(one.the_row_cannot_be_read for one in self.left_alone)


def what_the_sheet_holds(values: Sequence[Sequence[str]]):
    """The sheet's own rows, by the name each sale is written at.

    **THE HEADER IS CHECKED, AND A SHEET WHOSE COLUMNS HAVE MOVED IS REFUSED.**
    A sheet is a thing a person can open and drag a column about in -- the ERP
    already paid for this: *"A sheet whose columns somebody had dragged about
    read perfectly and wrote back scrambled."*

    **A ROW NOBODY CAN READ IS NAMED AND EVERY OTHER ROW IS STILL USED.** One
    hand-typed cell must not lose the ledger.
    """
    rows = [list(r) for r in (values or [])]
    if not rows:
        # An empty sheet is not a fault -- it is a first night. The door writes
        # the header before anything else.
        return {}, {}, ()

    header = [str(c).strip() for c in rows[0]]
    if tuple(header) != COLUMNS:
        missing = [c for c in COLUMNS if c not in header]
        extra = [c for c in header if c not in COLUMNS]
        raise LedgerRefused(
            "This sheet's columns are not the ledger's columns, so nothing has "
            "been written to it. "
            + (f"Missing: {', '.join(repr(c) for c in missing)}. " if missing else "")
            + (f"Not ours: {', '.join(repr(c) for c in extra)}. " if extra else "")
            + ("The order has changed. " if not missing and not extra else "")
            + "Put the first row back to exactly the ledger's columns, in order."
        )

    at = {name: n for n, name in enumerate(header)}
    held: Dict[str, Dict[str, str]] = {}
    row_of: Dict[str, int] = {}
    unreadable: List[Unreadable] = []

    for n, cells in enumerate(rows[1:], start=2):
        if not any(str(c).strip() for c in cells):
            continue
        said = {
            name: (str(cells[i]) if i < len(cells) else "")
            for name, i in at.items()
        }
        name = said.get("id", "").strip()
        if not name:
            unreadable.append(Unreadable(
                row=n,
                why="this row has no id, so there is no way to tell which sale it "
                    "is or to write to it again",
            ))
            continue
        if name in row_of:
            unreadable.append(Unreadable(
                row=n,
                name=name,
                why=f"the sale {name} is already on row {row_of[name]}. Two rows "
                    "for one sale cannot both be right, so neither is written to",
            ))
            continue
        held[name] = said
        row_of[name] = n

    # **A NAME ON TWO ROWS POISONS BOTH.** The first was kept above while the
    # second was reported; that would write to one of two rows a person can see,
    # which is the coin toss this project refuses. Neither is written to.
    doubled = {u.name for u in unreadable if u.name}
    for name in doubled:
        held.pop(name, None)
        row_of.pop(name, None)

    return held, row_of, tuple(unreadable)


def _the_money_of(sale: Sale) -> str:
    """The money an unmatched payment line holds: its settlement, or, for a line that states none, its charge columns added up (PR1c finding 7)."""
    if sale.settlement not in (None, ""):
        return str(sale.settlement)
    by_column = dict(zip(COLUMNS, the_row_for(sale)))
    charges = [a_decimal(str(by_column.get(c, ""))) for c in CHARGE_COLUMNS]
    charges = [c for c in charges if c is not None]
    # **A CHARGE IS STORED POSITIVE WHERE MONEY WAS TAKEN (payments._taken), so the line's money is the charges NEGATED (PR1c review).**
    return as_text(-sum(charges, Decimal(0))) if charges else ""


def _what_a_sale_says(sale: Sale, knows: Sequence[str]) -> Dict[str, str]:
    """The cells one sale is entitled to write, and no others.

    **RULE 1 ENFORCED HERE, ONCE.** Every column outside `knows` is left out
    entirely -- not blanked, not copied. A column this report knows nothing about
    cannot be touched by it however the sale was built.
    """
    row = the_row_for(sale)
    by_column = dict(zip(COLUMNS, row))
    return {c: by_column[c] for c in knows if c in by_column}


def which_markers(knows: Sequence[str]) -> Tuple[str, ...]:
    """The date markers this report writes. **Its own kind of file, and no other.**

    An orders report speaks for `ordersOn` and says nothing about when a
    settlement was last stated -- so it is compared against its own marker only.
    Compared against all four, a payments file would be held back by an orders
    file dated later, which is rule 1 broken from the other side.
    """
    return tuple(one for one in WHICH_FILE_LAST_WROTE if one in tuple(knows or ()))


def older_than_the_row(
    row: Dict[str, str], reading: "Reading",
) -> Optional[Tuple[str, str, bool]]:
    """Is this file older than the one that last wrote this row? Which marker, when, and why.

    **THE THIRD THING IT ANSWERS IS WHICH OF THE TWO REASONS IT WAS (A32)**, and
    they need different things done: one is rule 2 working and asks nothing of
    anybody; the other is a cell somebody has typed over, and the only way out of
    it is a person putting that cell back.

    **THIS IS RULE 2 ACROSS TWO NIGHTS, and it is the whole reason D157 asked for
    the four columns.** Within one run the readings are sorted and the newest
    genuinely wins. Across runs the sheet was the only memory, and it held no
    record of WHICH day's file had written a cell -- so the fourth's file,
    arriving on a night after the fifth's correction was already written, put its
    old figure straight back over it and nobody was told.

    **STRICTLY OLDER. An equal date is NOT handled here**, deliberately: two files
    of one day disagreeing is D150's rule 3, it is decided over the run's own
    memory of which FILE said what, and the sheet records only the day. Answering
    a tie from a date alone would be inventing a distinction the sheet cannot
    make.

    **AND A ROW THAT SAYS NOTHING IS NOT OLD.** A blank marker is a row written
    before anything filled one; there is nothing to compare against, so the file
    is applied exactly as it always was.
    """
    for marker in which_markers(reading.knows):
        stood = str(row.get(marker, "") or "").strip()
        if not stood:
            continue
        if the_day_in(stood) != stood:
            # **A MARKER NOBODY CAN READ IS TREATED AS NEWER, NOT AS NOTHING.**
            # A sheet is a thing a person can open and type in, and this cell is
            # what decides whether an older file may overwrite a newer figure.
            # Compared as text, `"yesterday"` sorts after every real date and
            # `"1/9/26"` sorts before every one -- so half the wrong answers are
            # the silent overwrite this whole rule exists to stop.
            #
            # **LEFT ALONE AND REPORTED IS THE RECOVERABLE HALF OF THE MISTAKE --
            # AND UNTIL A32 IT WAS NOT ACTUALLY RECOVERABLE.** This line used to
            # end "because a file left alone is never written down as read",
            # which was simply false: `record_the_sales` returned normally and
            # `reading.read_what_is_new` marked the file read like any other, so
            # somebody could correct the cell and the file waiting on it would
            # never be opened again. **The `True` below is what makes the
            # sentence true**: it reaches `Plan.somebody_has_to_put_a_cell_back`,
            # `ledger_sheet.recording_into` refuses the file on it, and an
            # unread file is opened again the night after the cell is put back.
            return marker, stood, True
        if reading.on < stood:
            # Rule 2, working. Nothing is wrong and nobody has to do anything.
            return marker, stood, False
    return None


# Two days a run could never really be about, one plainly after the other. Used
# only to drive the question below.
AN_OLDER_DAY = "0001-01-01"
A_NEWER_DAY = "0001-01-02"


def would_an_older_file_be_stopped(knows: Sequence[str]) -> bool:
    """Would a file older than the row it is about actually be refused?

    **THIS IS THE QUESTION THE GUARD HAS TO ASK, AND TWO EARLIER VERSIONS OF IT
    ASKED SOMETHING WEAKER.**

    | Asked | What it really tested | Lifted while |
    |---|---|---|
    | are the four columns NAMED? | a name in a list | nothing filled one |
    | would a row CARRY a marker? | a name in `knows` | nothing read one back |
    | **would an older file be STOPPED?** | **the behaviour** | -- |

    The second of those was written to repair the first and reproduced its exact
    shape one level up: planting a marker on a made-up sale and asking whether it
    came back out reduces, for any working rule 1, to asking whether the name is
    in `knows`. **An independent reviewer proved it by taking the assignment out
    of `orders.py` and watching all 114 checks stay green.**

    **SO THIS DRIVES THE WHOLE THING.** It builds a sheet holding one sale
    already written by a NEWER file, hands `plan` a reading from an OLDER one
    claiming a different figure, and looks at what came out. Nothing is asserted
    about names anywhere in it. **If `plan` ever stops reading the marker back,
    this returns False and the night refuses -- which is what a guard is for.**

    **AND IT IS CHEAP AND COLD.** No sheet, no Drive, no account, no file: it is
    two dictionaries and one call, asked once a night before anything reaches
    Google.
    """
    markers = which_markers(knows)
    if not markers:
        return False
    # **EVERY MARKER THIS REPORT WRITES, NOT THE FIRST ONE (A32).** Asked of
    # `markers[0]` alone, a report that reads one marker back and ignores its
    # other three answered yes -- and the three it ignores are three ways an
    # older file still walks over a newer figure. It costs one call each.
    return all(_an_older_file_is_stopped_for(one, markers) for one in markers)


def _an_older_file_is_stopped_for(marker: str, markers: Tuple[str, ...]) -> bool:
    """The driving above, for one of the markers a report writes."""
    a_name = name_for("kartaan", "asking-whether-an-older-file-is-stopped")
    # The sheet as it would stand after a newer file had already written it.
    row = {one: "" for one in COLUMNS}
    row["id"] = a_name
    row["qty"] = "9"
    row[marker] = A_NEWER_DAY
    sheet = [list(COLUMNS), [row[one] for one in COLUMNS]]
    # The older file, saying something different about the same sale.
    older = Reading(
        report="asking",
        on=AN_OLDER_DAY,
        knows=tuple(dict.fromkeys(("qty", marker) + tuple(markers))),
        sales=(Sale(
            platform="kartaan",
            order_id="asking-whether-an-older-file-is-stopped",
            qty="1",
            **{FROM_FIELD[one]: AN_OLDER_DAY for one in markers},
        ),),
        which="the-older-file",
    )
    try:
        what = plan(sheet, [older])
    except LedgerRefused:
        # **A REFUSAL IS NOT AN ANSWER OF "YES".** Something is wrong with the
        # ledger itself, and the night must not write on the strength of it.
        return False
    if what.append or what.update:
        return False
    # **AND IT HAS TO SAY SO.** Stopped in silence, a by-hand backfill (D110)
    # looks exactly like a backfill that worked.
    return len(what.left_alone) == 1


# What the sheet itself is called when IT is the thing that remembers who wrote a
# figure. **It has to be a name no real file can have**, because rule 3 turns on
# the two sides being different files.
THE_SHEET_REMEMBERS = "a file read on an earlier night"


def _what_the_sheet_remembers(
    row: Optional[Dict[str, str]], reading: "Reading",
) -> Optional[Tuple[str, str]]:
    """Which day's file the sheet says last wrote this row, if it says.

    **THIS IS RULE 3 ACROSS TWO NIGHTS, AND IT DID NOT EXIST UNTIL A32.** Rule 3
    -- two equally current files claiming one column, keep what is there and SAY
    SO -- was decided entirely out of `WhatTheNightHasDecided`, the run's own
    memory. **A new night starts with that memory empty.** So a file of the 5th
    arriving on a night after another file of the 5th had already written the row
    met no tie at all: it simply overwrote, quantity 9 became quantity 1, and
    nothing was reported. Driven, exactly that: `left_alone` 0, `disagreements` 0.

    `older_than_the_row` is deliberately no help here -- it answers STRICTLY
    older, because the sheet records only the DAY and a tie is not an age. This
    answers the other half: the sheet's own marker IS a record of which day's
    file last wrote the row, and any file it did not write is a different file.

    **A FILE IS NEVER READ TWICE**, so a marker equal to the reading's own day is
    always some other file's -- which is what makes this a tie rather than a
    report meeting its own writing.
    """
    for marker in which_markers(reading.knows):
        stood = str((row or {}).get(marker, "") or "").strip()
        if stood and the_day_in(stood) == stood:
            return stood, THE_SHEET_REMEMBERS
    return None


def _is_a_day(said) -> bool:
    return the_day_in(str(said)) == str(said)


def _is_nought(quantity) -> bool:
    try:
        return float(str(quantity)) == 0
    except ValueError:
        return False


def _meesho_rows_of(now: Dict[str, Dict[str, str]], poisoned, order_id: str, with_a_day: bool) -> List[str]:
    """The Meesho rows of one sub-order (R1203 fault 3): the ones with an order day, or the ones with none (money only, made by a payment line first)."""
    # A row is of the sub-order only when its order id cell is not blank and agrees with the order part of its own name: a typed-over cell moves nothing.
    return [n for n, r in now.items() if order_id and n not in poisoned and r.get("platform") == "meesho" and r.get("orderId") == order_id
            and n.split("::")[1:2] == [order_id] and (_is_a_day(r.get("on", "")) if with_a_day else not str(r.get("on", "")).strip())]


def _meesho_money_to_its_sale(now: Dict[str, Dict[str, str]], poisoned, changed: Dict[str, bool],
                              columns_changed: Dict[str, set]) -> List[str]:
    """**ONE PASS, EVERY RUN (R1204, D2057): the money of a Meesho row with no day moves onto its sub-order's sale row.**

    Only when the sub-order has exactly one row with a day and that row holds no money yet; anything else is left and said (rows with no sale yet as one count), never guessed.
    The dateless row is emptied of that money, never deleted (Golden Rule 9). A second run finds nothing to move. Each line is said.
    """
    said: List[str] = []
    left = 0
    for name in [n for n, r in now.items() if r.get("platform") == "meesho" and n not in poisoned and not str(r.get("on", "")).strip()]:
        row = now[name]
        money = ("settlement",) + CHARGE_COLUMNS
        if not any(str(row.get(c, "")).strip() for c in money):
            continue
        if name.split("::")[1:2] != [row.get("orderId")]:
            left += 1  # its order id cell is blank or does not agree with its name: not moved on a cell somebody typed
            continue
        sales = _meesho_rows_of(now, poisoned, row.get("orderId", ""), True)
        if len(sales) != 1:
            left += 1
            continue
        there = now[sales[0]]
        if any(str(there.get(c, "")).strip() for c in money):
            left += 1
            continue
        keys = [k for k in (row.get("notes", "") or "").split() if is_payout_key(k)]
        for column in money:
            there[column], row[column] = row.get(column, ""), ""
        # The newer of the two payment days stays on the sale row, so an older payments file is still held back by it.
        there["paymentsOn"] = max(str(there.get("paymentsOn", "")), str(row.get("paymentsOn", "")))
        if keys:
            there["notes"] = " ".join(filter(None, [there.get("notes", "") or "", *keys]))
            row["notes"] = " ".join(k for k in (row.get("notes", "") or "").split() if k not in keys)
        for each in (name, sales[0]):
            changed[each] = True
            columns_changed.setdefault(each, set()).update(money + ("paymentsOn", "notes"))
        said.append(f"{name!r}: money moved onto {sales[0]!r}")
    if left:
        said.append(f"{left} row(s) with money and no day left as they are: their sub-order has no single row with a day yet, or that row holds money already")
    return said


def _put_each_on_its_row(
    reading: "Reading",
    now: Dict[str, Dict[str, str]],
    poisoned,
    shared_out: Optional[List[SharedCharge]] = None,
    only_a_fee: Optional[set] = None,
) -> Tuple[List[Tuple[str, Sale]], List[Unmatched]]:
    """Which ledger row each line of a payments file is about, and which lines are about none (job 36).

    **THE KEY IS PLATFORM + ORDER ID + SKU, exactly as the orders reader made the row.** A line that names a SKU goes to that row
    or to nothing: sent to "the only row the order has" it would put one item's money on another item whenever the second item's
    orders file had not arrived yet. **A line with NO SKU** (Amazon's shipping fee for an order is one) is placed by the READER on its order's one SKU when its
    own file names exactly one (`payments._Lines`); any that reaches here has nothing certain to go on, and is said.

    **TWO LINES OF ONE FILE FOR ONE ROW ARE ADDED TOGETHER HERE**, not left to overwrite each other: the second would otherwise
    replace the first's figure, and what the platform said about the order would be only its last line.
    """
    rows_of_order: Dict[Tuple[str, str], List[str]] = {}
    for held_name, row in now.items():
        rows_of_order.setdefault((row.get("platform", ""), row.get("orderId", "")), []).append(held_name)

    # **LINES OF ONE FILE FOR ONE ROW ARE ADDED TOGETHER ONLY WHEN THEY ARE THE SAME PAYOUT (PR1c finding 6):** two payouts for one order are two
    # separate lines for the plan, so each is added to the row's sum by its own key, never merged into one figure nobody can split again.
    landed: Dict[Tuple[str, Tuple[str, ...]], Sale] = {}
    said: List[Unmatched] = []
    by_fee: set = set()  # rows this file reaches ONLY through a no-SKU line
    by_sku: set = set()
    for sale in reading.sales:
        target = sale.id if sale.id in now else None
        if sale.platform == "meesho" and sale.sku and target not in poisoned and not (target and _is_a_day(now[target].get("on", ""))):
            # **A MEESHO PAYMENT LINE GOES ON ITS SUB-ORDER'S SALE ROW WHATEVER SKU THE PAYMENTS FILE SPELLS (R1203 fault 3, D2056).** A sub-order is one
            # line, so when it has exactly one row with an order day that is the row; with several, which one is not said, never guessed.
            dated = _meesho_rows_of(now, poisoned, sale.order_id, True)
            if len(dated) == 1:
                target = dated[0]
            elif len(dated) > 1:
                said.append(Unmatched(
                    name=sale.id, why=f"this sub-order has {len(dated)} rows with a day, so which one the money belongs to cannot be said",
                    from_report=reading.report, on=reading.on, from_file=reading.one_statement, amount=_the_money_of(sale),
                ))
                continue
        if target is None and sale.id in poisoned:
            continue  # reported already, as an unreadable row; written to nowhere
        if target is None:
            there = [n for n in rows_of_order.get((sale.platform, sale.order_id), ()) if n not in poisoned]
            # The further items of one order + SKU (D1616) are not another SKU: a claim still goes on the first item's row, as it did.
            first_items = [n for n in there if not (now[n].get("orderItemId") and n.endswith("::" + now[n]["orderItemId"]))]
            if not sale.sku and len(first_items) == 1 and sale.platform in ("meesho", "flipkart") and "claimsOn" in reading.knows:
                # **A MEESHO SUB-ORDER IS ONE LINE BY ITS OWN NUMBER, so a CLAIM (which names no SKU) has exactly one row to be on; A FLIPKART
                # CLAIM names an order and an item id, and goes on the order's row only when the order has exactly one SKU
                # (several fall to the case below and are said).** Only a claim: a payment line with no SKU is still said, never placed by guessing.
                target = first_items[0]
            elif not sale.sku and len(there) == 1 and sale.platform == "amazon":
                # **A CHARGE AMAZON TOOK WITH NO SKU (a cancellation fee) GOES ON ITS ORDER'S ROW (D554, his words: "if that has been deducted
                # from us it must show for that order").** Matched by the order id the settlement line carries, and only when the order has
                # exactly one row: with several, which item it is for cannot be said, and it falls to the case below.
                target = there[0]
                by_fee.add(target)
            elif not sale.sku and len(there) > 1 and sale.platform == "amazon" and (shares := shared_by_value(
                    sale, {n: a_decimal(now[n].get("gmv", "")) for n in there})) is not None:
                # **SEVERAL ROWS: THE CHARGE IS SHARED BY EACH ROW'S SALE VALUE (D563), never all on one row and never left off.** The shares
                # add to the charge exactly; a row with no sale value makes the share a guess, and that case is said below.
                if shared_out is not None:
                    shared_out.append(SharedCharge(
                        order_id=sale.order_id, amount=sale.settlement or "", rows=tuple(shares), from_report=reading.report, on=reading.on))
                for share_of, share in shares.items():
                    landed[(share_of, ())] = two_sales_of_one_row(landed[(share_of, ())], share) if (share_of, ()) in landed else share
                    by_fee.add(share_of)
                continue
            elif not sale.sku and there:
                # **NEVER PLACED BY GUESSING FROM THE LEDGER.** The reader places a line with no SKU on its order's one SKU when
                # its own file names exactly one. What is left names none, and the ledger may not yet hold the order's other
                # items, so "the only row it has" could be the wrong item's.
                why = (
                    "this line names no SKU and the file names no single SKU to put it on, so which of the order's "
                    f"{len(there)} row(s) it belongs to cannot be said"
                )
            elif sale.sku:
                # **THE MONEY CAME BEFORE THE ORDER (D449, A87; his ruling "for all the reports", 20 Oct).** No row for this order and SKU,
                # whether the order is unknown or known only under its other SKUs, and the line knows its item: it CREATES the row, keyed
                # exactly as the orders reader keys it, and fills the payment now. The order's own columns fill the same row the day its
                # file lands. RISK TAKEN ON HIS RULING: a SKU spelt differently in the two platforms' files would make a second row.
                target = sale.id
                why = ""
            else:
                why = "the ledger has no row for this order"
            if target is None:
                said.append(Unmatched(
                    name=sale.id, why=why, from_report=reading.report, on=reading.on,
                    from_file=reading.one_statement, amount=_the_money_of(sale),
                ))
                continue
        if sale.sku or target not in by_fee:
            by_sku.add(target)
        which = (target, tuple(sorted(k for k in (sale.notes or "").split() if is_payout_key(k))))
        landed[which] = two_sales_of_one_row(landed[which], sale) if which in landed else sale
    if only_a_fee is not None:
        only_a_fee.update(by_fee - by_sku)
    return [(target, sale) for (target, _), sale in landed.items()], said


# Flipkart's own number for one item of an order, as its orders file writes it.
_AN_ORDER_ITEM = re.compile(r"OI:\d+")


def _each_item_on_its_row(
    reading: "Reading",
    now: Dict[str, Dict[str, str]],
    poisoned,
    left_alone: List["OlderThanTheRow"],
) -> List[Tuple[str, Sale]]:
    """Which row each sale of a file is. **EVERY ORDER ITEM IS ITS OWN SALE (D1616)**; a sale with no item id is named as ever.

    A row that already holds the item keeps it, whatever it is called: a name never moves. Otherwise the lowest item takes
    `platform::orderId::sku` and a further one adds `::<item id>`.

    **A ROW WRITTEN BEFORE THIS COLUMN MAY BE SHOWING EITHER ITEM**, so no item takes it or is made beside it except from a file NEWER than it,
    which rewrites that row to the lowest item. A file of its own day or older would put the item's id on the row without the item's figures, and
    the next such file would give the same piece a second row, to come off the shelf twice. A date cell nobody can read counts as not newer.

    **AN ITEM NUMBER CELL SOMEBODY TYPED OVER IS NOT ANOTHER ITEM:** taken for one, the row's own item would be made again beside it.
    """
    row_holding = {row["orderItemId"]: name for name, row in now.items() if row.get("orderItemId")}
    taken: set = set()
    out: List[Tuple[str, Sale]] = []
    for sale in sorted(reading.sales, key=lambda s: (len(s.order_item_id or ""), s.order_item_id or "")):
        item, name = sale.order_item_id, sale.id
        if sale.platform == "meesho" and name not in now:
            # **A MEESHO LINE GOES ON ITS SUB-ORDER'S ONE ROW, never a second row (R1203 fault 3):** a payment made the row first with its own SKU spelling, and a
            # row adopted that way is listed again by later orders files under the orders file's spelling.
            there = [n for n in _meesho_rows_of(now, poisoned, sale.order_id, True) + _meesho_rows_of(now, poisoned, sale.order_id, False) if n not in taken]
            if len(there) == 1:
                name = there[0]
        if item and item in row_holding:
            name = row_holding[item]
        elif item:
            first = now.get(sale.id, {})
            if sale.id not in poisoned:
                held = str(first.get("orderItemId", "")).strip()
                if sale.id in taken or held:
                    name = f"{sale.id}::{item}"
                stood = str(first.get("ordersOn", "")).strip()
                refused = None  # (the cell that says no, what it holds, whether a person has to put it right)
                if held and not _AN_ORDER_ITEM.fullmatch(held):
                    refused = ("orderItemId", held, True)
                elif not held and stood and not (_is_a_day(stood) and stood < reading.on):
                    refused = ("ordersOn", stood, not _is_a_day(stood))
                if refused:
                    taken.add(sale.id)  # The old row is spoken for: the next item of this file is a further one.
                    left_alone.append(OlderThanTheRow(
                        name=name, report=reading.report, on=reading.on, marker=refused[0], the_row_says=refused[1],
                        from_file=reading.one_statement, the_row_cannot_be_read=refused[2],
                    ))
                    continue
            row_holding[item] = name
        taken.add(name)
        out.append((name, sale))
    return out


# A fee key as the readers write it: `fee:<settlement id or dr:hash>:<line or count>`. A word he typed, like `fee:waived`, is not one.
_FEE_KEY = re.compile(r"^fee:\S+:\d+$")
# The figure the SKU line gave the row before any no-SKU fee was added to it, kept beside the fee keys so a SKU file downloaded again can be told from one that changes it.
_FEE_BASE = "fee-base:"


def _the_replacements(reading: "Reading", now: Dict[str, Dict[str, str]], poisoned, fresh: List[str], changed, columns_changed) -> None:
    """**A REPLACEMENT ITEM NO ORDERS FILE LISTED GETS ITS OWN ROW (D3, D1599)**, so it leaves the shelf once it was sent. Its money stays on the order's row, where the
    payout adds it. A row already holding the item is the row; a later orders file that lists it fills that same row.
    """
    held = {row.get("orderItemId"): name for name, row in now.items() if row.get("orderItemId")}
    for one in reading.paid:
        if not one.replacement:
            continue
        if one.item in held:
            # A row made here before the piece was sent gets its day now; an orders file's row keeps its own.
            row = now[held[one.item]]
            if one.on and not row.get("on") and not row.get("ordersOn"):
                row["on"] = one.on
                changed[held[one.item]] = True
                columns_changed.setdefault(held[one.item], set()).add("on")
            continue
        plain = name_for("flipkart", one.order_id, one.sku)
        name = f"{plain}::{one.item}"
        # A dated row with no item number (most of his sheet, written before D1616) is one piece: the replacement is a second one beside it.
        if plain in poisoned or name in poisoned:
            continue  # reported already, as an unreadable row
        now[name] = {c: "" for c in COLUMNS}
        now[name].update(id=name, platform="flipkart", orderId=one.order_id, sku=one.sku, on=one.on or "", qty=one.qty or "1", orderItemId=one.item,
                         paymentsOn=reading.on)
        fresh.append(name)
        held[one.item] = name


def _the_prices_and_rates(reading: "Reading", now: Dict[str, Dict[str, str]], poisoned, changed, columns_changed) -> None:
    """**A FLIPKART SALE'S PRICE, GST RATE AND SHOPSY MARK (R1313 B1, B4).** The orders file carries no money, so the newest listing file's price stands in
    on a sale that has none, and the payments file's price for that very item replaces it; the payments file also says whether it was Shopsy. The rate is
    the listing's tax code (D2228), written once: a later change of the listing does not restate a sale already made. Nothing is written that no file states.
    """
    if not reading.paid and not reading.prices and not reading.rates:
        return
    by_item: Dict[str, Paid] = {}
    by_sale: Dict[Tuple[str, str], set] = {}
    for one in reading.paid:
        stood = by_item.get(one.item)
        if stood is not None:
            # A line that takes money back may state the refunded figure as the price: a line that pays stands over it.
            better = stood if not one.price or (one.refund and stood.price and not stood.refund) else one
            one = replace(one, price=better.price, refund=better.refund, is_shopsy=one.is_shopsy or stood.is_shopsy)
        by_item[one.item] = one
        by_sale.setdefault((one.order_id, one.sku), set()).add(one.item)
    held = {row.get("orderItemId") for row in now.values()}
    for name, row in now.items():
        if row.get("platform") != "flipkart" or name in poisoned:
            continue
        item = row.get("orderItemId")
        if not item:
            # A row written before each item had its own (or by a payment) takes its order + SKU's item only when there is one and no row holds it.
            there = by_sale.get((row.get("orderId"), row.get("sku")), set()) - held
            item = next(iter(there)) if len(there) == 1 else None
        said: Dict[str, str] = {}
        # A further item of one order and SKU (a replacement, a second piece) takes no price: the order's money sits once, on its first row.
        further = name != name_for("flipkart", row.get("orderId"), row.get("sku"))
        one = by_item.get(item)
        if one is not None:
            if one.price and not further and not (one.refund and row.get("gmv")):
                said["gmv"] = one.price
            if one.is_shopsy:
                said["isShopsy"] = one.is_shopsy
        elif not row.get("orderItemId"):
            # A row that names no item takes the paid price and the Shopsy answer (D2229) when every line of its order and SKU says the same one.
            lines = [by_item[each] for each in by_sale.get((row.get("orderId"), row.get("sku")), ())]
            answers = {line.is_shopsy for line in lines} - {None}
            if len(answers) == 1:
                said["isShopsy"] = answers.pop()
            paid = {line.price for line in lines if line.price and not line.refund and line.item not in held}
            if len(paid) == 1 and not further:
                said["gmv"] = paid.pop()
        each, many = a_decimal(reading.prices.get(row.get("sku"), "")), a_decimal(str(row.get("qty", "")))
        if not further and not row.get("gmv") and each is not None and many is not None:
            said["gmv"] = as_text(each * many)
        if not row.get("taxPct") and row.get("sku") in reading.rates:
            said["taxPct"] = reading.rates[row["sku"]]
        for column, value in said.items():
            if str(row.get(column, "")) != value:
                row[column] = value
                changed[name] = True
                columns_changed.setdefault(name, set()).add(column)


def plan(
    values: Sequence[Sequence[str]],
    readings: Sequence[Reading],
    so_far: Optional[WhatTheNightHasDecided] = None,
) -> Plan:
    """What to add, what to change, and what nobody could decide.

    **THE READINGS ARE APPLIED OLDEST FIRST**, so the newest file's word is the
    one left standing (D150). Sorting here rather than asking the caller to is
    the point: an order of fetching must never decide what a figure is.

    **`so_far` IS THE RUN'S MEMORY, AND WITHOUT IT RULE 3 CANNOT FIRE.** The job
    hands one file at a time, so a call that starts with an empty memory has
    nothing to compare a second file's claim against -- the tie is invisible and
    the second file silently wins. Left out, this makes its own and the behaviour
    is the old one, which is right for a caller that really does hold every
    reading at once and wrong for the one that does not. **`ledger_sheet` makes
    one per night.**
    """
    held, row_of, unreadable = what_the_sheet_holds(values)

    # **SORTED BY THE FILE, NOT BY THE REPORT.** Keyed on the report, two files
    # of one report and one date tie -- and a stable sort then keeps whatever
    # order they were handed over in, so the order of FETCHING decided which
    # figure stood. That is precisely what rule 2 exists to stop. Found by the
    # check named for it, after the first half of this fix was already in.
    in_order = sorted(readings or (), key=lambda r: (r.on, r.one_statement))

    # What this run has decided so far, and which day's file decided it -- so a
    # same-day clash can be told from an ordinary overwrite by a newer file.
    # **HANDED IN, so that it survives the one-file-at-a-time handover.**
    now: Dict[str, Dict[str, str]] = {n: dict(v) for n, v in held.items()}
    decided_on = so_far if so_far is not None else WhatTheNightHasDecided()
    fresh: List[str] = []
    disagreements: List[Disagreement] = []
    left_alone: List[OlderThanTheRow] = []
    changed: Dict[str, bool] = {}

    # **A NAME THE SHEET HOLDS TWICE IS UNTOUCHABLE, both ways.**
    # It was taken out of `now` above so neither row is written to -- but that
    # alone made it look like a sale the sheet had never seen, so it was APPENDED
    # and the seller ended up with three rows for one sale. Found by the check
    # named for exactly that. It is reported, in `unreadable`, and left alone.
    poisoned = {u.name for u in unreadable if u.name}

    unmatched: List[Unmatched] = []
    restated: List[Restated] = []
    kept: List[KeptFigure] = []
    shared: List[SharedCharge] = []
    columns_changed: Dict[str, set] = {}
    moves = _meesho_money_to_its_sale(now, poisoned, changed, columns_changed)

    for reading in in_order:
        payouts_at_start: Dict[str, set] = {}
        # **A READING THAT NAMES A COLUMN THE ERP OWNS IS REFUSED BEFORE ANYTHING IS DECIDED (D462),** so the night's memory never holds a decision
        # that was not written.
        owned = sorted(set(reading.knows) & set(ERP_OWNED_COLUMNS))
        if owned:
            raise LedgerRefused(
                f"The {reading.report} report names {', '.join(owned)}, which the ERP owns: the run never writes them, so nothing was written."
            )
        only_a_fee: set = set()
        if reading.only_existing:
            sales_here, said_lines = _put_each_on_its_row(reading, now, poisoned, shared, only_a_fee)
            unmatched.extend(said_lines)
        else:
            sales_here = _each_item_on_its_row(reading, now, poisoned, left_alone)
        # The orders this file shows a FURTHER item of as come back: that return is not the first row's.
        back_on_another_row = {sale.id for name, sale in sales_here if name != sale.id and sale.what_happened == CAME_BACK}
        for name, sale in sales_here:
            if name in poisoned:
                continue
            if (sale.platform == "meesho" and "status" in reading.knows and sale.what_happened == CANCELLED
                    and name in now and now[name].get("whatHappened") == DELIVERED):
                # **A MEESHO SUB-ORDER ALREADY DELIVERED IS NOT CANCELLED BY A LATER LINE OF IT (R1203 fault 1, D2059):** cancelled is only what was cancelled before
                # the courier picked it up, so a file that lists just that later line (another download's date range) leaves the sale as it is; the returns file books the return.
                continue
            says = _what_a_sale_says(sale, reading.knows)

            # **RULE 2 ACROSS TWO NIGHTS, and this line is what D157'S FOUR
            # COLUMNS WERE ASKED FOR.** Asked of `now` rather than of the sheet
            # as it was read, so it holds within one call as well: a file for
            # the 4th handed over after the 5th is refused by what the 5th just
            # wrote, whatever order they came in. The sort above stops being the
            # only thing standing between a seller and a destroyed correction.
            # **A FLIPKART PAYOUT THE ROW HAS NOT SEEN IS ADDED, NEVER REPLACED, AND NEVER HELD BACK BY AGE (PR1, A10).** Each payments file is one
            # payout (its NEFT id, `fkpay:<id>` in the line's notes) and carries only its own lines for an order: the sale in one payout, the return
            # that takes it back in a later one. The row's money is the sum of its DISTINCT payouts, so a payout whose key the row's notes already
            # hold changes nothing (the same payout in an overlapping file), and one it does not hold is a different line -- arriving older than
            # the row is no reason to lose it. A row with NO payout key yet (everything written before this) takes the first one as it always did.
            # **ONLY A WORD OF THE SHAPE THIS PROGRAM WRITES IS A PAYOUT KEY (PR1c finding 3):** a word the seller typed into the notes (`pay:later`) is not.
            pay_keys = {k for k in (sale.notes or "").split() if is_payout_key(k)}
            standing_pays = {k for k in (now[name].get("notes", "") or "").split() if is_payout_key(k)} if name in now else set()
            pay_seen = bool(pay_keys) and pay_keys <= standing_pays
            pay_new = bool(pay_keys) and not pay_seen
            # **A LINE WITH NO PAYOUT KEY OVER A ROW SUMMED FROM KEYED PAYOUTS CHANGES NO MONEY (PR1c finding 1):** a missing or renamed NEFT column, or a
            # blank cell, would otherwise REPLACE the sum with that one line's figure, and reading the real payout afterwards would do nothing (its key is
            # already on the row). It is said instead. A no-SKU fee line is keyed its own way and still adds.
            pay_blind = bool(standing_pays) and not pay_keys and name not in only_a_fee
            # **THE SAME PAYOUT AGAIN WITH A DIFFERENT FIGURE (PR1c finding 4):** only a row holding exactly that one payout (and no fee added to its figure) can be compared.
            # **THE ROW'S PAYOUTS AS THIS READING FOUND THEM (PR1c review):** a new payout earlier in the same file must not hide a restated one.
            at_start = payouts_at_start.setdefault(name, (frozenset(standing_pays), str(now[name].get("settlement", "")) if name in now else ""))
            pay_restated_figure = (pay_seen and len(at_start[0]) == 1 and set(at_start[0]) == pay_keys and name not in only_a_fee and name in now
                                   and not any(_FEE_KEY.match(k) or k.startswith(_FEE_BASE) for k in (now[name].get("notes", "") or "").split())
                                   and a_decimal(str(says.get("settlement", ""))) is not None and a_decimal(at_start[1]) is not None
                                   and a_decimal(str(says["settlement"])) != a_decimal(at_start[1]))
            pay_adds = pay_new and bool(standing_pays) and not (pay_keys & standing_pays)
            if name in now and not pay_new:
                too_old = older_than_the_row(now[name], reading)
                if too_old is not None:
                    marker, stood, unreadable_cell = too_old
                    left_alone.append(OlderThanTheRow(
                        name=name, report=reading.report, on=reading.on,
                        marker=marker, the_row_says=stood,
                        from_file=reading.one_statement,
                        the_row_cannot_be_read=unreadable_cell,
                    ))
                    continue

            if (pay_blind or pay_restated_figure) and a_decimal(str(says.get("settlement", ""))) is not None \
                    and a_decimal(str(says.get("settlement", ""))) != a_decimal(at_start[1] if pay_restated_figure else str(now[name].get("settlement", ""))):
                disagreements.append(Disagreement(
                    name=name, column="settlement", kept=at_start[1] if pay_restated_figure else str(now[name].get("settlement", "")),
                    also_said=str(says.get("settlement", "")), from_report=reading.report, on=reading.on,
                    kept_from=THE_SHEET_REMEMBERS, also_from=reading.one_statement,
                ))
            if name not in now:
                # **A NEW SALE STARTS AS EVERY COLUMN BLANK**, then takes what
                # this report knows. A blank means "nobody has worked this out
                # yet", which for a Flipkart sale's money is the truth.
                now[name] = {c: "" for c in COLUMNS}
                now[name]["id"] = name
                # **A ROW IS FOUND BY ITS PLATFORM, ORDER AND SKU (D449, A87 review):** a row a payment creates carries them from the line
                # itself, or the ERP files it under no platform and a later line for the order cannot find it.
                now[name]["platform"], now[name]["orderId"], now[name]["sku"] = sale.platform, sale.order_id, sale.sku
                fresh.append(name)
                changed[name] = True

            # **A DIFFERENT CLAIM TAKES ITS OWN RUPEES (A87 review):** when the order's claim changes, a blank recovered amount clears the old
            # claim's rupees instead of leaving them beside the new claim's id.
            claim_changed = bool(says.get("claimId")) and now[name].get("claimId", "") not in ("", says["claimId"])
            # **A NO-SKU FEE IS KEYED BY ITS SETTLEMENT ID AND LINE (D575), and a key already in the row's notes is a fee already added.**
            # Reading the same file again must not add it twice; the row's money is then left exactly as it is.
            fee_keys = {k for k in (sale.notes or "").split() if k.startswith("fee:")} if name in only_a_fee else set()
            standing = set((now[name].get("notes", "") or "").split())
            fee_seen = bool(fee_keys & standing)
            if fee_seen and not fee_keys <= standing:
                # Some of this file's fees are on the row and some are not: which figure is the missing part cannot be said, so it is said.
                disagreements.append(Disagreement(
                    name=name, column="settlement", kept=str(now[name].get("settlement", "")),
                    also_said=str(says.get("settlement", "")), from_report=reading.report, on=reading.on,
                    kept_from=THE_SHEET_REMEMBERS, also_from=reading.one_statement,
                ))
            if pay_new and standing_pays and (pay_keys & standing_pays):
                # Some of this file's payouts are on the row and some are not: which part of the figure is the missing one cannot be said.
                disagreements.append(Disagreement(
                    name=name, column="settlement", kept=str(now[name].get("settlement", "")),
                    also_said=str(says.get("settlement", "")), from_report=reading.report, on=reading.on,
                    kept_from=THE_SHEET_REMEMBERS, also_from=reading.one_statement,
                ))
                continue
            figure_replaced = False
            fee_base_was = ""
            # **A SKU FILE DOWNLOADED AGAIN WITH THE SAME FIGURE IS NOT A REPLACEMENT (D582, Rule 29):** the row's figure holds the fees added
            # to it, so a re-download that gives the figure the row had before them changes nothing and clears no key; a fee is never lost.
            base_kept = next((k[len(_FEE_BASE):] for k in standing if k.startswith(_FEE_BASE)), None)
            re_download = False
            if base_kept is not None and name not in only_a_fee:
                a_base, a_new = a_decimal(base_kept), a_decimal(str(says.get("settlement", "")))
                re_download = a_base is not None and a_new is not None and a_base == a_new
            # A row naming no item yet may hold the other item's "Cancelled" or "Came back" (D1616): the item now taking the row replaces it
            # with its own word. A "Came back" only where this file shows another item of the order came back; otherwise it stays.
            takes_the_row = bool(says.get("orderItemId")) and not now[name].get("orderItemId")
            others_return = takes_the_row and name in back_on_another_row
            for column, value in says.items():
                if column == "id":
                    continue
                if (fee_seen or re_download or pay_seen or pay_blind) and (column == "settlement" or column in CHARGE_COLUMNS):
                    continue
                # **THE DAY OF THE LAST PAYMENT NEVER GOES BACKWARDS WHEN AN OLDER PAYOUT IS ADDED (PR1c finding 8):** the age check and the ERP read it.
                if (column == "paymentsOn" and (pay_new or pay_blind) and _is_a_day(now[name].get(column, "")) and _is_a_day(value)
                        and str(value) < str(now[name].get(column, ""))):
                    continue
                was = now[name].get(column, "")
                added = False
                if (column == "settlement" and pay_new and not pay_adds and not standing_pays and a_decimal(str(was)) is not None
                        and a_decimal(str(was)) == a_decimal(str(value))):
                    kept.append(KeptFigure(
                        name=name, figure=str(was), payout=" ".join(sorted(k[len(PAYOUT_KEY):] for k in pay_keys)),
                        from_report=reading.report, on=reading.on, from_file=reading.one_statement,
                    ))
                if (name in only_a_fee or pay_adds) and (column == "settlement" or column in CHARGE_COLUMNS) and str(value) != "" and str(was) != "":
                    # **A FEE THIS FILE NAMES NO SKU FOR ADDS TO WHAT THE ROW ALREADY HOLDS, never replaces it (D574 item 3): the figure the
                    # row holds is the order's other money from an earlier file, and a replacement would lose it.** A figure either side that
                    # cannot be read is left to the ordinary rule.
                    old_figure, fee = a_decimal(str(was)), a_decimal(str(value))
                    if old_figure is not None and fee is not None:
                        value, added = as_text(old_figure + fee), True
                        if column == "settlement" and name in only_a_fee:
                            fee_base_was = str(was)
                        if column == "settlement" and pay_adds and str(was) != str(value):
                            restated.append(Restated(
                                name=name, was=str(was), now=str(value), from_report=reading.report,
                                on=reading.on, from_file=reading.one_statement,
                            ))

                # **SAYING NOTHING IS NOT SAYING "NOTHING". A blank never
                # overwrites something already there.**
                #
                # Rule 1 keeps a report out of columns it knows nothing about.
                # This is the same fault one level down: a payments file DOES
                # know about the settlement, but the row it holds for THIS sale
                # may carry no figure -- and writing that blank would wipe a real
                # settlement written last week, which is exactly the wiping rule
                # 1 exists to stop.
                #
                # A blank means "nobody has worked this out yet" everywhere else
                # in this package, and a platform file that omits a value is not
                # stating that the value is nothing.
                #
                # **Found by a check, not by reasoning: the check named for rule
                # 1 went red because the fix was not here.**
                #
                # **ONE BLANK DOES REPLACE: "NOT UNDERSTOOD YET" (A87, AU2).** That
                # word says only "this program had no meaning for the platform's word
                # that day". Once the word is known the true answer for an order still
                # on its way is blank, and the old complaint must not stay on the sheet
                # for ever (25 Amazon rows said it about parcels simply being delivered). **ONLY A FILE THAT CARRIES THE PLATFORM'S
                # OWN STATUS WORD (an orders file) knows the word now (R20 review):** a payments file or an unfinished return says
                # nothing about it, and its blank must not wipe the complaint.
                #
                # **AND ONE MORE (A87, AU2): THE PRICE OF A LINE THIS FILE SAYS WAS NEVER SENT (QUANTITY NOUGHT).** A cancelled Amazon
                # line printed its price beside a nought quantity; that figure was written once and a blank must now be able to take it back.
                if str(value) == "" and str(was) != "" and not (
                        (column == "whatHappened" and str(was) == NOT_UNDERSTOOD_YET and "status" in reading.knows)
                        or (column == "gmv" and _is_nought(says.get("qty")))
                        or (column == "claimRecovered" and claim_changed)
                        or (column == "whatHappened" and takes_the_row and says.get("status")
                            and (str(was) == CANCELLED or (str(was) == CAME_BACK and others_return)))):
                    continue
                # **A MEESHO SUB-ORDER LISTED AGAIN UNDER A LATER DATE KEEPS THE FIRST DATE SEEN (D447, A87, AU2 finding 4).** Meesho
                # re-lists a sub-order in later files with a new order date; the day it was first seen is the order's day and a later
                # file may change only the status. An earlier date still replaces a later one.
                if (column == "on" and now[name].get("platform") == "meesho" and _is_a_day(was) and _is_a_day(value)
                        and str(value) > str(was)):
                    continue
                # **"CAME BACK" IS NOT TAKEN BACK BY A SOURCE THAT KNOWS LESS (A87 review).** Orders, payments and returns files each say
                # what became of an order, and the last one processed used to win: a payments file still saying Delivered, or an orders
                # file re-listing the sub-order, put a returned order back to Delivered. Whichever order the files arrive in, a returned
                # order stays returned; Came back still replaces Delivered.
                if (column == "whatHappened" and str(was) == CAME_BACK and not others_return
                        and str(value) in (DELIVERED, NOT_UNDERSTOOD_YET)):
                    continue
                before = decided_on.what_decided(name, column)
                from_the_sheet = before is None
                if before is None and str(was) != "":
                    # **AND WHEN THIS RUN REMEMBERS NOTHING, THE SHEET STILL
                    # MIGHT (A32).** Every night after the first starts with an
                    # empty memory, so without this rule 3 could only ever fire
                    # between two files of one night -- and the same tie across
                    # two nights was a silent overwrite in the money.
                    #
                    # **ONLY WHERE THE SHEET ACTUALLY HOLDS SOMETHING.** A blank
                    # cell is nobody's statement -- "nobody has worked this out
                    # yet" is what a blank means everywhere in this package -- so
                    # there is no tie to keep, and filling it in is the whole
                    # point of reading the file. Left out, a tie froze every
                    # blank column of the row as well.
                    before = _what_the_sheet_remembers(held.get(name), reading)
                if (before is not None and before[0] == reading.on
                        and before[1] != reading.one_statement
                        and not pay_new
                        and not (reading.corrects and from_the_sheet)):
                    if str(was) != str(value):
                        # **RULE 3. Nothing is overwritten on a tie.**
                        disagreements.append(Disagreement(
                            name=name, column=column, kept=str(was),
                            also_said=str(value), from_report=reading.report,
                            on=reading.on,
                            # **WHO SAID WHAT, out of the run's own memory.**
                            # `before` is the file that put the standing figure
                            # there; without it the report names one report twice
                            # and points at neither file.
                            kept_from=before[1], also_from=reading.one_statement,
                        ))
                    continue
                if str(was) != str(value):
                    if reading.only_existing and column == "settlement" and str(was) != "" and not added:
                        restated.append(Restated(
                            name=name, was=str(was), now=str(value), from_report=reading.report,
                            on=reading.on, from_file=reading.one_statement,
                        ))
                    if column == "settlement" and str(was) != "" and not added:
                        figure_replaced = True
                    now[name][column] = value
                    changed[name] = True
                    columns_changed.setdefault(name, set()).add(column)
                # **A BLANK OVER A BLANK DECIDES NOTHING (A89, AU3 item 4).** Amazon's returns file says nothing of what became of an order until
                # the return is finished; marking that blank as the day's word shut out the orders file of the same day as a "tie", and a
                # delivered order read blank. A blank is nobody's statement.
                if str(value) != "" or str(was) != "":
                    decided_on.now_decided(name, column, reading.on, reading.one_statement)
            if figure_replaced and any(_FEE_KEY.match(k) for k in standing):
                # **A SKU LINE THAT REPLACED THE ROW'S FIGURE TOOK THE FEES ALONG WITH IT (D581 item 3):** the keys of the fees it replaced
                # leave the notes, so a later re-read of the first fee file adds that fee back instead of skipping it as "already added".
                now[name]["notes"] = " ".join(k for k in (now[name].get("notes", "") or "").split()
                                              if not _FEE_KEY.match(k) and not k.startswith(_FEE_BASE))
                changed[name] = True
                columns_changed.setdefault(name, set()).add("notes")
            if pay_new:
                # The payout keys go into the row's notes beside whatever he wrote there, so the next reading of this payout knows it was added.
                now[name]["notes"] = " ".join(filter(None, [now[name].get("notes", "") or "", *sorted(pay_keys - standing_pays)]))
                changed[name] = True
                columns_changed.setdefault(name, set()).add("notes")
            if fee_keys and not fee_seen:
                # The keys go into the row's notes beside whatever he wrote there, so the next reading of this file knows it was added.
                remembered = [] if fee_base_was == "" or any(k.startswith(_FEE_BASE) for k in standing) else [_FEE_BASE + fee_base_was]
                now[name]["notes"] = " ".join(filter(None, [now[name].get("notes", "") or "", *sorted(fee_keys), *remembered]))
                changed[name] = True
                columns_changed.setdefault(name, set()).add("notes")
        _the_replacements(reading, now, poisoned, fresh, changed, columns_changed)
        _the_prices_and_rates(reading, now, poisoned, changed, columns_changed)

    append: List[Tuple[str, ...]] = []
    update: List[Tuple[int, Tuple[str, ...]]] = []
    cells: List[Tuple[int, Tuple[Tuple[str, str], ...]]] = []
    touched: List[str] = []

    for name in fresh:
        append.append(tuple(now[name].get(c, "") for c in COLUMNS))
        touched.append(name)

    for name, row in sorted(row_of.items(), key=lambda kv: kv[1]):
        if not changed.get(name):
            continue
        # **THE VERSION IS THE ERP'S ALONE (D472).** The run never writes or bumps `rev`: a version the run moved could collide with the ERP's own and
        # hide a change from its guarded writes. The run is guarded by the four date markers instead (D157).
        update.append((row, tuple(now[name].get(c, "") for c in COLUMNS)))
        sent = columns_changed.get(name, set())
        cells.append((row, tuple((c, now[name].get(c, "")) for c in COLUMNS if c in sent)))
        touched.append(name)

    return Plan(
        append=tuple(append),
        update=tuple(update),
        cells=tuple(cells),
        disagreements=tuple(disagreements),
        unreadable=unreadable,
        touched=tuple(touched),
        left_alone=tuple(left_alone),
        unmatched=tuple(unmatched),
        restated=tuple(restated),
        kept=tuple(k for k in kept if _worth_naming(k, now)),
        kept_quietly=tuple(k for k in kept if not _worth_naming(k, now)),
        shared=tuple(shared),
        moves=tuple(moves),
    )
