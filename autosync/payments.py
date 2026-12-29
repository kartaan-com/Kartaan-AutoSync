"""A platform's payment file, turned into what each order was paid and what it was charged (job 36).

**THE WHOLE JOB, IN HIS WORDS: "reconciliation means matching the order data with payment data."** An orders file says what was
sold; a payments file, weeks later, says what the platform actually paid and took for it. This reads the second kind and says it
about the same orders -- on the order id -- so the one ledger row that explains one order carries its money too.

**IT WAS WRITTEN AGAINST HIS REAL FILES (2026-10-05), read for their shape only:** Amazon's unified transaction report (a
definitions block, then the header on its own line, one line per transaction), Flipkart's settlement workbook (the `Orders`
sheet, group names on row 1, column names on row 2, a sub-header row under them) and Meesho's payments workbook (the
`Order Payments` sheet, the same two header rows, one line per sub-order). None of those files is in this repository and no
figure from them is written here.

**ONE SIGN, FOR EVERY PLATFORM: A CHARGE IS POSITIVE WHEN MONEY WAS TAKEN FROM HIM.** All three platforms write what they take
as a negative figure, so every charge below is the platform's figure with its sign turned over. A fee that was given back
(a refunded fee) comes out negative, which is the truth. `settlement` is NOT turned over: it is what was actually paid to him
for the order, as the platform states it, so it can be negative where the platform took money back.

**A BLANK IS NEVER A NOUGHT.** A charge no line of the file mentions is left out of the sale entirely, so the ledger's cell is
not written, so what is already there stays. A real nought the platform wrote is written as a nought.

**THE FILE'S OWN LINES FOR ONE ORDER ARE ADDED TOGETHER.** Amazon writes an order, its shipping fee and a refund as separate
lines; the ledger has one row, so they are summed here -- in decimals, never in floating point, because adding rupees in
floating point is how a figure ends in 0.30000000000000004.

**WHAT IS NOT PUT ON AN ORDER IS SAID, NOT DROPPED.** A payout, a service fee with no order, a line the platform has not released
yet: each is counted by kind in `set_aside` and the run says it. Which row a line belongs to when the ledger does not have the
order is decided in `ledger.plan`, which knows the ledger -- this file does not.

**NOTHING HERE TOUCHES THE NETWORK, THE DISK OR A CLOCK.**
"""

import hashlib
import re
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from orders import CAME_BACK, DELIVERED, NotRead, _unwrap_flipkart_sku, a_figure, the_day_in
from sales import CHARGE_COLUMNS, CHARGE_IDS, Paid, Sale
from table import CannotRead, Row, Table

AMAZON = "amazon"
FLIPKART = "flipkart"
MEESHO = "meesho"

# Where the money is inside each platform's file. Flipkart's and Meesho's are not the first sheet, and a reader that took the
# first would report a file with no payments in it.
WHERE_FLIPKART_PAYMENTS_ARE = "Orders"
FLIPKART_HEADER_ROW = 2
WHERE_MEESHO_PAYMENTS_ARE = "Order Payments"
MEESHO_HEADER_ROW = 2

# What Amazon's header line starts with. **Found, not counted down to**: the block of definitions above it is the platform's
# to lengthen, and a header assumed on line 14 is a header missed the day it is on line 15.
AMAZON_HEADER_STARTS = "date/time"
# **THE SETTLEMENT FILE THE RUN REALLY FETCHES (job 18)** -- `GET_V2_SETTLEMENT_REPORT_DATA_FLAT_FILE_V2`, tab-separated, header on line 1.
AMAZON_SETTLEMENT_HEADER_STARTS = "settlement-id"

# **WHAT EACH PLATFORM'S FILE KNOWS, IN THE LEDGER'S OWN WORDS.** The columns a payments file may write, and no others (D150
# rule 1). `paymentsOn` is the file's own data day: it is what lets an older payments file be told from a newer one.
WHAT_PAYMENTS_KNOW = ("settlement",) + CHARGE_COLUMNS + ("paymentsOn", "whatHappened")

# **MEESHO'S PAYMENTS FILE NAMES WHAT BECAME OF EACH SUB-ORDER (D447, A87; `Live Order Status`, seen on his real file: Delivered, Return, RTO).**
# Delivered is Delivered; Return and RTO (returned to origin) are Came back. Any other word, or a blank, says nothing. The only platform whose
# payments file carries such a column; the others leave `what_happened` empty and a blank never overwrites.
MEESHO_LIVE_STATUS = "Live Order Status"
MEESHO_STATUS_MEANS = {"delivered": DELIVERED, "return": CAME_BACK, "rto": CAME_BACK}


@dataclass(frozen=True)
class WhatWasPaid:
    """What a payments file came to: the sales it states money for, and what was not put on any."""

    platform: str
    sales: Tuple[Sale, ...]
    not_read: Tuple[NotRead, ...] = ()
    # Lines the file carries that are not about an order -- or not about money paid yet. Said, one sentence per kind.
    set_aside: Tuple[str, ...] = ()
    # **WHICH SETTLEMENT THE FILE IS (Amazon's settlement file only, job 18).** Settlements are separate periods, so one order can be in
    # several; this is what tells two copies of one settlement from two settlements. Empty for every other kind of payments file.
    settlement_id: str = ""
    # Flipkart only: the price and Shopsy mark each line states for its own item of an order (the ledger's `gmv` and `isShopsy`).
    paid: Tuple[Paid, ...] = ()

    def says(self) -> str:
        return (
            f"{self.platform}: money stated for {len(self.sales)} order lines, "
            f"{len(self.not_read)} rows could not be read, {len(self.set_aside)} kinds of line set aside"
        )


# ---------------------------------------------------------------- figures


def a_decimal(said: str) -> Optional[Decimal]:
    """A figure as an exact decimal, or nothing when the cell has none. **A blank is nothing, not nought.**"""
    text = a_figure((said or "").replace(",", ""))
    if text is None:
        return None
    try:
        made = Decimal(text)
    except InvalidOperation:
        return None
    # **A FIGURE OF ANY SANE SIZE, AND NO OTHER.** `1E999999` is a figure to `float` and a million characters once written out,
    # which no cell takes -- and `1E999999999` overflows the adding. Past fifteen digits either way it is not money.
    if not made.is_finite() or abs(made.adjusted()) > 15:
        return None
    return made


