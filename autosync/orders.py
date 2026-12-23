"""Which of a platform's own columns is the SKU, the quantity, the money.

**THIS IS THE ONLY FILE THAT KNOWS WHAT MEESHO, FLIPKART AND AMAZON CALL THINGS.**
Above it, a sale is a sale (`sales.py`). Below it, a file is rows (`table.py`,
`sheet.py`). One word for one thing, said once, so a seller comparing two
platforms is comparing like with like -- and so a renamed column is one entry
changed here and nothing else.

**EVERY COLUMN NAME BELOW WAS READ OFF HIS OWN FILES on 2026-09-02**, not off a
description of them: 46 real Amazon orders, a real Meesho orders file, a real
Flipkart orders file of 39 columns and 63 rows.

---

**THE THING TO KNOW BEFORE ANYTHING ELSE: FLIPKART'S ORDERS FILE HAS NO MONEY IN
IT.** Thirty-nine columns and **not one of them is an amount** -- no price, no
GMV, no settlement. Counted, not assumed. So a Flipkart sale is read with its
money left BLANK, which `sales.py` writes as blank, which means exactly what it
should: *nobody has worked this out yet.* The figure arrives later, from the
payments file, as a second statement about the same sale.

**That is why blank and nought had to be different things** before this file
could be written at all. The reference blanked a real nought; here a real nought
is a nought and a blank is an open question, and Flipkart's orders are the reason
it matters.

---

**WHAT EACH PLATFORM CALLS THINGS, side by side:**

|                | Meesho                | Flipkart          | Amazon             |
|----------------|-----------------------|-------------------|--------------------|
| the file       | `.csv`, comma         | `.xlsx`, "Orders" | tab-separated      |
| the order      | `Sub Order No`        | `order_id`        | `amazon-order-id`  |
| the SKU        | `SKU`                 | `sku`             | `sku`              |
| how many       | `Quantity`            | `quantity`        | `quantity`         |
| the money      | `Supplier Discounted Price (Incl GST and Commision)` | **none** | `item-price` |
| the day        | `Order Date`          | `order_date`      | `purchase-date`    |
| their word     | `Reason for Credit Entry` | `order_item_status` | `order-status` |

**Meesho's own spelling of "Commision" is kept exactly as Meesho writes it.**
Correcting it here would look right and match nothing.

---

**THREE RULES ABOUT GETTING IT WRONG:**

1. **A MOVED COLUMN STOPS THE WHOLE FILE, once, by name.** Checked against the
   header before a single row is read -- not per row, or a Flipkart rename
   produces one identical complaint sixty-three times and buries the one fact
   that matters.
2. **A ROW THAT CANNOT BE READ IS REFUSED BY NAME, AND THE REST ARE READ.** A
   quantity that is not a number, a date nobody can parse, an order with no
   number: that row is kept aside with its line number and what it said, and the
   other sixty-two still become sales. **One bad cell must never lose the file.**
3. **A DATE IS NEVER GUESSED AT.** All three of these files write their day
   leading with the year, so a day is read from the front and REFUSED if it is
   not there. Amazon's SETTLEMENT file writes `26.08.2026` -- day first, with
   dots -- and read the other way round `01.09.2026` becomes 9 January instead of
   1 September. **Nothing here will ever be asked to guess between them**, and a
   shape it does not recognise stops that row rather than dating it wrong.

---

**AND ONE THING WITH NOWHERE TO GO, SAID OUT LOUD RATHER THAN INVENTED AROUND.**

Every one of these files carries the platform's own word for what happened --
`SHIPPED`, `CANCELLED`, `READY_TO_SHIP`, `Pending`. Counted on his real August
Meesho files: 209 shipped, 42 **cancelled**, 37 ready to ship, 5 on hold, 4
delivered.

**Kartaan's ledger has no column for it.** That is deliberate on the ERP's side
-- `sheet-store.js` says so in as many words: *"The reference asked this of a
platform status -- Delivered, RTO, Cancelled -- and Kartaan does not store one."*

So there are three ways to go and **all three are his to choose**, not mine:

- put the platform's word in `notes` -- **REJECTED here without asking**, because
  `notes` is the seller's own typing and D136 forbids the run touching what the
  seller decided. It would quietly overwrite them.
- drop cancelled rows -- **REJECTED here without asking**, because a file is a
  report of how things stand: a sale that arrives today and is cancelled tomorrow
  must be CORRECTED tomorrow, and a dropped row corrects nothing. The sale would
  stand for ever.
- add a column for it, which changes the contract the ERP and this file are
  pinned to, on both sides.

**HE HAS SAID (job 37, 2026-10-03 15:3x): TWO COLUMNS -- Kartaan's own plain word to
read, and the platform's own word kept exactly as sent.** The platform's word is
written now, to the ledger's existing `status` column, exactly as it came. Kartaan's
own plain word needs a column the ERP's list does not have yet, so it waits for the
ERP to add it -- the two lists are pinned to each other and cannot move one at a time.
Every row is still read faithfully, cancelled ones included, and the platform's word is
also counted in what a read says out loud.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional, Sequence, Tuple

from sales import Sale
from table import CannotRead, Table

MEESHO = "meesho"
FLIPKART = "flipkart"
AMAZON = "amazon"

# A day, at the front of whatever else the platform wrote after it. All three
# orders files lead with the year; nothing else is accepted, and nothing is
# guessed at.
A_DAY_AT_THE_FRONT = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


@dataclass(frozen=True)
class NotRead:
    """One row that could not be turned into a sale, kept by name."""

    line: int
    why: str

    def __str__(self) -> str:
        return f"line {self.line}: {self.why}"


@dataclass(frozen=True)
class WhatWasRead:
    """What a file turned into: the sales, and what would not read.

    Two rows of one file naming one sale collapse to one row, exactly as the
    second reading of the whole file collapses onto the first (D126). Two ITEMS
    of one order and SKU are two sales (D1616): `ledger.py` names them.
    """

    platform: str
    sales: Tuple[Sale, ...]
    not_read: Tuple[NotRead, ...] = ()
    their_words: Tuple[Tuple[str, int], ...] = ()

    def says(self) -> str:
        """One line for the run log.

        **THE COUNTS ARE SAID EVEN WHEN THEY ARE NOUGHT.** A sentence that
        mentions bad rows only when there are some makes a clean read and a read
        nobody checked look identical.
        """
        said = (
            f"{self.platform}: {len(self.sales)} sales read, "
            f"{len(self.not_read)} rows could not be read"
        )
        if self.their_words:
            said += "; the platform said " + ", ".join(
                f"{word} x{count}" for word, count in self.their_words
            )
        return said


def the_day_in(said: str) -> Optional[str]:
    """The day at the front of what a platform wrote, or nothing at all.

    **NOTHING IS GUESSED AT.** `26.08.2026` and `08/26/2026` both come back as
    nothing, and the row that held them is refused by name -- rather than being
    dated eight months wrong and looking perfectly fine on a screen.
    """
    found = A_DAY_AT_THE_FRONT.match((said or "").strip())
    if not found:
        return None
    try:
        return date(int(found.group(1)), int(found.group(2)), int(found.group(3))).isoformat()
    except ValueError:
        # A real shape holding an impossible day -- 2026-02-31. Refused, not
        # rounded to the end of the month by something being helpful.
        return None


# **AMAZON WRITES THE PURCHASE TIME WITH ITS OWN OFFSET** (`2026-10-12T21:17:27+00:00`, every one of his 19 real rows of run #19).
# Amazon's docs state no time zone for this column, so the offset written in the cell is the only authority and is the one used.
# The seller's day is the India day; India has no summer time, so a fixed +05:30 is exact (nothing to look up, nothing to go stale).
INDIA = timezone(timedelta(hours=5, minutes=30))
A_TIME_WITH_ITS_OFFSET = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})$"
)


def the_day_in_india(said: str) -> Optional[str]:
    """The India day of a time written with its offset, or nothing at all.

    **A TIME WITH NO OFFSET IS REFUSED, NOT TAKEN AS INDIA'S OR AS UTC.** Either would be a guess, and a guess here is a sale
    dated a day wrong while looking perfectly fine. A bare day (no time) is refused for the same reason: it cannot be moved.
    """
    found = A_TIME_WITH_ITS_OFFSET.match((said or "").strip())
    if not found:
        return None
    year, month, day, hour, minute, second, offset = found.groups()
    try:
        if offset == "Z":
            zone = timezone.utc
        else:
            sign = -1 if offset[0] == "-" else 1
            digits = offset[1:].replace(":", "")
            zone = timezone(sign * timedelta(hours=int(digits[:2]), minutes=int(digits[2:])))
        moment = datetime(int(year), int(month), int(day), int(hour), int(minute), int(second or 0), tzinfo=zone)
    except ValueError:
        return None
    return moment.astimezone(INDIA).date().isoformat()


def a_figure(said: str) -> Optional[str]:
    """A figure as the platform wrote it, or nothing when it is not one.

    **HANDED ON AS TEXT, exactly as it arrived.** Turning `349.0` into a Python
    number and back again is a rounding nobody asked for; the sheet takes text
    and the ERP turns it back when it reads it.

    **A BLANK IS NOTHING, NOT NOUGHT.** Amazon leaves `shipping-price` empty on
    every one of his real rows -- read as 0 that would state a fact nobody has.
    """
    text = (said or "").strip()
    if text == "":
        return None
    try:
        float(text)
    except ValueError:
        return None
    return text


def _unwrap_flipkart_sku(said: str) -> str:
    """`\"\"\"SKU:DJ 14 Bahubali\"\"\"` -> `DJ 14 Bahubali`.

    **EVERY ONE OF HIS 63 REAL FLIPKART ROWS IS WRAPPED LIKE THIS** -- counted,
    not assumed. The wrapper is the file format's, not the seller's: the SKU on
    his listing is `DJ 14 Bahubali`, and left wrapped it matches no product he
    has.

    **THIS IS UNWRAPPING, NOT TIDYING, and the difference is a rule.** The
    register already carries the fault: *"A tidy-up map sat inside an identity
    lookup. Order SKUs were rewritten before matching Product Master, so 17 of 39
    mapped SKUs could never match."* So nothing here changes case, spacing inside
    the name, or any character of the SKU itself. It removes what the file put
    round it and stops.
    """
    text = (said or "").strip().strip('"').strip()
    if text.upper().startswith("SKU:"):
        text = text[4:].strip()
    return text


# **WHAT BECAME OF AN ORDER, IN FOUR WORDS (job 37).** Worked out from the platform's own word, which stays beside it untouched in
# `status`. **ONLY A WORD WHOSE MEANING IS CERTAIN IS TRANSLATED, and only an OUTCOME is.**
#   - an outcome the platform has finished stating: Delivered, Cancelled, Came back (returned, or an undelivered parcel that
#     has come back to him);
#   - a word that says the order is still on its way (shipped, ready to ship, approved, on hold, pending, a return only
#     REQUESTED or a parcel only on its way back) leaves the cell BLANK -- blank here is the true "nothing has become of it yet",
#     and it is filled in the day the platform states the outcome;
#   - **any other word, which includes every word nobody has translated, reads "not understood yet"** -- never blank, never
#     guessed, so a new word from a platform shows up on the sheet instead of passing for an order still in flight.
# The words below are those his real files carry (counted 2026-10-05) plus Amazon's plain ones; they are compared in lower case.
NOT_UNDERSTOOD_YET = "not understood yet"
DELIVERED = "Delivered"
CANCELLED = "Cancelled"
CAME_BACK = "Came back"
THE_OUTCOME_OF = {
    "delivered": DELIVERED,
    "cancelled": CANCELLED,
    "canceled": CANCELLED,
    "returned": CAME_BACK,
    "rto_complete": CAME_BACK,
    # Amazon's all-orders report writes the delivery as one phrase (seen on his real run #19 file, 8 of 19 rows).
    "shipped - delivered to buyer": DELIVERED,
    # No document defines these phrases; this is Control's reading of the plain words (D447, 20 Oct 2026): the parcel came back to him.
    "shipped - returned to seller": CAME_BACK,
}
STILL_ON_ITS_WAY = frozenset({
    "shipped", "ready_to_ship", "approved", "hold", "pending", "unshipped",
    "return_requested", "rto_initiated", "rto_locked", "rto_ofd",
    # Flipkart's order not yet approved by Flipkart: pending, not a sale, not shipped, not a return (his ruling D446, 20 Oct 2026).
    "approval_hold",
    # **AMAZON'S OWN LIST (Orders API v0 `Order.OrderStatus`, selling-partner-api-models/ordersV0.json):** Pending, Unshipped,
    # PartiallyShipped, Shipped, Canceled, Unfulfillable, InvoiceUnconfirmed, PendingAvailability. The first, second, fourth and
    # fifth were already known; the three below are added -- each says only that the order is not yet finished. `Unfulfillable`
    # is deliberately NOT here: Amazon does not say whether it ends the order, so it stays "not understood yet" and is named.
    # The report spells the shipped stage out ("Shipped - Picked Up", seen on his real file) and publishes no list of those
    # phrases, so only the ones seen in his files are known; any other stays "not understood yet" and is named in the run's report.
    "partiallyshipped", "invoiceunconfirmed", "pendingavailability", "shipped - picked up",
    "shipped - out for delivery",  # Control's reading of the plain words (D447): the parcel is on its last leg, not yet delivered.
    "pending - waiting for pick up",  # Seen on his old Amazon files (A4): the order is waiting to be collected, not finished.
})


def what_happened(their_word: str) -> Optional[str]:
    """The seller's word for what became of an order, from the platform's own word. **Nothing said is nothing, not "not understood".**"""
    said = (their_word or "").strip().lower()
    if said == "":
        return None
    if said in THE_OUTCOME_OF:
        return THE_OUTCOME_OF[said]
    if said in STILL_ON_ITS_WAY:
        return None
    return NOT_UNDERSTOOD_YET


@dataclass(frozen=True)
class Mapping:
    """What one platform calls the things a sale is made of."""

    platform: str
    order_id: str
    sku: str
    qty: str
    on: str
    their_word: str
    gmv: Optional[str] = None
    unwrap_sku: bool = False
    # The time column carries an offset (Amazon's does) and the day is the India day of that moment.
    time_has_an_offset: bool = False
    # The platform's own id for one item of an order (D1616). Where there is one, a file without it is refused: two items would collapse into one sale.
    order_item: Optional[str] = None

    @property
    def needs(self) -> Tuple[str, ...]:
        """The columns without which nothing can be read.

        **THE MONEY IS NOT AMONG THEM, and that is Flipkart's doing.** A file
        with no amount in it is still a file full of real sales.
        """
        return (self.order_id, self.sku, self.qty, self.on) + ((self.order_item,) if self.order_item else ())


# **MEESHO.** `Sub Order No` is the line, not the order -- one basket of three
# things is three rows with three sub-order numbers, which is exactly the grain
# a sale is written at. Its own spelling of "Commision" is kept.
FROM_MEESHO = Mapping(
    platform=MEESHO,
    order_id="Sub Order No",
    sku="SKU",
    qty="Quantity",
    on="Order Date",
    their_word="Reason for Credit Entry",
    gmv="Supplier Discounted Price (Incl GST and Commision)",
)

# **FLIPKART. NO MONEY COLUMN EXISTS** -- 39 columns, none an amount.
FROM_FLIPKART = Mapping(
    platform=FLIPKART,
    order_id="order_id",
    sku="sku",
    qty="quantity",
    on="order_date",
    their_word="order_item_status",
    gmv=None,
    unwrap_sku=True,
    order_item="order_item_id",
)

# **AMAZON.** `item-price` is what the reference used and what his real rows
# carry; `item-tax` is beside it and is NOT added in -- a charge is a charge, and
# where it goes is `charges.py`'s business, not this file's.
FROM_AMAZON = Mapping(
    platform=AMAZON,
    order_id="amazon-order-id",
    sku="sku",
    qty="quantity",
    on="purchase-date",
    their_word="order-status",
    gmv="item-price",
    time_has_an_offset=True,
)

EVERY_MAPPING = {m.platform: m for m in (FROM_MEESHO, FROM_FLIPKART, FROM_AMAZON)}

# Where a platform's orders live inside its file. **Flipkart's is not the first
# sheet** -- the first is `Help` -- and a reader taking the first sheet reports
# that the seller had no orders.
WHERE_FLIPKART_ORDERS_ARE = "Orders"
FLIPKART_HEADER_ROW = 1


def mapping_for(platform: str) -> Mapping:
    """What that platform calls things, or a refusal naming the ones known."""
    found = EVERY_MAPPING.get((platform or "").strip().lower())
    if found is None:
        raise CannotRead(
            f"Nothing here knows how to read {platform!r}'s orders. It knows: "
            + ", ".join(sorted(EVERY_MAPPING))
            + "."
        )
    return found


def read_orders(rows: Table, platform: str,
                data_date: Optional[str] = None) -> WhatWasRead:
    """Turn a platform's orders file into sales.

    **THE COLUMNS ARE CHECKED ONCE, AGAINST THE HEADER**, before a row is read.
    A column that has moved stops the file with one sentence naming it -- rather
    than sixty-three identical complaints, which bury the one fact that matters.

    **`data_date` IS THE DAY THE FILE ITSELF IS ABOUT, and it goes onto every
    sale this file produces as `orders_on` (D157).** It is the first of the four
    date markers ever to be filled by anything: the columns landed in the ERP on
    2026-09-06, every refusal built around them lifted itself the same day, and
    **nothing anywhere assigned one** -- so every row written was still a row
    that could not say which day's file produced it, which is the whole fault
    those columns exist to close.

    **IT IS THE FILE'S DAY, NOT TODAY AND NOT THE ROW'S OWN ORDER DATE.** The
    row's own date is `on` and it says when the sale happened; this says which
    STATEMENT the figures came out of. A settlement landing three weeks later
    speaks about the same `on` and is a newer statement, and only the second of
    those two can tell an older file from a newer one.

    **NOT GIVEN, IT IS LEFT BLANK RATHER THAN FILLED WITH TODAY.** Blank means
    "nobody has worked this out yet" everywhere in this package; a date guessed
    from the clock would say a file is newer than it is, which is the exact
    direction that loses money. Nothing in the run reads a file without a day in
    its name -- `reading.a_reading` refuses one -- so the blank case is a caller
    that is not the run.
    """
    how = mapping_for(platform)

    # **THE FILE'S DAY IS REFUSED IF IT IS NOT A DAY, exactly like the row's own.**
    # Every other date in this package goes through `the_day_in` and a shape it
    # does not know stops the row rather than dating it wrong. This one used to go
    # straight into the sheet verbatim -- and a marker holding something that is
    # not a date is worse than a blank one, because the comparison that decides
    # whether an older file may overwrite is a comparison of these strings.
    if data_date is not None and the_day_in(data_date) != data_date:
        raise CannotRead(
            f"{data_date!r} is not a day this can read, so nothing in this file was "
            "read. The marker saying which day's file wrote a row is what decides "
            "whether an older file may put its figure back over a newer one, and a "
            "marker that is not a date decides that wrongly and silently."
        )

    missing = [c for c in how.needs if c not in rows.columns]
    if missing:
        raise CannotRead(
            f"This does not look like a {how.platform} orders file. It has no "
            + ", ".join(repr(c) for c in missing)
            + ". It has: "
            + ", ".join(repr(c) for c in rows.columns if c)
            + ". Nothing was read, because a column that has moved would put a "
            "blank where a figure should be."
        )
    money_is_here = bool(how.gmv) and how.gmv in rows.columns

    sales: List[Sale] = []
    not_read: List[NotRead] = []
    words: Dict[str, int] = {}

    for row in rows:
        try:
            order_id = row[how.order_id].strip()
            sku = row[how.sku].strip()
            if how.unwrap_sku:
                sku = _unwrap_flipkart_sku(sku)
            said_when = row[how.on]
            said_many = row[how.qty].strip()
            their_word = row.get(how.their_word, "").strip()
            item = row[how.order_item].strip() if how.order_item else ""
        except CannotRead as wrong:
            not_read.append(NotRead(line=row.line, why=str(wrong)))
            continue

        if order_id == "":
            not_read.append(NotRead(
                line=row.line,
                why="this row has no order number, and a sale with no order "
                    "number cannot be told apart from any other that has none",
            ))
            continue

        if how.order_item and item == "":
            not_read.append(NotRead(
                line=row.line,
                why=f"this row has nothing in {how.order_item}, and without it the line would be taken for the order's first item",
            ))
            continue

        when = the_day_in_india(said_when) if how.time_has_an_offset else the_day_in(said_when)
        if when is None:
            not_read.append(NotRead(
                line=row.line,
                why=f"the day reads {said_when!r}, which is not a shape this "
                    "knows. It is refused rather than guessed at, because a day "
                    "guessed the wrong way round is money dated months out",
            ))
            continue

        how_many = a_figure(said_many)
        if how_many is None:
            not_read.append(NotRead(
                line=row.line,
                why=f"the quantity reads {said_many!r}, which is not a number",
            ))
            continue

        # **THE MONEY IS ALLOWED TO BE MISSING; THE REST IS NOT.** Flipkart never
        # sends it, and Amazon leaves it blank on rows it has not priced.
        money = a_figure(row[how.gmv]) if money_is_here else None
        # **A CANCELLED AMAZON LINE IS SOLD FOR NOTHING (A87, AU2: 408-9245771-4709952 kept 338.83 beside a quantity of nought).** Amazon
        # still prints the price of a line it did not ship; a price beside a quantity of nought is a figure for a sale that did not happen.
        if how.platform == AMAZON and float(how_many) == 0:
            money = None

        if their_word:
            words[their_word] = words.get(their_word, 0) + 1

        try:
            sales.append(Sale(
                platform=how.platform,
                order_id=order_id,
                sku=sku,
                on=when,
                qty=how_many,
                gmv=money,
                # **THE PLATFORM'S OWN WORD FOR WHAT HAPPENED, EXACTLY AS IT SENT IT, NEVER TIDIED (job 37, his
                # ruling of 2026-10-03 15:3x).** It used to be counted and thrown away, so a cancelled order read
                # as a sale with a quantity of nought and no price -- identical to a sale nobody had worked out.
                # Blank when the file carries none, which is the truthful answer.
                status=their_word or None,
                # **AND KARTAAN'S OWN WORD BESIDE IT (job 37, second half).** See `what_happened`.
                what_happened=what_happened(their_word),
                # **WHICH DAY'S ORDERS FILE THIS ROW CAME OUT OF (D157).** The
                # same value on every sale of one file, because it is a fact
                # about the FILE and not about the row.
                orders_on=data_date,
                order_item_id=item or None,
            ))
        except Exception as wrong:  # noqa: BLE001
            # A sale this file states but Kartaan will not accept. Named, kept
            # aside, and the rest of the file still read.
            not_read.append(NotRead(line=row.line, why=str(wrong)))

    if how.platform == MEESHO:
        # **A MEESHO SUB-ORDER WITH A DELIVERED LINE AND A CANCELLED ONE IS ONE SALE, THE DELIVERED LINE (R1203 fault 1, D2059).** His words: cancelled is
        # only what was cancelled before the courier picked it up, so a cancelled line beside a delivered one of the same sub-order and SKU is the
        # customer's return, which the returns file books. Without this the two lines share one row name and the later one overwrote the sale.
        delivered = {(one.order_id, one.sku) for one in sales if one.what_happened == DELIVERED}
        sales = [one for one in sales if not (one.what_happened == CANCELLED and (one.order_id, one.sku) in delivered)]
    return WhatWasRead(
        platform=how.platform,
        sales=tuple(sales),
        not_read=tuple(not_read),
        their_words=tuple(sorted(words.items())),
    )
