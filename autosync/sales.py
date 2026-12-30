"""What a sale IS, and the row it becomes in the seller's own sheet.

**SALES DO NOT GO IN THE DATABASE. They go in a GOOGLE SHEET (D126)**, and that
is the one thing about this file easiest to get backwards. The rule behind it:
**a Sheet is for what the pipeline writes and Kartaan only reads; the database is
for what Kartaan's own clicks change.** A sale is written by the run and read by
the screens, so it is a Sheet.

His own numbers decided it. One document per sale means a rolling year is thirty
thousand documents, so **one screen opening reads thirty thousand** -- most of a
day's free allowance in a single load, at his current 83 orders a day. A sheet
comes back in ONE call whatever it holds, a settlement landing three weeks later
rewrites ONE row, and Google's ceiling of ten million cells is **9.4 years** at
this width.

---

**THE COLUMNS ARE NOT INVENTED HERE. THEY BELONG TO THE ERP**, in
`src/shared/data/sheet-store.js`, which is what READS them. They are written out
below because this repository cannot import JavaScript -- **and `sales_checks.py`
reads that file through the door and compares, name by name and in order.** Add a
column there and this goes red the same day.

**That is not belt and braces, it is the whole reason this file can be trusted.**
This project has already shipped one fact written down twice with nothing joining
it: a log line's name was built with SIX parts in Python and FIVE on the page, so
no line Kartaan made could ever have matched a line the run made -- and the check
named for exactly that fault passed anyway, because it looked for a string rather
than comparing the two sides. **This one compares the two sides.**

---

**FOUR RULES THE ERP'S OWN FILE PAID FOR LIVE, and this must not undo any of them:**

1. **A REAL NOUGHT IS WRITTEN AS A NOUGHT.** `value or ''` blanks 0, 0.0 and
   False -- and **a blank cell in a ledger reads as "never worked out"**, which
   is a different thing entirely from "worked out, and it was nothing". Confirmed
   live on Amazon settlement rows: unsettled orders wrote 0.0 and showed blank.
2. **THE RANGE IS DERIVED FROM THE COLUMNS, NEVER TYPED.** The reference wrote
   `A:AJ` by hand beside a list of 35 names; the day a column is added those two
   disagree and **the last column is silently never read again.**
3. **EVERY DOCUMENT IS NAMED FOR WHAT IT IS (D93, D126).** A sale is written AT
   `platform::orderId::sku`, worked out from the sale itself, never generated.
   That is what makes the same file arriving twice change nothing.
4. **`took` AND `taking` CANNOT BE RE-DERIVED AND MUST HAVE THEIR COLUMNS.**
   `took` is which batches a sale consumed at what those batches really cost --
   worked out again from today's shelf it comes out different, because the shelf
   has moved. `taking` is the whole of D51's replay safety. **An independent
   reviewer found both missing from a column list that had been hand-written**,
   which is why the list here is pinned rather than trusted.

---

**NOTHING HERE WRITES ANYTHING ANYWHERE.** It says what a sale is and what row it
becomes. Putting that row in a sheet is a door, and it is not built yet.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# Which collection lives in the sheet. Sales, and nothing else.
IN_THE_SHEET = "orders"

# What the tab inside the spreadsheet is called.
THE_TAB = "orders"

# **THE TWO STATES A SALE CAN BE IN.** `held` is Kartaan unable to take it off
# the shelf yet; `applied` is done. **A third one invented here would be a state
# no screen knows how to show**, so the check pins these against the ERP too.
HELD = "held"
APPLIED = "applied"
STATES = (HELD, APPLIED)

# **THE PLAIN FIELDS, IN THE ORDER THEY ARE WRITTEN.** Named one by one rather
# than taken off a record: built from whatever happens to be on the first record,
# a column would appear the day one sale carried a stray field, and every row
# written before it would be one cell short -- with the header, which is what
# says what a column MEANS, changed underneath them.
PLAIN_FIELDS = (
    "id",
    "platform",
    "orderId",
    "on",
    "sku",
    "qty",
    "gmv",
    "state",
    "heldFor",
    "settlement",
    "taxPct",
    "returned",
    "notes",
    "took",
    "taking",
    "rev",
    # ---- D152's seventeen, at the end after `rev`, in the order he gave them.
    #
    # **THEY EXIST HERE BECAUSE THE ERP COMMITTED THEM (4550310), not because
    # they were written somewhere.** They sat in the ERP's working file for part
    # of 2026-09-02 and this side deliberately did not follow: matching
    # uncommitted work in another folder is matching something that can still
    # change. The check reads `git show HEAD:` for exactly that reason.
    #
    # **NOTHING WRITES MOST OF THEM YET.** A column with nothing behind it is
    # blank, which means "nobody has worked this out yet" -- the truthful answer,
    # and the same one a Flipkart sale's money carries because its orders file
    # has none.
    "status",
    "isShopsy",
    "cogs",
    "packagingCost",
    "adSpend",
    "returnReason",
    # **THE THREE CONDITIONS AND THE THREE LOSSES ARE KEPT BROKEN OUT, never one
    # lump (D152).** That is how it is visible WHERE the money went, and it is
    # what showed the chain deserved a column of its own.
    "earringCondition",
    "boxCondition",
    "chainCondition",
    "itemLoss",
    "packingLoss",
    "chainLoss",
    "claimId",
    "claimStatus",
    "claimRecovered",
    "netPnl",
    "returnPnl",
    # **THE FOUR DATE MARKERS (D157), AT THE END, AFTER `returnPnl`, NEVER IN THE
    # MIDDLE.** A sheet is read by column POSITION: a column slotted into the
    # middle moves every column after it, and each row's figures land one place
    # over -- in the money, silently, with nothing anywhere saying so.
    #
    # **THE ORDER IS THE ERP'S AND IT WAS READ OFF ITS COMMIT, NOT COPIED FROM AN
    # INSTRUCTION.** `Kartaan-ERP` `fc82dc7` on `ledger-columns` has them in this
    # order in `sheet-store.js`. **The instruction that asked for this work gave
    # `returnsOn` and `paymentsOn` the other way round**, and typing that would
    # have put every returns date in the payments column and every payments date
    # in returns -- which is the very fault the paragraph above is about. The
    # ERP's own checks prove against "the four reordered, two swapped"; nothing
    # proves it across these two repositories, which is why it is written here.
    #
    # **WHAT THEY HOLD:** the DATA DATE of the newest file OF THAT KIND that has
    # touched the row. Without them D150 rule 2 -- newest file wins -- cannot
    # hold across two runs: nothing records WHICH file wrote a value, so a file
    # for the 4th arriving after the 5th has been read puts its older figure back
    # over the correction.
    #
    # **WHAT PUTS A DATE IN ONE IS WHATEVER READS A FILE, and since 2026-09-08
    # something does.** `orders.read_orders` carries the file's own data date
    # onto every sale as `ordersOn`. The other three are still blank on every
    # row, because nothing reads a returns, payments or claims file -- and blank
    # is the truthful answer to "which day's file said this".
    "ordersOn",
    "returnsOn",
    "paymentsOn",
    "claimsOn",
)

# **ONE COLUMN PER CHARGE A PLATFORM CAN MAKE**, in the ERP's own order.
# A platform's own column names do NOT appear here: Meesho says "Meesho
# Commission (Incl. GST)" and Flipkart says something else, and **a seller
# comparing two platforms needs one word for one thing.** Turning a platform's
# name into one of these belongs with whatever reads that platform's file.
CHARGE_IDS = (
    "commission",
    "fixedFee",
    "collectionFee",
    "shipping",
    "returnShipping",
    "returnPremium",
    "warehousing",
    "otherServices",
    "otherServicesTax",
    "tcs",
    "tds",
    "penalty",
)

CHARGE_COLUMNS = tuple(f"charge_{one}" for one in CHARGE_IDS)

# Every column, in order. **The header row is exactly this.**
# **WHAT BECAME OF THE ORDER, IN ONE WORD THE SELLER READS (job 37, the ERP's `8de1fbb`).** One trailing column after the charges --
# never inserted among them, because a sheet is read by position and he raises claims off column letters. Delivered, Cancelled,
# Came back, or "not understood yet" when a platform has said something this product has no translation for. It sits BESIDE
# `status`, which keeps the platform's own word exactly as sent.
WHAT_HAPPENED_COLUMNS = ("whatHappened",)

# The ledger as it was before that column, which is the only older ledger that can be moved to the present one.
COLUMNS_BEFORE_WHAT_HAPPENED = PLAIN_FIELDS + CHARGE_COLUMNS

# **WHAT AN ORDER OWES, AND THE PLAN THAT PAYS IT OFF (the ERP's E88, D311, D381).** Three trailing columns, never inserted among the others,
# for the same reason: a sheet is read by position. `packagingOwed` is the packaging a sale went without and is to be given when it is
# bought; `fillTaking` is the written plan that gives it, and `fillStays` what the sale will still owe after that plan. **THE ERP WRITES
# THEM AND NOTHING HERE DOES**: this declares the columns so the two lists stay the same, and so a ledger written before them can be moved.
PACKAGING_OWED_COLUMNS = ("packagingOwed", "fillTaking", "fillStays")

# The ledger as it was before those three columns (so, with `whatHappened` last), the other older ledger that can be moved to the present one.
COLUMNS_BEFORE_PACKAGING_OWED = PLAIN_FIELDS + CHARGE_COLUMNS + WHAT_HAPPENED_COLUMNS

# **WHICH ITEM OF THE ORDER A ROW IS (D1616): every Flipkart order item is its own sale.** One trailing column, written by the run. The lowest
# item of an order + SKU keeps the name `platform::orderId::sku`; a further one is that name plus `::` and its item id (`ledger.py`).
ORDER_ITEM_COLUMNS = ("orderItemId",)

# The ledger as it was before that column.
COLUMNS_BEFORE_ORDER_ITEM = PLAIN_FIELDS + CHARGE_COLUMNS + WHAT_HAPPENED_COLUMNS + PACKAGING_OWED_COLUMNS

COLUMNS = COLUMNS_BEFORE_ORDER_ITEM + ORDER_ITEM_COLUMNS

# **WHAT A PLATFORM NEVER HAS (D2211, B5).** The run writes these words into each of these cells, and both the run and the ERP read them as blank.
# **THE SAME LIST AS THE ERP's `NOT_FOR_PLATFORM` (`sheet-store.js`)**, pinned by `sales_checks`. Shopsy is read with Flipkart's.
NOT_FOR_PLATFORM_WORDS = "not for this platform"
NOT_FOR_PLATFORM = {
    "meesho": ("isShopsy", "orderItemId", "charge_collectionFee", "charge_penalty"),
    "flipkart": ("charge_returnPremium", "charge_warehousing"),
    "amazon": ("isShopsy", "orderItemId", "charge_collectionFee", "charge_penalty", "charge_returnPremium", "charge_warehousing",
               "charge_returnShipping"),
}


def never_for(platform: str) -> Tuple[str, ...]:
    """The columns a sale of this platform never has."""
    return NOT_FOR_PLATFORM.get("flipkart" if platform == "shopsy" else platform, ())


# **THE COLUMNS THE ERP WRITES AND THE RUN NEVER DOES (P15 piece 4, D462).** A write of a whole row from a copy read earlier puts the ERP's own cells
# back to what the run read: a blank `took` put back is a sale taken off stock a second time. The run writes only the cells it changed, and
# `ledger.plan` refuses a reading that would change one of these (`ledger_checks` pins this list to the sheet's own "comes back from Kartaan" set).
ERP_OWNED_COLUMNS = (
    "state", "heldFor", "took", "taking", "cogs", "packagingCost", "earringCondition", "boxCondition", "chainCondition",
    "itemLoss", "packingLoss", "chainLoss", "netPnl", "returnPnl", "rev", "returned", "returnReason",
) + PACKAGING_OWED_COLUMNS

# The fields that are figures. **A sheet hands back TEXT for everything**, so
# whatever reads a row back has to know which ones to turn into numbers -- and
# `0` read back as the text "0" is what every sum in the product would join
# rather than add.
NUMBER_FIELDS = ("qty", "gmv", "settlement", "taxPct", "returned",
                 "cogs", "packagingCost", "adSpend", "itemLoss", "packingLoss",
                 "chainLoss", "claimRecovered", "netPnl", "returnPnl")


class NotASale(ValueError):
    """This cannot be written as a sale, and here is why.

    **ITS OWN KIND**, so a sale that cannot be built is never mistaken for a file
    that cannot be read. One is the platform's problem and one is ours.
    """


def name_for(platform: str, order_id: str, sku: str = "") -> str:
    """What a sale is called: `platform::orderId::sku`.

    **THIS IS THE SAME NAME THE ERP BUILDS, and a check compares the two sides
    rather than trusting this sentence.** If they ever differ, the run writes
    rows under names the screens cannot find -- and the tab is silently empty
    with nothing anywhere saying why. That has happened in this project once
    already, with a log line's name.

    **IT IS WHAT MAKES THE SAME FILE ARRIVING TWICE CHANGE NOTHING (D126).** The
    name comes out of the sale itself, so the second reading of a file lands on
    the same row as the first and replaces it, rather than adding a second.

    **A sale with no platform or no order number is REFUSED, not named.** A name
    with a hole in it collides with every other sale that has the same hole, so
    they would overwrite each other one by one, quietly.
    """
    where = _as_text(platform)
    which = _as_text(order_id)
    if where == "" or which == "":
        raise NotASale(
            "A sale has to say which platform it was on and what its order "
            "number is."
        )
    return f"{where}::{which}::{_as_text(sku)}"


def _as_text(value) -> str:
    """What a value says, as text, without a nought becoming nothing."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value)