def as_text(figure: Decimal) -> str:
    """A decimal written the way the sheet takes it: no exponent, no trailing noughts, and no negative nought."""
    if figure == 0:
        return "0"
    return format(figure.normalize(), "f")


def add_up(one: Optional[str], other: Optional[str]) -> Optional[str]:
    """Two figures written as text, added; nothing when neither has one. **One missing is the other, not nought.**"""
    a = a_decimal(one) if one not in (None, "") else None
    b = a_decimal(other) if other not in (None, "") else None
    if a is None and b is None:
        return None
    return as_text((a or Decimal(0)) + (b or Decimal(0)))


def two_sales_of_one_row(first: Sale, second: Sale) -> Sale:
    """Two statements about ONE ledger row in one file, added together.

    Used when a line with no SKU (Amazon's shipping fee for an order) is found to belong to the one row its order has, and
    that row already has lines of its own in the same file.
    """
    from dataclasses import replace  # noqa: PLC0415 - kept beside its one use

    charges: Dict[str, str] = {}
    for one in CHARGE_IDS:
        both = add_up((first.charges or {}).get(one), (second.charges or {}).get(one))
        if both is not None:
            charges[one] = both
    return replace(
        first,
        settlement=add_up(first.settlement, second.settlement),
        charges=charges,
        notes=" ".join(sorted({*(first.notes or "").split(), *(second.notes or "").split()})) or None,
    )


def shared_by_value(sale: Sale, values: Dict[str, Optional[Decimal]]) -> Optional[Dict[str, Sale]]:
    """One order-level line (no SKU) cut into a share for each of the order's rows, in proportion to each row's sale value (D563).

    **THE SHARES ADD UP TO THE LINE EXACTLY: each is rounded to the paisa and the LAST row (by name) takes what is left**, so the
    order's total is counted once. Nothing is returned when a row has no sale value, or the values add to nothing: a share worked
    out from a guess is the thing this must never do, and the caller says the line instead.
    """
    if len(values) < 2 or any(v is None or v < 0 for v in values.values()):
        return None
    whole = sum(values.values(), Decimal(0))
    if whole <= 0:
        return None
    names = sorted(values)
    cent = Decimal("0.01")
    figures = {"settlement": a_decimal(sale.settlement) if sale.settlement is not None else None,
               **{one: a_decimal(f) for one, f in (sale.charges or {}).items()}}
    shares: Dict[str, Dict[str, Optional[Decimal]]] = {n: {} for n in names}
    for key, figure in figures.items():
        if figure is None:
            continue
        given = Decimal(0)
        for n in names[:-1]:
            shares[n][key] = (figure * values[n] / whole).quantize(cent)
            given += shares[n][key]
        shares[names[-1]][key] = figure - given
    return {
        n: replace(
            sale,
            settlement=None if shares[n].get("settlement") is None else as_text(shares[n]["settlement"]),
            charges={one: as_text(f) for one, f in shares[n].items() if one != "settlement"},
        )
        for n in names
    }


# ---------------------------------------------------------------- finding columns


def _where(columns: Sequence[str], name: str, *, starts: bool = False, after: Optional[int] = None) -> int:
    """The one place a column is, or a refusal saying what was found.

    **`after` IS FOR A NAME A FILE USES TWICE** (Meesho's two `Fixed Fee`s), taking the one past an anchor column. A name that
    is still not exactly one place is refused rather than picked from: which one is meant would be a coin toss in the money.
    """
    found = [
        at for at, one in enumerate(columns)
        if (one.startswith(name) if starts else one == name) and (after is None or at > after)
    ]
    if len(found) != 1:
        raise CannotRead(
            f"This payments file has {len(found)} columns called {name!r}"
            + (f" after the column {columns[after]!r}" if after is not None else "")
            + ", and the reading needs exactly one. Nothing was read, because a column that has moved "
            "would put a blank where a figure should be. It has: "
            + ", ".join(repr(c) for c in columns if c)
            + "."
        )
    return found[0]


def _the_refused(rows: Table) -> List[NotRead]:
    """The lines the table could not read (the wrong width), kept by name. **A line with money on it must not vanish unsaid.**"""
    return [NotRead(line=one.line, why=str(one)) for one in rows.refused]


def _cell(row: Row, at: int) -> str:
    return row.cells[at] if at < len(row.cells) else ""


# ---------------------------------------------------------------- one order line, collected


class _Lines:
    """What a file says about each (order, SKU), added up as the rows go by."""

    def __init__(self):
        self._settlement: Dict[Tuple[str, str], Optional[Decimal]] = {}
        self._charges: Dict[Tuple[str, str], Dict[str, Decimal]] = {}
        # **THE KEY OF EVERY NO-SKU FEE FOLDED INTO A ROW (D575)**: settlement id and line, so the ledger can tell a fee it already added.
        self._keys: Dict[Tuple[str, str], List[str]] = {}

    def states(self, key: Tuple[str, str]) -> bool:
        """Does this file already state money for that order and SKU?"""
        return key in self._settlement

    def put(self, key: Tuple[str, str], settlement: Optional[Decimal], charges: Dict[str, Decimal], fee_key: str = "") -> None:
        if settlement is None and not charges:
            return  # a line with nothing in it states nothing
        if fee_key:
            self._keys.setdefault(key, []).append(fee_key)
        if settlement is not None:
            self._settlement[key] = (self._settlement.get(key) or Decimal(0)) + settlement
        else:
            self._settlement.setdefault(key, None)
        held = self._charges.setdefault(key, {})
        for one, figure in charges.items():
            held[one] = held.get(one, Decimal(0)) + figure

    def _the_skuless_placed(self) -> None:
        """A line with no SKU (Amazon's shipping fee for an order) belongs to its order's one SKU, when the SAME FILE names exactly one.

        **PLACED HERE, WHERE THE FILE'S OWN LINES FOR THE ORDER ARE ALL IN HAND, and not later by guessing from the ledger.** Placed
        from the ledger -- "the order's only row" -- it put a whole order's shipping on one item whenever the other item's orders
        file had not arrived yet. With several SKUs in the file it cannot be said which item the fee is for, so it stays
        without one and `ledger.plan` says it.
        """
        for key in [k for k in self._settlement if k[1] == ""]:
            names = sorted({k[1] for k in self._settlement if k[0] == key[0] and k[1] != ""})
            if len(names) != 1:
                continue
            target = (key[0], names[0])
            settlement = self._settlement.pop(key)
            charges = self._charges.pop(key)
            keys = self._keys.pop(key, [])
            self.put(target, settlement, charges)
            self._keys.setdefault(target, []).extend(keys)

    def sales(self, platform: str, data_date: str) -> Tuple[Sale, ...]:
        self._the_skuless_placed()
        out: List[Sale] = []
        for key in sorted(self._settlement):
            settlement = self._settlement[key]
            out.append(Sale(
                platform=platform,
                order_id=key[0],
                sku=key[1],
                settlement=None if settlement is None else as_text(settlement),
                charges={one: as_text(figure) for one, figure in sorted(self._charges[key].items())},
                notes=" ".join(sorted(set(self._keys.get(key, [])))) or None,
                payments_on=data_date,
            ))
        return tuple(out)


def _taken(row: Row, places: Dict[str, Sequence[int]]) -> Dict[str, Decimal]:
    """The charges one row states, positive where money was taken. **The platform's sign, turned over.**"""
    out: Dict[str, Decimal] = {}
    for charge, spots in places.items():
        for at in spots:
            figure = a_decimal(_cell(row, at))
            if figure is not None:
                out[charge] = out.get(charge, Decimal(0)) - figure
    return out


# ---------------------------------------------------------------- Flipkart

# **WHICH OF FLIPKART'S COLUMNS IS WHICH CHARGE.** The platform's own names, exactly as the file spells them (one has two
# spaces in it). `Marketplace Fee`, `Taxes` and the `Bank Settlement Value` are sums of other columns and are never added in
# again: each would count a charge twice.
FLIPKART_CHARGES: Tuple[Tuple[str, str], ...] = (
    ("commission", "Commission (Rs.)"),
    ("fixedFee", "Fixed Fee  (Rs.)"),
    ("collectionFee", "Collection Fee (Rs.)"),
    ("shipping", "Shipping Fee (Rs.)"),
    ("returnShipping", "Reverse Shipping Fee (Rs.)"),
    ("otherServices", "Pick And Pack Fee (Rs.)"),
    ("otherServices", "No Cost Emi Fee Reimbursement(Rs.)"),
    ("otherServices", "Installation Fee (Rs.)"),
    ("otherServices", "Tech Visit Fee (Rs.)"),
    ("otherServices", "Uninstallation & Packaging Fee (Rs.)"),
    ("otherServices", "Customer Add-ons Amount Recovery (Rs.)"),
    ("otherServices", "Franchise Fee (Rs.)"),
    ("otherServices", "Shopsy Marketing Fee (Rs.)"),
    ("otherServices", "Protection Fund (Rs.)"),
    ("otherServicesTax", "GST on MP Fees (Rs.)"),
    ("tcs", "TCS (Rs.)"),
    ("tds", "TDS (Rs.)"),
    ("penalty", "Product Cancellation Fee (Rs.)"),
)
FLIPKART_ORDER_ID = "Order ID"
FLIPKART_SKU = "Seller SKU"
# **THE PRICE AND SHOPSY MARK OF ONE ITEM (R1313 B1, B4).** Only a price above nought says anything: a fee or return line states 0. The file's own
# `Item GST Rate (%)` is not read: it is 0.0 on every line of his files, so the rate comes from the listing's tax code (D2228).
FLIPKART_ITEM_ID = "Order item ID"
FLIPKART_PRICE = "Sale Amount (Rs.)"
FLIPKART_SHOPSY = "Shopsy Order"
# **A REPLACEMENT PIECE CAN BE IN THE PAYMENTS FILE AND IN NO ORDERS FILE (D3).** Flipkart marks its line; its order day, dispatch day and quantity are on it.
FLIPKART_NOTE, FLIPKART_REPLACEMENT = "Additional Information", "REPLACEMENT_ITEM"
FLIPKART_ORDERED, FLIPKART_SENT, FLIPKART_PIECES = "Order Date", "Dispatch Date", "Quantity"
# The settlement's heading carries its own formula after a line break, which the platform may reword; the start is the name.
FLIPKART_SETTLEMENT_STARTS = "Bank Settlement Value"
# **EACH FLIPKART PAYMENTS FILE IS ONE PAYOUT (PR1, A10), AND THE PAYOUT'S ID IS ITS NEFT ID.** An order's sale and its later return are paid in
# DIFFERENT payouts, each file carrying only its own lines for the order, so the ledger adds payouts up and needs this id to tell one it has
# already added. A file with no such column, or two, keeps the old behaviour (no key) rather than being refused.
FLIPKART_PAYOUT_ID = "NEFT ID"
PAYOUT_KEY = "fkpay:"
# **WHAT A PAYOUT ID LOOKS LIKE (PR1c finding 3):** eight or more characters with at least one digit, no spaces. The ledger reads these keys back out of the
# notes the seller also types in, so a word of his own (`pay:later`) must never be taken for a payout; a NEFT id that does not look like one is treated
# as no key (the line is then handled as an unkeyed line, which never changes a row summed from keyed payouts).
_PAYOUT_ID = re.compile(r"^(?=\S*\d)\S{8,}$")


def is_payout_key(token: str) -> bool:
    """Is this notes word a payout key this program wrote?"""
    return token.startswith(PAYOUT_KEY) and bool(_PAYOUT_ID.match(token[len(PAYOUT_KEY):]))


def _places(columns: Sequence[str], spec: Sequence[Tuple[str, str]], **how) -> Dict[str, List[int]]:
    out: Dict[str, List[int]] = {}
    for charge, name in spec:
        out.setdefault(charge, []).append(_where(columns, name, **how))
    return out