def a_cell(value) -> str:
    """One cell, from one field.

    **A REAL NOUGHT IS WRITTEN AS A NOUGHT.** This is the reference's own live
    fault and it is one character wide: `value or ''` blanks 0, 0.0 and False,
    and a blank cell in a ledger reads as "never worked out". **Only nothing at
    all is blank.**

    A list or a record is written as its own text rather than as Python's idea of
    it -- `took` is a list of what came off the shelf, and `[{'lot': 'L1'}]` read
    back by anything that is not Python is not a list at all.
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (list, tuple, dict)):
        import json

        return json.dumps(value, separators=(",", ":"), sort_keys=True)
    return str(value)


@dataclass(frozen=True)
class Paid:
    """What a Flipkart payments line states about one item of an order, beside its money (R1313 B1, B4): the price it was sold at and whether it was a
    Shopsy order ("yes" / "no")."""

    order_id: str
    sku: str
    item: str
    price: Optional[str] = None
    is_shopsy: Optional[str] = None
    # The line takes money back, so its price may be the refunded figure.
    refund: bool = False
    # Flipkart marks the line as a replacement piece's.
    replacement: bool = False


@dataclass(frozen=True)
class Sale:
    """One sale, as one row of the seller's ledger.

    **EVERY FIELD IS OPTIONAL EXCEPT THE THREE THAT NAME IT.** A platform's
    orders file says what was sold; its settlement file, weeks later, says what
    was paid. **The same sale is written twice from two files**, and the second
    writing must not have to invent the parts it does not know -- so anything not
    said is `None`, which is written as a blank, which is the truthful answer:
    nobody has worked it out yet.

    `charges` is by the ERP's own charge id, never by a platform's column name.
    """

    platform: str
    order_id: str
    sku: str = ""
    on: Optional[str] = None
    qty: Optional[object] = None
    gmv: Optional[object] = None
    state: Optional[str] = None
    held_for: Optional[str] = None
    settlement: Optional[object] = None
    tax_pct: Optional[object] = None
    returned: Optional[object] = None
    notes: Optional[str] = None
    took: Optional[object] = None
    taking: Optional[object] = None
    rev: Optional[object] = None
    # ---- D152's seventeen. All optional, like everything else: a platform's
    # ---- orders file says nothing about most of them, and blank is the truth.
    status: Optional[str] = None
    is_shopsy: Optional[object] = None
    cogs: Optional[object] = None
    packaging_cost: Optional[object] = None
    ad_spend: Optional[object] = None
    return_reason: Optional[str] = None
    earring_condition: Optional[str] = None
    box_condition: Optional[str] = None
    chain_condition: Optional[str] = None
    item_loss: Optional[object] = None
    packing_loss: Optional[object] = None
    chain_loss: Optional[object] = None
    claim_id: Optional[str] = None
    claim_status: Optional[str] = None
    claim_recovered: Optional[object] = None
    net_pnl: Optional[object] = None
    return_pnl: Optional[object] = None
    # **THE FOUR DATE MARKERS (D157).** Each holds the DATA DATE of the newest
    # file OF THAT KIND that has touched this row. **In the ERP's order, which is
    # the order the columns are in** -- not because anything here reads them by
    # position, but because two lists of one thing that are ordered differently
    # are two lists somebody will one day reconcile by eye.
    #
    # **`orders_on` IS FILLED BY `orders.read_orders` FROM 2026-09-08; THE OTHER
    # THREE ARE NOT, AND THAT IS DELIBERATE.** Nothing anywhere reads a returns,
    # payments or claims file, so a date in one of their columns would be a date
    # nobody measured. Left as None they are written as blank, exactly like every
    # other field nobody has worked out -- **and blank is honest, where a wrong
    # date is the very fault these columns exist to prevent.**
    orders_on: Optional[str] = None
    returns_on: Optional[str] = None
    payments_on: Optional[str] = None
    claims_on: Optional[str] = None
    # Kartaan's own plain word for what became of the order (job 37). Worked out from the platform's word in `orders.what_happened`.
    what_happened: Optional[str] = None
    # What the ERP says the sale still owes in packaging, and the plan that pays it (E88). Nothing here works them out: blank.
    packaging_owed: Optional[str] = None
    fill_taking: Optional[str] = None
    fill_stays: Optional[str] = None
    order_item_id: Optional[str] = None
    charges: Dict[str, object] = field(default_factory=dict)

    def __post_init__(self):
        # **REFUSED WHEN IT IS BUILT, not when it is written.** A sale that
        # cannot be named is one that would quietly overwrite another, and the
        # further from the file that is noticed, the harder it is to say which
        # row of which file caused it.
        name_for(self.platform, self.order_id, self.sku)
        if self.state is not None and self.state not in STATES:
            raise NotASale(
                f"A sale is {' or '.join(STATES)}, and this one says "
                f"{self.state!r}. A state no screen knows how to show would put "
                "the sale on no list at all."
            )
        unknown = [k for k in (self.charges or {}) if k not in CHARGE_IDS]
        if unknown:
            raise NotASale(
                "This sale carries "
                + ", ".join(repr(k) for k in sorted(unknown))
                + ", which is not a charge Kartaan knows about. It knows: "
                + ", ".join(CHARGE_IDS)
                + ". A charge with no column is money that vanishes on the way "
                "to the sheet."
            )

    @property
    def id(self) -> str:
        return name_for(self.platform, self.order_id, self.sku)


# Which field of a `Sale` each plain column is written from. **Written down
# rather than worked out from the name**, because `orderId` and `heldFor` and
# `taxPct` are not what they are called in Python, and a rule with three
# exceptions is not a rule.
FROM_FIELD = {
    "id": "id",
    "platform": "platform",
    "orderId": "order_id",
    "on": "on",
    "sku": "sku",
    "qty": "qty",
    "gmv": "gmv",
    "state": "state",
    "heldFor": "held_for",
    "settlement": "settlement",
    "taxPct": "tax_pct",
    "returned": "returned",
    "notes": "notes",
    "took": "took",
    "taking": "taking",
    "rev": "rev",
    "status": "status",
    "isShopsy": "is_shopsy",
    "cogs": "cogs",
    "packagingCost": "packaging_cost",
    "adSpend": "ad_spend",
    "returnReason": "return_reason",
    "earringCondition": "earring_condition",
    "boxCondition": "box_condition",
    "chainCondition": "chain_condition",
    "itemLoss": "item_loss",
    "packingLoss": "packing_loss",
    "chainLoss": "chain_loss",
    "claimId": "claim_id",
    "claimStatus": "claim_status",
    "claimRecovered": "claim_recovered",
    "netPnl": "net_pnl",
    "returnPnl": "return_pnl",
    # **THE FOUR DATE MARKERS.** Named here as well as declared above, because
    # `the_row_for` asks this map for every column and refuses a column it has no
    # field for -- which is how adding them to the column list alone was caught
    # rather than writing a blank column and saying nothing.
    "ordersOn": "orders_on",
    "returnsOn": "returns_on",
    "paymentsOn": "payments_on",
    "claimsOn": "claims_on",
    "whatHappened": "what_happened",
    "packagingOwed": "packaging_owed",
    "fillTaking": "fill_taking",
    "fillStays": "fill_stays",
    "orderItemId": "order_item_id",
}


def the_row_for(sale: "Sale") -> Tuple[str, ...]:
    """A sale, as a row of cells in column order.

    **BUILT BY WALKING `COLUMNS`, never by listing the fields again.** A row
    built from the record's own fields is a row whose order is whatever Python
    happened to do that day, and the header says what a column means.
    """
    charges = sale.charges or {}
    out: List[str] = []
    for column in COLUMNS:
        if column.startswith("charge_"):
            out.append(a_cell(charges.get(column[len("charge_"):])))
        else:
            out.append(a_cell(getattr(sale, FROM_FIELD[column])))
    return tuple(out)


def the_header() -> Tuple[str, ...]:
    """The first row of the sheet. Exactly the columns, in order."""
    return COLUMNS


def column_letter(how_many: int) -> str:
    """The last column's letter, worked out from how many there are.

    **A RANGE IS NEVER TYPED.** The reference wrote `A:AJ` beside a list of 35
    names; add a column and the read silently stops one short, with nothing
    saying so -- the last column simply reads empty on every row, for ever.
    """
    if not isinstance(how_many, int) or isinstance(how_many, bool) or how_many < 1:
        raise NotASale("A column number has to be a whole number of at least one.")
    left = how_many
    letters = ""
    while left > 0:
        step = (left - 1) % 26
        letters = chr(65 + step) + letters
        left = (left - 1) // 26
    return letters


def the_whole_tab() -> str:
    """The whole ledger, as a range. Worked out, never written down."""
    return f"{THE_TAB}!A:{column_letter(len(COLUMNS))}"