class _PayoutGroups:
    """The lines of a Flipkart file, one `_Lines` for each payout (its NEFT id), so an order paid in two payouts stays two lines (PR1c finding 6)."""

    def __init__(self):
        self._by_key: Dict[str, "_Lines"] = {}

    def put(self, key: Tuple[str, str], settlement: Optional[Decimal], charges: Dict[str, Decimal], payout_key: str = "") -> None:
        self._by_key.setdefault(payout_key, _Lines()).put(key, settlement, charges, payout_key)

    def states(self, key: Tuple[str, str]) -> bool:
        return any(group.states(key) for group in self._by_key.values())

    def put_on_what_states(self, key: Tuple[str, str], settlement: Optional[Decimal], charges: Dict[str, Decimal]) -> None:
        """A rebate has no payout of its own: it goes on the first payout (by key) that already states the order."""
        for payout_key in sorted(self._by_key):
            if self._by_key[payout_key].states(key):
                self._by_key[payout_key].put(key, settlement, charges)
                return

    def sales(self, platform: str, data_date: str) -> Tuple[Sale, ...]:
        # **A LINE WITH NO KEY STAYS APART AND GOES LAST (PR1c review):** the ledger then says it instead of adding it to a row summed from keyed payouts.
        # Folding it into a keyed payout of the same order would count its money twice if it comes back later under a payout of its own.
        order = sorted(k for k in self._by_key if k) + ([""] if "" in self._by_key else [])
        return tuple(sale for payout_key in order for sale in self._by_key[payout_key].sales(platform, data_date))


def _flipkart_rebates(lines: "_Lines", found) -> List[str]:
    """Flipkart's `MP Fee Rebate` sheet added to its orders: a fee given back is money paid and a charge negated. Returns what to say."""
    if isinstance(found, str):
        # **REFUSES THE FILE, like a moved column does**: said and carried on, the file would be marked read and the rebates lost.
        raise CannotRead(f"the {FLIPKART_REBATE_SHEET!r} sheet could not be read ({found}). Nothing in this file was read, so it is read again once mended.")
    columns = found.columns
    order_at = _where(columns, FLIPKART_ORDER_ID)
    sku_at = _where(columns, "SKU")
    paid_at = _where(columns, "Settlement Value (Rs.)")
    payout_at = [at for at, one in enumerate(columns) if one.strip() == FLIPKART_PAYOUT_ID] if len([1 for one in columns if one.strip() == FLIPKART_PAYOUT_ID]) == 1 else []
    said = []
    for row in found:
        order_id = _cell(row, order_at).strip()
        paid = a_decimal(_cell(row, paid_at))
        if paid is None:
            continue
        if order_id == "":
            said.append("rebate line(s) with no order id")
            continue
        key = (order_id, _unwrap_flipkart_sku(_cell(row, sku_at)))
        # **A REBATE IS PAID IN A PAYOUT OF ITS OWN (PR1c review): the sheet carries that payout's NEFT id, so with a valid one it is its own line under its
        # own key and the ledger ADDS it to the order, once.** Only a rebate with no usable id falls back to riding on a payout that states the order.
        rebate_id = "_".join(_cell(row, payout_at[0]).split()) if payout_at else ""
        if isinstance(lines, _PayoutGroups) and rebate_id and _PAYOUT_ID.match(rebate_id):
            lines.put(key, paid, {"otherServices": -paid}, PAYOUT_KEY + rebate_id)
            continue
        if not lines.states(key):
            # **A REBATE ADDS TO WHAT THIS FILE STATES FOR THE ORDER, AND ONLY THEN.** The rebate sheet is often for orders paid in an
            # earlier workbook; as a line of its own it would REPLACE that order's settlement and other charges (the newest statement
            # wins), turning a real figure into the rebate. So it is said, and the order's money is left as it is.
            said.append("rebate line(s) for an order this file does not otherwise state, left out so they cannot replace its money")
            continue
        (lines.put_on_what_states if isinstance(lines, _PayoutGroups) else lines.put)(key, paid, {"otherServices": -paid})
    return [f"{said.count(one)} {one}" for one in sorted(set(said))]


def _only_column(columns: Sequence[str], name: str) -> Optional[int]:
    found = [at for at, one in enumerate(columns) if one.strip() == name]
    return found[0] if len(found) == 1 else None


def _above_nought(row: Row, at: Optional[int]) -> Optional[str]:
    figure = None if at is None else a_decimal(_cell(row, at))
    return None if figure is None or figure <= 0 else as_text(figure)


def read_flipkart(rows: Table, data_date: str, extras: Optional[Dict[str, object]] = None) -> WhatWasPaid:
    columns = rows.columns
    order_at = _where(columns, FLIPKART_ORDER_ID)
    sku_at = _where(columns, FLIPKART_SKU)
    paid_at = _where(columns, FLIPKART_SETTLEMENT_STARTS, starts=True)
    places = _places(columns, FLIPKART_CHARGES)
    payout_at = [at for at, one in enumerate(columns) if one.strip() == FLIPKART_PAYOUT_ID]

    item_at, price_at, shopsy_at = (_only_column(columns, one) for one in (FLIPKART_ITEM_ID, FLIPKART_PRICE, FLIPKART_SHOPSY))
    note_at, on_at, sent_at, qty_at = (_only_column(columns, one) for one in (FLIPKART_NOTE, FLIPKART_ORDERED, FLIPKART_SENT, FLIPKART_PIECES))
    paid_items: List[Paid] = []
    lines = _PayoutGroups()
    not_read = _the_refused(rows)
    nameless_money = 0
    for row in rows:
        order_id = _cell(row, order_at).strip()
        paid = a_decimal(_cell(row, paid_at))
        charges = _taken(row, places)
        if order_id == "":
            # The sub-header row under the column names has no order and no figure, and is not a refusal. A line that has
            # money and no order is said.
            if paid is not None or charges:
                nameless_money += 1
            continue
        item = "" if item_at is None else _cell(row, item_at).strip().upper().replace("OI:", "")
        price = _above_nought(row, price_at)
        shopsy = "" if shopsy_at is None else _cell(row, shopsy_at).strip().lower()
        shopsy = shopsy if shopsy in ("yes", "no") else None
        replacement = note_at is not None and _cell(row, note_at).strip() == FLIPKART_REPLACEMENT
        on = qty = None
        if replacement:
            # A piece that never left takes nothing off the shelf: its row has no day until a line states a dispatch day, and no day is not counted.
            if on_at is not None and sent_at is not None and the_day_in(_cell(row, sent_at).strip()):
                on = the_day_in(_cell(row, on_at).strip())
            many = _above_nought(row, qty_at)
            qty = None if many is None else many.partition(".")[0]
        if item and (price or shopsy or replacement):
            paid_items.append(Paid(order_id, _unwrap_flipkart_sku(_cell(row, sku_at)), f"OI:{item}", price, shopsy, paid is not None and paid < 0, replacement, on, qty))
        payout = "_".join(_cell(row, payout_at[0]).split()) if len(payout_at) == 1 else ""
        lines.put((order_id, _unwrap_flipkart_sku(_cell(row, sku_at))), paid, charges, PAYOUT_KEY + payout if payout and _PAYOUT_ID.match(payout) else "")

    aside: List[str] = []
    missing = [name for name, at in ((FLIPKART_ITEM_ID, item_at), (FLIPKART_PRICE, price_at), (FLIPKART_SHOPSY, shopsy_at)) if at is None]
    if missing:
        aside.append(f"no single column {', '.join(repr(one) for one in missing)}, so the paid price or Shopsy mark was not read from it")
    if nameless_money:
        aside.append(f"{nameless_money} lines with money in them and no order id")
    for name, found in (extras or {}).items():
        if name == FLIPKART_REBATE_SHEET:
            aside += _flipkart_rebates(lines, found)
        else:
            said = _lines_stating_money(name, found, lambda one: one.strip().lower().startswith("settlement value"))
            if said:
                aside.append(said)
    return WhatWasPaid(FLIPKART, lines.sales(FLIPKART, data_date), tuple(not_read), tuple(aside), paid=tuple(paid_items))


# ---------------------------------------------------------------- Meesho

# **MEESHO'S DEDUCTIONS BLOCK.** Meesho uses some names twice -- once among the revenue columns and once among the deductions --
# so these are read only AFTER the commission column, which opens the deductions. Whether the revenue block's copies of the first
# `Fixed Fee` and of `Warehousing fee (inc Gst)` are money charged or only the working behind it is not something his sample shows
# (every one of them is nought in it), so they are NOT read: a blank is honest, a guess in the money is not. **The two `Return
# premium` columns are the exception and ARE read (MEESHO_RETURN_PREMIUM)**: they have no copy in the deductions block, so nothing
# is counted twice, and Control asked for them.
MEESHO_ANCHOR = "Meesho Commission (Incl. GST)"
MEESHO_AFTER_THE_ANCHOR: Tuple[Tuple[str, str], ...] = (
    ("commission", MEESHO_ANCHOR),
    ("otherServices", "Meesho gold platform fee (Incl. GST)"),
    ("otherServices", "Meesho mall platform fee (Incl. GST)"),
    ("fixedFee", "Fixed Fee (Incl. GST)"),
    ("warehousing", "Warehousing fee (Incl. GST)"),
    ("returnShipping", "Return Shipping Charge (Incl. GST)"),
    ("shipping", "Shipping Charge (Incl. GST)"),
    ("otherServices", "Net Other Support Service Charges (Excl. GST)"),
    ("otherServicesTax", "GST on Net Other Support Service Charges"),
    ("tcs", "TCS"),
    ("tds", "TDS"),
)
MEESHO_ORDER_ID = "Sub Order No"
MEESHO_SKU = "Supplier SKU"
MEESHO_SETTLEMENT = "Final Settlement Amount"
# **MEESHO'S RETURN PREMIUM (job 15 c):** two columns in the revenue block, each named exactly once in the file. Both are in Meesho's own
# settlement formula (read off the sample's formula row), so each is money that belongs on the order, and it is read like every other
# charge: the platform's sign, turned over. **His sample has nought in both, so the sign is the platform's usual, not one seen.**
MEESHO_RETURN_PREMIUM: Tuple[Tuple[str, str], ...] = (
    ("returnPremium", "Return premium (incl GST)"),
    ("returnPremium", "Return premium (incl GST) of Return"),
)

# **THE OTHER SHEETS OF A PAYMENTS WORKBOOK (job 15 c).** Each has group names on row 1 and column names on row 2, like the orders sheet.
EXTRA_HEADER_ROW = 2
# Flipkart's `MP Fee Rebate` names an order and an item: a marketplace fee given back for it. It is added to that order's settlement and,
# as a fee returned, to its other charges as a negative.
FLIPKART_REBATE_SHEET = "MP Fee Rebate"
# Every other Flipkart sheet carrying money names no order (a claim, a fine, a storage fee, an ad top-up, a tax recovery). Said by kind,
# counted by the lines that state a figure under the sheet's `Settlement Value` column. **COUNTS ONLY, never the amounts**: this goes
# in a log, and what he was fined is in the file.
FLIPKART_SHEETS_WITH_NO_ORDER = (
    "Non_Order_SPF", "Storage_Recall", "Value Added Services", "Support Services Services", "Fines", "Google Ads Services",
    "Review Accelerator Services", "Insight Subscription Services", "Ads", "TCS_Recovery", "TDS",
)
# Meesho's three money sheets that are not about one order, and the column whose figure makes a line a line.
MEESHO_SHEETS_WITH_NO_ORDER = {
    "Ads Cost": "Total Ads Cost",
    "Referral Payments": "Net Referral Amount",
    "Compensation and Recovery": "Amount (inc GST) INR",
}


def other_sheets_of(platform: str) -> Tuple[str, ...]:
    """The sheets besides the orders sheet that this reads, by name. None for Amazon, whose file is one report."""
    key = (platform or "").strip().lower()
    if key == FLIPKART:
        return (FLIPKART_REBATE_SHEET,) + FLIPKART_SHEETS_WITH_NO_ORDER
    if key == MEESHO:
        return tuple(MEESHO_SHEETS_WITH_NO_ORDER)
    return ()


def _lines_stating_money(name: str, found, amount_test: Callable[[str], bool]) -> Optional[str]:
    """One sentence about a sheet that belongs to no sale, or nothing when it holds no line with a figure.

    `found` is the sheet read as a table, or the words saying why it could not be read -- which is said too, since a sheet whose
    columns moved may be holding money.
    """
    if isinstance(found, str):
        return f"the {name!r} sheet could not be read ({found}), so any money in it is not counted"
    amounts = [at for at, one in enumerate(found.columns) if amount_test(one)]
    if len(amounts) != 1:
        return (
            f"the {name!r} sheet has {len(amounts)} columns that could state its money, so its lines could not be counted"
        )
    count = sum(1 for row in found if a_decimal(_cell(row, amounts[0])) is not None)
    if not count:
        return None
    return f"{count} line(s) in the {name!r} sheet, which belong to no sale"


def read_meesho(rows: Table, data_date: str, extras: Optional[Dict[str, object]] = None) -> WhatWasPaid:
    columns = rows.columns
    order_at = _where(columns, MEESHO_ORDER_ID)
    sku_at = _where(columns, MEESHO_SKU)
    paid_at = _where(columns, MEESHO_SETTLEMENT)
    anchor = _where(columns, MEESHO_ANCHOR)
    places: Dict[str, List[int]] = {}
    for charge, name in MEESHO_AFTER_THE_ANCHOR:
        at = anchor if name == MEESHO_ANCHOR else _where(columns, name, after=anchor)
        places.setdefault(charge, []).append(at)
    for charge, name in MEESHO_RETURN_PREMIUM:
        places.setdefault(charge, []).append(_where(columns, name))

    status_at = [at for at, one in enumerate(columns) if one.strip() == MEESHO_LIVE_STATUS]
    became: Dict[Tuple[str, str], str] = {}
    lines = _Lines()
    nameless_money = 0
    for row in rows:
        order_id = _cell(row, order_at).strip()
        paid = a_decimal(_cell(row, paid_at))
        charges = _taken(row, places)
        if order_id == "":
            if paid is not None or charges:
                nameless_money += 1
            continue
        key = (order_id, _cell(row, sku_at).strip())
        lines.put(key, paid, charges)
        word = MEESHO_STATUS_MEANS.get(_cell(row, status_at[0]).strip().lower()) if len(status_at) == 1 else None
        # A sub-order with a line that came back has come back, whatever its other lines say.
        if word and became.get(key) != CAME_BACK:
            became[key] = word

    aside: List[str] = []
    if nameless_money:
        aside.append(f"{nameless_money} lines with money in them and no order id")
    for name, found in (extras or {}).items():
        wanted = MEESHO_SHEETS_WITH_NO_ORDER[name]
        said = _lines_stating_money(name, found, lambda one, wanted=wanted: one.strip() == wanted)
        if said:
            aside.append(said)
    paid_sales = tuple(replace(one, what_happened=became.get((one.order_id, one.sku))) for one in lines.sales(MEESHO, data_date))
    return WhatWasPaid(MEESHO, paid_sales, tuple(_the_refused(rows)), tuple(aside))


# ---------------------------------------------------------------- Amazon

# **AMAZON'S OWN DEFINITIONS, from the block at the top of its file:** `selling fees` are the variable closing fees and referral
# fees; `other transaction fees` are shipping chargebacks, shipping holdbacks and sales tax collection fees; `other` is non-order
# transaction amounts. So selling fees are the commission, and the shipping chargebacks are shipping. `fba fees` are fulfilment
# fees and go to other services, as `other` does. The three TCS columns are one tax and are added.
AMAZON_CHARGES: Tuple[Tuple[str, str], ...] = (
    ("commission", "selling fees"),
    ("shipping", "other transaction fees"),
    ("otherServices", "fba fees"),
    ("otherServices", "other"),
    ("tcs", "TCS-CGST"),
    ("tcs", "TCS-SGST"),
    ("tcs", "TCS-IGST"),
    ("tds", "TDS (Section 194-O)"),
)
AMAZON_ORDER_ID = "order id"
AMAZON_SKU = "Sku"
AMAZON_KIND = "type"
AMAZON_TOTAL = "total"
AMAZON_STATUS = "Transaction Status"
AMAZON_RELEASED = "released"


def read_amazon(rows: Table, data_date: str, extras: Optional[Dict[str, object]] = None) -> WhatWasPaid:
    columns = rows.columns
    order_at = _where(columns, AMAZON_ORDER_ID)
    sku_at = _where(columns, AMAZON_SKU)
    kind_at = _where(columns, AMAZON_KIND)
    total_at = _where(columns, AMAZON_TOTAL)
    status_at = _where(columns, AMAZON_STATUS)
    places = _places(columns, AMAZON_CHARGES)

    lines = _Lines()
    no_order: Dict[str, int] = {}
    not_yet: Dict[str, int] = {}
    unreadable: List[str] = []
    seen: Dict[str, int] = {}
    for row in rows:
        kind = _cell(row, kind_at).strip() or "unnamed"
        order_id = _cell(row, order_at).strip()
        if order_id == "":
            no_order[kind] = no_order.get(kind, 0) + 1
            continue
        status = _cell(row, status_at).strip()
        if status.lower() != AMAZON_RELEASED:
            # **MONEY AMAZON HAS NOT RELEASED IS NOT MONEY HE HAS BEEN PAID.** A later file says it again once it is released,
            # and the newest statement wins.
            word = status or "no status"
            not_yet[word] = not_yet.get(word, 0) + 1
            continue
        # **A MONEY CELL THAT IS NOT A FIGURE IS SAID, WITH ITS ORDER AND ITS OWN TEXT, never dropped as if it were blank (D575, Rule 29).**
        for at in [total_at] + [spot for spots in places.values() for spot in spots]:
            if _cell(row, at).strip() and a_decimal(_cell(row, at)) is None:
                unreadable.append(f"unreadable charge {order_id}: {_cell(row, at).strip()!r}")
        sku = _cell(row, sku_at).strip()
        fee_key = ""
        if sku == "":
            # **A NO-SKU FEE IS KEYED BY THE LINE'S OWN FIELDS (D581 item 2, D575)**, never by its place in the file or the file's name, so the
            # same file read twice, or downloaded again under another day, gives the same key and the ledger adds the fee once. Two lines
            # that are identical in every field are two fees, told apart by how many came before.
            own = "|".join(cell.strip() for cell in row.cells)
            seen[own] = seen.get(own, 0) + 1
            fee_key = f"fee:dr:{hashlib.sha1(own.encode('utf-8')).hexdigest()[:12]}:{seen[own]}"
        lines.put((order_id, sku), a_decimal(_cell(row, total_at)), _taken(row, places), fee_key)

    aside: List[str] = list(unreadable)
    for kind, count in sorted(no_order.items()):
        aside.append(f"{count} {kind!r} lines with no order id, which belong to no sale")
    for word, count in sorted(not_yet.items()):
        aside.append(f"{count} lines the platform marks {word!r} rather than released, left for a later file")
    return WhatWasPaid(AMAZON, lines.sales(AMAZON, data_date), tuple(_the_refused(rows)), tuple(aside))


# ---------------------------------------------------------------- Amazon's settlement file (job 18)

# **THE FILE AMAZON ITSELF SCHEDULES AND THE RUN FETCHES.** One line per money line: an order, a SKU, what kind of money
# (`amount-type`), which one (`amount-description`) and how much (`amount`). Amazon's own page lists its 24 columns; his real file of
# 2026-09-08 carries exactly those. Every amount in it is money that was settled, so there is no "released" test as the Date Range
# Transaction report needs. The sale's settlement is every amount on it added; the charges are picked out by what Amazon calls them.
V2_ORDER_ID = "order-id"
V2_SKU = "sku"
V2_KIND = "transaction-type"
V2_AMOUNT_TYPE = "amount-type"
V2_DESCRIPTION = "amount-description"
V2_AMOUNT = "amount"
V2_SETTLEMENT_ID = "settlement-id"

# What is the sale itself, never a charge: the price and its tax, and a promotion's rebate.
V2_NOT_CHARGES = ("itemprice", "promotion")


def _v2_charge(amount_type: str, description: str) -> Optional[str]:
    """Which charge a settlement line is, or nothing when it is the sale itself.

    **A KIND NOBODY HERE HAS A NAME FOR IS A CHARGE UNDER OTHER SERVICES, never dropped**: the money is in the settlement either
    way, and the line is said in the summary so it can be given a name later.
    """
    kind, said = amount_type.strip().lower(), description.strip().lower()
    if kind in V2_NOT_CHARGES:
        return None
    if kind == "itemtcs" or said.startswith("tcs"):
        return "tcs"
    # GST on a fee or on the postage is Amazon's tax on its own fees, whichever fee it is on.
    # (`MFNPostagePurchaseCompleteIGST` has no space before its tax, so it is the ending that is looked at.)
    if said.endswith(("igst", "cgst", "sgst", "utgst")) or said.endswith(" gst"):
        return "otherServicesTax"
    if kind == "itemtds" or said.startswith("tds") or "194-o" in said:
        return "tds"
    if "fixed closing" in said:
        return "fixedFee"
    if "commission" in said or "referral" in said or "variable closing" in said:
        return "commission"
    if kind == "other-transaction" and ("easy ship" in said or "postage" in said or "shipping" in said):
        return "shipping"
    return "otherServices"


def read_amazon_settlement(rows: Table, data_date: str, extras: Optional[Dict[str, object]] = None) -> WhatWasPaid:
    columns = rows.columns
    order_at = _where(columns, V2_ORDER_ID)
    sku_at = _where(columns, V2_SKU)
    kind_at = _where(columns, V2_KIND)
    type_at = _where(columns, V2_AMOUNT_TYPE)
    desc_at = _where(columns, V2_DESCRIPTION)
    amount_at = _where(columns, V2_AMOUNT)
    id_at = _where(columns, V2_SETTLEMENT_ID)

    lines = _Lines()
    ids: set = set()
    no_order: Dict[str, int] = {}
    unnamed: Dict[str, int] = {}
    unreadable: List[str] = []
    for line_no, row in enumerate(rows, start=1):
        if _cell(row, id_at).strip():
            ids.add(_cell(row, id_at).strip())
        amount = a_decimal(_cell(row, amount_at))
        order_id = _cell(row, order_at).strip()
        amount_type = _cell(row, type_at).strip()
        description = _cell(row, desc_at).strip()
        if amount is None and _cell(row, amount_at).strip():
            # **A MONEY CELL THAT IS NOT A FIGURE IS SAID, WITH ITS ORDER AND ITS OWN TEXT, never dropped as if it were blank (D574 item 5,
            # Rule 29)** -- whether or not the line has an order id.
            unreadable.append(f"unreadable charge {order_id or '(no order id)'}: {_cell(row, amount_at).strip()!r}")
            continue
        if order_id == "":
            # The settlement's own first line (its total, no amount) states nothing; any other line with no order is money that
            # belongs to no sale, said by what Amazon calls it.
            if amount is not None:
                named = amount_type or _cell(row, kind_at).strip() or "unnamed"
                no_order[named] = no_order.get(named, 0) + 1
            continue
        charge = _v2_charge(amount_type, description)
        charges: Dict[str, Decimal] = {}
        if charge is not None and amount is not None:
            charges[charge] = -amount
            if charge == "otherServices" and amount_type.lower() not in ("itemfees",) and not description.lower().startswith("fba"):
                unnamed[f"{amount_type} / {description}"] = unnamed.get(f"{amount_type} / {description}", 0) + 1
        sku = _cell(row, sku_at).strip()
        lines.put((order_id, sku), amount, charges, "" if sku else f"fee:{_cell(row, id_at).strip()}:{line_no}")

    aside: List[str] = list(unreadable)
    for named, count in sorted(no_order.items()):
        aside.append(f"{count} {named!r} lines with no order id, which belong to no sale")
    for named, count in sorted(unnamed.items()):
        aside.append(f"{count} {named!r} lines Amazon names in a way nobody here has a name for, taken as other services")
    # A file that names no settlement, or says it holds several, cannot be told from another settlement, so it carries no id and is
    # read on its own (`add_settlements` refuses to sum it with others).
    only = next(iter(ids)) if len(ids) == 1 else ""
    return WhatWasPaid(AMAZON, lines.sales(AMAZON, data_date), tuple(_the_refused(rows)), tuple(aside), only)


def add_settlements(parts: Sequence[Tuple[str, str, WhatWasPaid]]) -> WhatWasPaid:
    """Several of Amazon's settlement files, one per settlement, made into what the seller was paid for each order in all of them.

    **SETTLEMENTS ARE SEPARATE PERIODS, NOT RE-DOWNLOADS (Control's ruling).** A sale in one and its refund in a later one are both the
    order's money, so the order's net is the sum. **Two files of ONE settlement-id are one statement**, and the newest (by its day,
    then its name) is the one that stands. Each part is `(day, name, what it paid)`. The result is dated by the newest day it holds.
    """
    newest: Dict[str, Tuple[str, str, WhatWasPaid]] = {}
    for day, name, paid in parts:
        if not paid.settlement_id:
            raise CannotRead(
                f"{name} does not name exactly one settlement, so it cannot be told from the other settlement files and summed with "
                "them. Nothing was read, because leaving it out would put a wrong figure on every order it holds."
            )
        held = newest.get(paid.settlement_id)
        if held is None or (day, name) > (held[0], held[1]):
            newest[paid.settlement_id] = (day, name, paid)
    ordered = sorted(newest.values(), key=lambda one: (one[0], one[1]))
    day = ordered[-1][0]
    by_row: Dict[Tuple[str, str], Sale] = {}
    aside: List[str] = []
    for _, _, paid in ordered:
        for sale in paid.sales:
            key = (sale.order_id, sale.sku)
            by_row[key] = sale if key not in by_row else two_sales_of_one_row(by_row[key], sale)
        aside.extend(one for one in paid.set_aside if one not in aside)
    from dataclasses import replace  # noqa: PLC0415 - kept beside its one use

    sales = tuple(replace(by_row[key], payments_on=day) for key in sorted(by_row))
    return WhatWasPaid(AMAZON, sales, (), tuple(aside), "")


def read_amazon_either(rows: Table, data_date: str, extras: Optional[Dict[str, object]] = None) -> WhatWasPaid:
    """Amazon's payments: the settlement file by its own columns, else the Date Range Transaction report as before."""
    if V2_AMOUNT_TYPE in rows.columns and V2_ORDER_ID in rows.columns:
        return read_amazon_settlement(rows, data_date, extras)
    return read_amazon(rows, data_date, extras)


# ---------------------------------------------------------------- the one door

READERS: Dict[str, Callable[..., WhatWasPaid]] = {
    AMAZON: read_amazon_either,
    FLIPKART: read_flipkart,
    MEESHO: read_meesho,
}


def read_payments(rows: Table, platform: str, data_date: str, extras: Optional[Dict[str, object]] = None) -> WhatWasPaid:
    """A payments file's rows, turned into what was paid on each order.

    **THE FILE'S DAY IS REFUSED IF IT IS NOT A DAY**, exactly as `orders.read_orders` refuses it: it goes into `paymentsOn`,
    which decides whether an older file may put its figure over a newer one.
    """
    if the_day_in(data_date) != data_date:
        raise CannotRead(
            f"{data_date!r} is not a day this can read, so nothing in this file was read. The marker saying which day's "
            "file wrote a row decides whether an older file may put its figure back over a newer one."
        )
    reader = READERS.get((platform or "").strip().lower())
    if reader is None:
        raise CannotRead(
            f"Nothing here knows how to read {platform!r}'s payments. It knows: " + ", ".join(sorted(READERS)) + "."
        )
    return reader(rows, data_date, extras)


# ---------------------------------------------------------------- a file to ask a question with

A_DAY_TO_ASK_WITH = "0001-01-02"


def the_columns_a_file_of(platform: str) -> Tuple[str, ...]:
    """Every column a payments file of that platform must have, in an order the reader can read. Asked of the reader's own lists."""
    key = (platform or "").strip().lower()
    if key == FLIPKART:
        return (FLIPKART_ORDER_ID, FLIPKART_SKU, FLIPKART_SETTLEMENT_STARTS + " (Rs.)", FLIPKART_ITEM_ID, FLIPKART_PRICE, FLIPKART_SHOPSY) + tuple(
            name for _, name in FLIPKART_CHARGES
        )
    if key == MEESHO:
        return (MEESHO_ORDER_ID, MEESHO_SKU, MEESHO_SETTLEMENT) + tuple(
            name for _, name in MEESHO_RETURN_PREMIUM
        ) + tuple(name for _, name in MEESHO_AFTER_THE_ANCHOR)
    if key == AMAZON:
        return (AMAZON_ORDER_ID, AMAZON_SKU, AMAZON_KIND, AMAZON_TOTAL, AMAZON_STATUS) + tuple(
            name for _, name in AMAZON_CHARGES
        )
    raise CannotRead(f"Nothing here knows {platform!r}'s payments.")


def a_table_to_ask_with(platform: str) -> Table:
    """A one-line payments table built out of the reader's own column names, for driving the reader without a file.

    **NOTHING HERE SPELLS A COLUMN.** The names come from the lists the reader itself reads by, so a platform whose file changes
    shape changes this with it. It is the same idea as the one-row orders file `reading.would_a_file_say_which_day_it_is` makes.
    """
    from table import where_each_column_is  # noqa: PLC0415 - kept beside its one use

    names = the_columns_a_file_of(platform)
    where, ambiguous = where_each_column_is(names)
    said = {
        FLIPKART_ORDER_ID: "asking-whether-a-file-says-which-day-it-is",
        MEESHO_ORDER_ID: "asking-whether-a-file-says-which-day-it-is",
        AMAZON_ORDER_ID: "asking-whether-a-file-says-which-day-it-is",
        AMAZON_STATUS: "Released",
        AMAZON_KIND: "Order",
    }
    cells = tuple(
        said.get(name, "") if name in said
        else ("1" if name in (MEESHO_SETTLEMENT, AMAZON_TOTAL) or name.startswith(FLIPKART_SETTLEMENT_STARTS) else "")
        for name in names
    )
    return Table(columns=tuple(names), rows=(Row(line=2, cells=cells, _where=where, _ambiguous=ambiguous),))
