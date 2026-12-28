"""Checks for the recipes -- Meesho's and Flipkart's, in one list.

**EACH RECIPE IS WRITTEN OUT STEP BY STEP BELOW.** Checking only that a recipe is
valid leaves the middle of it free to lose a step -- and a recipe that quietly
skips "choose the date range" exports the wrong days, which is the quietest kind of
wrong there is. The prover found exactly that on the Meesho four.

**AND THE TWO-PHASE ONES ARE CHECKED AS TWO.** Flipkart's Reports Centre allows
twenty requests a day; asking twice for one report is how the reference spent a
day locked out.

Run: python autosync/recipes_checks.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dataclasses import replace  # noqa: E402
from datetime import date  # noqa: E402

import browser as pages  # noqa: E402
import recipes as tool  # noqa: E402
from reports import BROWSER as NEEDS_A_BROWSER  # noqa: E402
from reports import BY_ID as KARTAAN_REPORTS  # noqa: E402

ran = 0
failures = []
# Everything that ended by throwing rather than by answering. **The floor under
# all of it:** answering with nothing stops the run dying, but on its own it is
# not enough -- a check written as "this word is NOT in what it said" passes
# against nothing, and would go green for the worst possible reason.
THREW = []


def answered(work):
    """What this answers, or nothing at all when it threw.

    **A RUN THAT STOPS IS NOT A CHECK GOING RED.** Worked out before it is handed
    over, one deliberate breakage anywhere ends the whole run and nothing goes
    red -- so the measurement reads "noticed" while saying nothing about whether
    any check here is any good. Worked out in here, a call that throws answers
    with nothing, that one check goes red by itself, and the rest still run.

    Nothing is never a pass: every check reads its answer for truth, so nothing
    always fails. That is what makes this safe to put round every one of them.
    """
    try:
        return work()
    except Exception as wrong:  # noqa: BLE001
        THREW.append(repr(wrong))
        return None


def check(name, passed):
    global ran
    ran += 1
    print(f"{'PASS' if passed else 'FAIL'}  {name}")
    if not passed:
        failures.append(name)


def refuses(fn):
    try:
        fn()
    except (ValueError, KeyError, TypeError, AttributeError):
        return True
    except Exception:  # noqa: BLE001
        return False
    return False


def said(fn):
    try:
        fn()
    except Exception as wrong:  # noqa: BLE001
        return str(wrong)
    return ""


# **THE SLUG ALONE**, the short word in the middle of every Meesho address --
# not the section around it, which is Meesho's own and lives in the recipe.
PANEL = "some-slug"

# ------------------------------------------------------ every recipe is sound

for report_id in tool.every_recipe():
    one = tool.recipe(report_id)
    every = one.to_ask + one.to_take
    check(f"{report_id}'s steps are all usable", answered(lambda: not any(pages.why_step_is_refused(s) for s in every)))
    check(f"and every step of {report_id} says what it is for", answered(lambda: all(s.why for s in every)))
    # **THE LAST STEP TAKES THE FILE.** A recipe that clicks about and never takes
    # anything runs perfectly and produces nothing -- which reads as the platform
    # being broken rather than as a recipe missing its end.
    # **AND ONE RECIPE ENDS THE OTHER WAY, which is named rather than excused.**
    # Meesho sells no export of the day's views, so `me_views` reads the figures
    # off two cards and ends by writing a one-row file for the day. It still ENDS with
    # the thing that puts the day away -- that is what this check is about, and
    # there are now two ways of doing it.
    # **AND A THIRD WAY SINCE 2026-09-15: FLIPKART'S KEYWORDS**, read off the
    # traffic report's pop-ups and put away as one file by the reading step itself.
    ENDS_WITH = {"me_views": pages.ADD_TO_THE_LIST, "me_ads": pages.SWEEP_THE_ADS,
                 "fk_keywords": pages.READ_THE_KEYWORDS, "me_product_performance": pages.READ_THE_TABLE,
                 "me_pricing": pages.READ_THE_TABLE, "fk_quality_insights": pages.READ_THE_TABLE, "az_settlements": pages.TAKE_EVERY_NEW, "me_quality": pages.READ_THE_TABLE,
                 "az_health": pages.ADD_TO_THE_LIST, "az_orders": pages.TAKE_THE_NEW_ROW}
    check(f"and {report_id} ends by putting the day away",
          answered(lambda: one.to_take[-1].do
                   == ENDS_WITH.get(report_id, pages.TAKE_FILE)))
    check(f"and {report_id} starts by going somewhere", answered(lambda: one.to_take[0].do == pages.GO))

# **EVERY RECIPE IS FOR A REPORT KARTAAN ACTUALLY HAS.** A recipe for a report that
# is not on the list is a recipe nothing will ever run, and the reference had
# exactly that between its job list and its manifest slots.
check("every recipe is for a report on Kartaan's own list",
      answered(lambda: all(r in KARTAAN_REPORTS for r in tool.every_recipe())))
check("and no report has two recipes", answered(lambda: len(set(tool.every_recipe())) == len(tool.every_recipe())))

# ------------------------------------------------ each recipe, step by step

SHAPES = {
    # **ORDERS LOADS THE PAGE A SECOND TIME, and that is the whole recipe.**
    # Meesho builds the file on its own servers and it does not appear in the
    # exported files list until the page is loaded again -- reopening the menu is
    # not enough. So: menu, range, export, WAIT, THEN load again, open the menu
    # again, take it.
    #
    # **THE WAIT WAS NOT HERE AND THIS LINE SAID SO, and it is rewritten with the
    # change rather than deleted for going red.** The page shows nothing at all
    # while Meesho builds the file, so there is nothing a `wait-for` could watch;
    # and the list is drawn AS the page loads, so a page loaded straight away is
    # a page loaded before the file exists. The reference waits 35 seconds here
    # and has every night for months.
    "me_orders": ((), (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.PICK_RANGE,
                       pages.CLICK, pages.WAIT, pages.GO, pages.WAIT_FOR, pages.CLICK,
                       pages.TAKE_FILE)),
    # **THE WAIT WAS NOT HERE AND THIS LINE SAID SO, and it is rewritten with the
    # change rather than deleted for going red.** Run against his own panel on
    # 2026-09-11 this recipe said "Download is on the page but switched off, so
    # nothing was clicked": Meesho draws that button switched off and switches it
    # on a moment later, and a lookup answers as soon as anything matches -- a
    # quarter of a second in. The reference waits two and a half seconds after
    # opening the panel before it so much as looks.
    "me_catalog": ((), (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.WAIT,
                        pages.TAKE_FILE)),
    # Returns has no Export button: the way in is a control whose whole label is
    # a count of files, and it opens the panel that exports and lists them.
    # **FOUR CLICKS, NOT THREE, SINCE 2026-09-11.** The tab, then the DELIVERED
    # list the tab click had just thrown the page off, then the panel, then the
    # export. The document named all four and the recipe had three.
    "me_returns": ((), (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK,
                        pages.CLICK, pages.TAKE_FILE)),
    # Payments asks for a range that Meesho then ignores -- the page will not
    # hand anything over until one has been chosen.
    "me_payments": ((), (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK,
                         pages.PICK_RANGE, pages.TAKE_FILE)),
    # **CLAIMS IS PAYMENTS WITHOUT THE RANGE, and that missing step is the whole
    # difference.** `reports.py` says Meesho hands back a rolling window here
    # rather than a chosen day, so there is no day to pick and a range step would
    # be asking for something the page does not offer. The page is never loaded
    # again, which is what makes it not the orders shape.
    #
    # **AND THE MENU IS OPENED ONCE, NOT TWICE. THIS LINE SAID TWICE AND IS
    # REWRITTEN WITH THE CHANGE RATHER THAN DELETED FOR GOING RED.** Run against
    # his own panel on 2026-09-11 the second opening said "11 things match the
    # download menu" -- pressing "Export Data" puts the list of exports already
    # made on the page, each row with its own Download, and the menu was never
    # shut, so there was nothing to reopen. The reference reopens it only because
    # its own poll loop shuts it at the bottom of every round.
    # **TWO CLICKS, NOT THREE, SINCE 2026-09-11.** The menu, then Export Data.
    # The third pressed "Exported Files", which is a heading with `cursor: auto`
    # and never was a control -- so the step could not succeed on any day.
    "me_claims": ((), (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK,
                       pages.TAKE_FILE)),
    # **THE THREE REPORTS CENTRE REPORTS PRESS TWO MORE THINGS BEFORE THE RANGE,
    # and this line said five clicks for as long as they could not have worked.**
    # There is no calendar on that sub-page at all until the **Select Date Range**
    # box is pressed and the **Custom** chip under it is chosen -- the reference's
    # own StepD-0 and StepD. Without them `pick-range` stands in front of a page
    # with no calendar and no date boxes and can only answer that it found
    # nought. Rewritten with the change rather than deleted for going red.
    "fk_orders": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK,
                   pages.CLICK, pages.CLICK,
                   pages.PICK_RANGE, pages.CLICK, pages.WAIT_FOR),
                  (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.WAIT_FOR, pages.TAKE_FILE)),
    # **THE TAKING PHASE NOW CHOOSES THE RANGE AGAIN, AND UNTIL IT DID THE
    # DOWNLOAD BUTTON COULD NEVER HAVE BEEN THERE.** Arriving at the traffic
    # report puts the page back on `Latest`, and the finished report belongs to
    # the range that was asked for -- `DOCS.md:1832` says so in its own words and
    # the reference runs the identical range-choosing in both of its phases.
    # **AND BOTH PHASES NOW ACCEPT THE RANGE**: with the period left on `Latest`
    # there is no request button anywhere on the page, shown or hidden.
    # Rewritten with the change rather than deleted for going red.
    # **AND BOTH PHASES GAINED THE TRAFFIC REPORT TAB ON 2026-09-14.** He pointed
    # out that the listings-report button had not moved and had not gone -- it
    # lives on the **Traffic Report** tab, and nothing here had ever pressed it.
    # Everything measured on the 11th was measured on the wrong tab of the same
    # page. Rewritten with the change rather than deleted for going red.
    "fk_views": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.WAIT_FOR, pages.CLICK,
                  pages.PICK_RANGE, pages.CLICK, pages.WAIT_FOR, pages.CLICK, pages.WAIT_FOR, pages.CLICK),
                 (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.WAIT_FOR, pages.CLICK,
                  pages.PICK_RANGE, pages.CLICK, pages.WAIT_FOR, pages.CLICK, pages.WAIT_FOR, pages.TAKE_FILE)),
    # **`fk_claims` LOST A STEP ON 2026-09-11: it was pressing the page's own
    # `h1`.** `SPF Claims` has no role, no control tag and `cursor: auto` --
    # measured -- so waiting for it as a control and then pressing it could never
    # get past the second step. The words are still waited for, as words, because
    # they are the honest signal the page has drawn. Rewritten with the change.
    "fk_claims": ((), (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK,
                       pages.PICK_RANGE, pages.TAKE_FILE)),
    # **THE ADS SEVEN GAINED TWO STEPS THAT OPEN WHAT THEY THEN CHOOSE FROM,
    # 2026-09-11.** Neither the report types nor the calendar is on that page
    # until its own control is pressed -- `Report Type` and `Date` are `div`
    # labels and the control is a sibling -- so choosing a report type stood in
    # front of a page not carrying those words, and the range step stood in front
    # of no calendar. And the day is accepted with `Done` before `Download` is
    # drawn at all. Rewritten with the change rather than deleted for going red.
    "fk_ads_daily": ((), (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK,
                          pages.CLICK, pages.CLICK, pages.PICK_RANGE, pages.CLICK,
                          pages.TAKE_FILE)),
    "fk_listings": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK),
                    (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.TAKE_FILE)),
    # **RETURNS LEFT THE REPORTS CENTRE ON 2026-09-14, by his ruling -- the
    # reference's own route, measured on his panel.** All Returns by address,
    # Date of Closure, one day, Apply, Request Download; then Previous Downloads
    # and the ready row's Download.
    "fk_returns": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.PICK_RANGE, pages.CLICK,
                    pages.CLICK),
                   (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.TAKE_FILE)),
    "fk_payments": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK,
                     pages.CLICK, pages.CLICK,
                     pages.PICK_RANGE, pages.CLICK, pages.WAIT_FOR),
                    (pages.GO, pages.WAIT_FOR, pages.CLICK, pages.WAIT_FOR, pages.TAKE_FILE)),
    # **AMAZON'S TWO ARE ONE SHAPE (lane 1 job 8):** open Inventory Reports, wait for the Request Report control on the report's row, press it; later open it
    # again, wait for the Done row's Download, take it. No range, no day: both are snapshots.
    "az_listings": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK), (pages.GO, pages.WAIT_FOR, pages.TAKE_FILE)),
    "az_fee_preview": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK), (pages.GO, pages.WAIT_FOR, pages.TAKE_FILE)),
    # **AMAZON RETURNS BY THE BROWSER (N018, seen live 26 Oct 2026):** open the returns report page, wait for its Request button, press it (the page opens on All Returns
    # and last day); later open it again, wait for today's row's Download, take it.
    "az_returns": ((pages.GO, pages.WAIT_FOR, pages.PICK_RANGE, pages.CLICK), (pages.GO, pages.WAIT_FOR, pages.TAKE_FILE)),
    # **AMAZON SAFE-T CLAIMS (N018):** open the SAFE-T report page, wait for the report-type choice, choose SAFE-T Claims, choose the dates, press Generate Report; later open it again, wait for today's row's Download, take it.
    "az_claims": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK, pages.CLICK, pages.CLICK), (pages.GO, pages.WAIT_FOR, pages.TAKE_FILE)),
    # **AMAZON ORDERS (N018):** open All Orders, wait for the Last Updated Date choice, choose it, press Request; later take today's row's Download. **AMAZON SETTLEMENTS (N018)** are one-phase: open All Statements, wait for the table, take the statement that ended on the day.
    "az_orders": ((pages.GO, pages.WAIT_FOR, pages.CLICK, pages.PICK_RANGE, pages.NOTE_THE_ROWS, pages.CLICK), (pages.GO, pages.TAKE_THE_NEW_ROW)),
    "az_settlements": ((), (pages.GO, pages.WAIT_FOR, pages.TAKE_EVERY_NEW)),
    # **AMAZON ACCOUNT HEALTH (N018):** open the dashboard, wait for the rating, read the rating and four rates, write the day as its own one-row file.
    "az_health": ((), (pages.GO, pages.WAIT_FOR, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.READ_NUMBER, pages.ADD_TO_THE_LIST)),
    # **AMAZON ADS (N018), ONE PHASE SO THE ADS SITE IS VISITED ONCE (27 Oct 2026):** the seller's one saved daily report is created if missing, RUN, the list loaded again, the row that shows today as its last run waited for, and its latest file taken, all in one visit.
    "az_ads": ((), (pages.GO, pages.WAIT_FOR, pages.GO, pages.WAIT_FOR, pages.TYPE_IN, pages.CLICK, pages.CLICK, pages.CLICK, pages.CLICK, pages.CLICK, pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.WAIT, pages.GO, pages.WAIT_FOR, pages.CLICK, pages.TAKE_FILE)),
}
for report_id, (ask, take) in sorted(SHAPES.items()):
    one = tool.recipe(report_id)
    check(f"{report_id}'s asking phase is exactly what it should be",
          answered(lambda: tuple(s.do for s in one.to_ask) == ask))
    check(f"and {report_id}'s taking phase is too",
          answered(lambda: tuple(s.do for s in one.to_take) == take))

# ------------------------------------------------- one place, not seven copies

# **SEVEN AD REPORTS, ONE PAGE, ONE DROPDOWN VALUE BETWEEN THEM.** Built from one
# template, so a fix to one is a fix to all -- the reference applied a fix to
# orders and not to payments, and they were meant to be identical.
ADS = [r for r in tool.every_recipe() if r.startswith("fk_ads_")]
check("all seven ad reports have recipes", answered(lambda: len(ADS) == 7))
# **SIX OF THEM, AND THE SEVENTH IS THE SIX PLUS ONE RUN PER CAMPAIGN (2026-09-15).**
# The overall performance report's Download stays off until a campaign is typed
# and chosen, so it shares every step up to the download and then does its own
# download once per campaign -- the reference's `_handleFkAdsOverall`.
ONE_DOWNLOAD = [r for r in ADS if r != "fk_ads_overall"]
check("and they are all the same shape",
      answered(lambda: len({tuple(s.do for s in tool.recipe(r).to_take) for r in ONE_DOWNLOAD}) == 1))
check("except the overall report, which is that shape up to the download and then once per campaign",
      answered(lambda: tuple(s.do for s in tool.recipe("fk_ads_overall").to_take)
               == tuple(s.do for s in tool.recipe("fk_ads_daily").to_take)[:-1]
               + (pages.CLICK, pages.TYPE_IN, pages.WAIT_FOR, pages.CLICK, pages.WAIT_FOR,
                  pages.TAKE_FILE)
               and all(s.for_each_campaign for s in tool.recipe("fk_ads_overall").to_take[-6:])
               and tool.recipe("fk_ads_overall").campaigns_from is not None
               and tool.recipe("fk_ads_overall").campaigns_from.report == "fk_ads_daily"))
# **READ BY WHAT THE STEP IS FOR, NOT BY COUNTING TO THREE.** This named the
# fourth step by its position, and the day the page gained a step that opens the
# list of report types -- 2026-09-11 -- the position moved and this compared
# seven copies of the same label instead. **A check that counts places in a list
# goes wrong silently the moment the list changes.**
check("differing only in which report is chosen",
      answered(lambda: len({one.find.what for r in ADS
                            for one in tool.recipe(r).to_take
                            if one.find is not None and one.why.startswith("choosing ")}) == 7))

# The Reports Centre ones, likewise. **TWO SINCE 2026-09-14**: returns moved to the
# Returns page, which is the reference's own route.
RC = ["fk_orders", "fk_payments"]
check("the three reports-centre reports are the same shape",
      answered(lambda: len({tuple(s.do for s in tool.recipe(r).to_ask) for r in RC}) == 1))
check("and all three are two-phase", answered(lambda: all(tool.recipe(r).two_phase for r in RC)))

# ------------------- the Reports Centre calendar, which did not exist yet

# **THERE IS NO CALENDAR ON THAT SUB-PAGE UNTIL TWO THINGS ARE PRESSED, and this
# recipe went straight from choosing the report to picking a range.** Picking a
# range on a page with no calendar and no date boxes can only ever answer "nought
# date boxes were found and no calendar was showing" -- which reads as Flipkart
# having changed and is nothing of the kind. **The reference's own StepD-0 and
# StepD**, which have opened this calendar every night for months: press the
# Select Date Range box, then the Custom chip under it.
def _asking_words(report_id):
    return [s.find.what for s in tool.recipe(report_id).to_ask if s.find is not None]


def _the_step_before_the_range(report_id):
    steps = tool.recipe(report_id).to_ask
    at = [i for i, s in enumerate(steps) if s.do == pages.PICK_RANGE][0]
    return steps[at - 2], steps[at - 1]


check("every reports-centre report opens the date range box",
      answered(lambda: all("Select Date Range" in _asking_words(r) for r in RC)))
check("and then chooses a custom range, which is what draws the days",
      answered(lambda: all("Custom" in _asking_words(r) for r in RC)))
# **THE ORDER IS THE WHOLE POINT.** Both presses somewhere later in the list would
# read as done and the range step would still stand in front of a page with no
# calendar on it.
check("and both are pressed immediately before the range is picked, in that order",
      answered(lambda: all(
          [one.find.what for one in _the_step_before_the_range(r)] == ["Select Date Range", "Custom"]
          for r in RC)))
check("and both are pressed, not merely waited for",
      answered(lambda: all(one.do == pages.CLICK for r in RC for one in _the_step_before_the_range(r))))

# **AND THE CALENDAR IS READ BY THE CURSOR HERE AND NOWHERE ELSE.** Flipkart
# switches a day off two different ways, confirmed live weeks apart: one leaves
# the day looking ordinary and gives it `pointer-events: none`, the other leaves
# pointer-events alone entirely and shows only in the cursor -- `no-drop` where a
# day that can really be pressed says `pointer`. One check could never catch
# both. It is asked for on these three and no others because an unstyled cell on
# anybody else's calendar has no pointer cursor either, so read everywhere it
# would refuse days that are perfectly available.
# **WORKED OUT INSIDE `answered`, NOT BESIDE IT.** Read at the top level, a
# deliberate breakage that takes the field away ends this whole run in a
# traceback and NOTHING goes red -- the run reads as "noticed" while saying
# nothing about whether any check here is any good. A run that stops is not a
# check going red.
def by_the_cursor():
    return sorted({r for r in tool.every_recipe()
                   for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                   if s.switched_off_days_change_the_cursor})


# **AND THE TRAFFIC REPORT'S CALENDAR JOINED THEM ON 2026-09-14, which is the
# whole of what he asked for that day.** His words: the `Latest` chip announces
# its own day, and *"if the report is not generated for yesterday it will be
# showing the day before yesterday. In that case code has to understand this is
# not available for the intended date."*
#
# **MEASURED THE SAME DAY AND IT WAS EXACTLY THAT CASE:** `Latest` read
# `12 Sep 26` while the day was the 14th, and in the open calendar **the 13th
# reported `cursor: not-allowed` on both panels** while the 12th reported
# `pointer`. 58 of its 84 cells were switched off.
#
# **AND WITHOUT IT FLIPKART CLAMPS SILENTLY**: that address was opened asking for
# 09-10 and came back reading `startDate=2026-09-12&endDate=2026-09-12`, so the
# wrong day's figures would have landed under the right day's name.
# **AND THE RETURNS PAGE'S, 2026-09-14**: its `Date of Closure` calendar read the
# 15th `cursor: not-allowed` on the 14th while the 12th-14th read `pointer`.
BY_THE_CURSOR = sorted(RC + ["fk_returns", "fk_views"])
check("the reports-centre calendar and the traffic report's are read by the cursor",
      answered(lambda: by_the_cursor() == BY_THE_CURSOR))
check("and every other calendar in the book is not",
      answered(lambda: all(not s.switched_off_days_change_the_cursor
                           for r in tool.every_recipe() if r not in BY_THE_CURSOR
                           for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take))))

# **THE ROW IS NAMED BY THE END OF ITS RANGE, and for a while this was written in
# a comment and in nothing else.** The Requested list holds every report the
# seller has ever asked for, so looking for "Download" anywhere on the page finds
# several and refuses -- and on the night it finds exactly one, that one is
# whichever report happened to be alone. A row reads `Fulfilment Reports  Orders
# 05 Jun 2026 To 06 Jun 2026  Generated`; the range asked for is [the day before,
# the day], so the END names the day being fetched and the START names last
# night's. **The word `To` is carried across with the day** -- without it, last
# night's row, whose START is today's day, matches just as well.
def _collecting(report_id):
    return [s for s in tool.recipe(report_id).to_take if s.find is not None]


check("the reports-centre file is taken from a row named by the day",
      answered(lambda: all(any(s.do == pages.TAKE_FILE and s.find.near for s in _collecting(r))
                           for r in RC)))
check("and the row is named by BOTH ends of its range, never the day on its own",
      answered(lambda: all(s.find.near == "{first_day_in_words} To {day_in_words}"
                           for r in RC for s in _collecting(r) if s.find.near)))
check("and the wait for a finished report is narrowed to that same row",
      answered(lambda: all(any(s.do == pages.WAIT_FOR and s.find.what == "Generated" and s.find.near
                               for s in _collecting(r)) for r in RC)))
# **OR THE WAIT PASSES ON SOMEBODY ELSE'S ROW.** Waiting for any "Generated"
# anywhere and then looking for this day's Download hands the next step a report
# that is still being built.
check("so nothing in the collecting half looks for a row it has not named",
      answered(lambda: all(s.find.near for r in RC for s in _collecting(r)
                           if s.do in (pages.TAKE_FILE,) or s.find.what == "Generated")))

# ------------------------------------- TWO-PHASE: asked once, collected later

two = [r for r in tool.every_recipe() if tool.recipe(r).two_phase]
check("the reports Flipkart has to go away and build are two-phase",
      answered(lambda: set(two) == {"fk_orders", "fk_returns", "fk_payments", "fk_views", "fk_listings", "az_listings", "az_fee_preview", "az_returns", "az_claims", "az_orders"}))
check("and no Meesho report is", answered(lambda: not any(r.startswith("me_") for r in two)))
# **A ONE-SHOT REPORT SAYS NOTHING ABOUT HOW LONG IT TAKES TO BE READY**, because
# nobody is building it -- a number there would be read by nothing.
check("a one-shot report says nothing about how long it takes to be ready",
      answered(lambda: all(tool.recipe(r).ready_in_minutes == 0 for r in tool.every_recipe() if not tool.recipe(r).two_phase)))
for report_id in two:
    one = tool.recipe(report_id)
    check(f"{report_id} says roughly how long it takes to be ready", answered(lambda: one.ready_in_minutes > 0))
    # **THE TWO PHASES ARE DIFFERENT.** Identical ones would mean the collect phase
    # re-submits -- which on Flipkart spends one of twenty requests a day.
    check(f"and {report_id}'s two phases really are different",
          answered(lambda: tuple(s.do for s in one.to_ask) != tuple(s.do for s in one.to_take)))
    check(f"and {report_id}'s asking phase ends by triggering the build",
          answered(lambda: one.to_ask[-1].do in (pages.CLICK, pages.WAIT_FOR)))

# **WHAT EACH ASKING PHASE ACTUALLY PRESSES, WRITTEN OUT.** A check that looked for
# the words "Submit" or "Request" anywhere passed on four of the five and failed on
# the fifth for no good reason -- a pattern standing in for a fact. These are the
# facts.
ASKS_BY = {
    "fk_orders": "Submit",
    "fk_returns": "Request Download",
    "fk_payments": "Submit",
    "fk_views": "Request Listings Report",
    "fk_listings": "Download Listing File",
}
for report_id, pressed in sorted(ASKS_BY.items()):
    check(f"{report_id} is asked for by pressing {pressed!r}",
          answered(lambda: any((s.find.what if s.find else "") == pressed for s in tool.recipe(report_id).to_ask)))
    # **AND THE TAKING PHASE DOES NOT PRESS IT AGAIN**, which on Flipkart would
    # spend one of twenty requests a day and leave two reports building.
    check(f"and {report_id}'s taking phase never presses it again",
          answered(lambda: not any((s.find.what if s.find else "") == pressed for s in tool.recipe(report_id).to_take)))

# **A ONE-SHOT REPORT IS UNCHANGED BY BEING ASKED TO COLLECT.** A caller that gets
# it wrong fetches the report rather than doing nothing, which is the safer way
# round.
check("asking a one-shot report to collect changes nothing",
      answered(lambda: tool.steps_for("me_catalog", PANEL, collecting=True) == tool.steps_for("me_catalog", PANEL)))
# **AND WHICH HALF IS WHICH, not merely that they differ.** Swapped, the first run
# would collect a report nobody had asked for and the second would submit -- so
# every day would end with a request in flight and no file, for ever.
check("not collecting gives the ASKING steps",
      answered(lambda: tool.steps_for("fk_views", PANEL, collecting=False) == tool.recipe("fk_views").to_ask))
check("and collecting gives the TAKING steps",
      answered(lambda: tool.steps_for("fk_views", PANEL, collecting=True) == tool.recipe("fk_views").to_take))
check("and the two really are different",
      answered(lambda: tool.steps_for("fk_views", PANEL, collecting=True) != tool.steps_for("fk_views", PANEL)))

# ------------------------------ EXACTLY WHICH LOOKUPS MATCH LOOSELY

# **A LOOSE MATCH IS HOW NINE DAYS OF PAYMENTS WERE LOST**, so each one is named
# here rather than counted. All three are headings or statuses the platform
# writes in its own case and padding -- never the name of a thing to click.
# `EXPORTED FILES` used to be a fourth and is gone: the list it named never
# changes without the page being loaded again, so waiting on it was waiting for
# something that could not happen.
loose = {s.find.what for r in tool.RECIPES.values()
         for s in (r.to_ask + r.to_take) if s.find is not None and not s.find.exact}
# **AND TWO MORE SINCE 2026-09-14, both measured and both for one reason: the
# icon inside the button puts a word on the end of its own words.** The traffic
# report's button reads `Request Listings Reportdownload`, and turns into
# `Download Listings Reportdownload` once the report has been asked for. Asked
# for exactly, neither matches anything at all.
# **AND A SIXTH THE SAME DAY, FOR THE SAME ICON REASON: THE REPORTS CENTRE ROW'S
# DOWNLOAD.** Measured on his own `Orders | Sep 12 2026 To Sep 13 2026 |
# Generated` row: a real `<button>` whose words read `downloadDownload`. Asked for
# exactly, the collect found nothing with the finished file on the screen.
# **It is not the loose `Download` removed below**, which was Meesho's inventory
# page, read as ANY text, where a sentence matched too: this one is asked of
# CONTROLS only, and only on the row pinned by the day and the report's own kind
# -- and several matches there are still refused, never guessed between. The
# reference matches it the same way (`content/flipkart.js:1476-1481`).
# **AND A SEVENTH ON 2026-09-15: THE CAMPAIGN'S OWN ID, ON FLIPKART'S CAMPAIGN
# SUGGESTION.** An id belongs to one campaign only, so a loose match on it cannot
# pick another campaign; the suggestion carries the campaign's name beside the id,
# so an exact match would find nothing. The reference presses the smallest element
# containing the id (`content/flipkart.js` `_handleFkAdsOverall`). **MEASURED ON
# HIS PAGE 2026-09-15:** the lookup found the `div.subTitle` reading `ID <id>`, the
# one leaf holding it; several matches are still refused, never guessed between.
check("only these eight things are matched loosely, and no others",
      answered(lambda: loose == {"successfully", "Generated", "files ready",
                                 "Request Listings Report", "Download Listings Report",
                                 "Download", "{campaign}", "Showing for duration"}))
# **TWO OF THEM ARE WORDS THE PLATFORM SAYS**, written in its own case to report
# what has happened -- never the name of a thing to press. `Download` used to be
# a third and is gone: read loosely on his own inventory page it found TWO -- the
# button, and the line above it reading "Download file with existing stock" -- so
# the stock file could never have been fetched at all.
#
# **THE THIRD IS PRESSED, AND IT IS THE ONE EXCEPTION**, with a reason: on the
# returns page the whole label of the control IS a count -- "0/0 files ready" --
# so there is no exact wording to match. It is asked for on something PRESSABLE,
# which is what keeps it from matching the sentence elsewhere on that page that
# also says "files ready".
# **AND A SECOND SINCE 2026-09-14, with its own measured reason.** The traffic
# report's request button is a real `<button>` whose words read
# `Request Listings Reportdownload` -- the trailing word is the icon inside it.
# **There is nothing else on that page carrying those words**, so the loose match
# cannot pick the wrong thing; asked for exactly it picks nothing at all.
check("the three loose things that are pressed each have a reason written down",
      answered(lambda: {s.find.what for r in tool.RECIPES.values()
                        for s in (r.to_ask + r.to_take)
                        if s.do == pages.CLICK and s.find is not None and not s.find.exact}
               == {"files ready", "Request Listings Report", "{campaign}"}))
# **AND NOTHING THAT IS CLICKED IS MATCHED LOOSELY.** Waiting for a heading
# loosely is safe; clicking on a loose match is the coin toss.
PRESSED_LOOSELY = ("files ready", "Request Listings Report", "{campaign}")
# **AND ONE THING IS PRESSED LIKE A MOUSE -- BUTTON DOWN, BUTTON UP, CLICK -- AND IT
# IS MEASURED (2026-09-15).** Flipkart's campaign suggestion picks on button down;
# a bare click left the list open. His ruling: a flag on that one step, not a
# change to every press.
check("only the campaign suggestion is pressed like a mouse",
      answered(lambda: sorted((r, s.find.what) for r in tool.every_recipe()
                              for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                              if s.press_like_a_mouse) == [("fk_ads_overall", "{campaign}")]))
check("everything else that is CLICKED is matched exactly",
      answered(lambda: all(s.find.exact for r in tool.RECIPES.values()
          for s in (r.to_ask + r.to_take)
          if s.do == pages.CLICK and s.find is not None
          and s.find.what not in PRESSED_LOOSELY)))

# ---------------------- FLIPKART'S REPORTS CENTRE NEEDS TWO DAYS, NOT ONE

# **Flipkart requires the start strictly before the end.** A single-day range is
# refused by a Submit that does nothing at all, with no message.
rc_range = [s for s in tool.recipe("fk_orders").to_ask if s.do == pages.PICK_RANGE][0]
check("the reports centre asks for a two-day range", answered(lambda: rc_range.range_days == 2))
fk_claims_range = [s for s in tool.recipe("fk_claims").to_take if s.do == pages.PICK_RANGE][0]
check("Flipkart claims ask for thirty days ending on the day, because one day's file is nearly always empty (A86)",
      answered(lambda: fk_claims_range.range_days == 30))
me_range = [s for s in tool.recipe("me_orders").to_take if s.do == pages.PICK_RANGE][0]
check("while Meesho asks for the one day", answered(lambda: me_range.range_days == 1))
check("and a range of no days at all is refused",
      answered(lambda: pages.why_step_is_refused(pages.Step(pages.PICK_RANGE, range_days=0, why="x")) is not None))
check("and only a range step may say how many days it covers",
      answered(lambda: pages.why_step_is_refused(pages.Step(pages.GO, address="a", range_days=2, why="x")) is not None))

# ------------------------------------ THE LIVE FIX: "Custom Dates" is gone

# **READ OFF HIS OWN FLIPKART ON 2026-08-27.** The words "Custom Dates" do not
# exist on the traffic report page any more; Flipkart replaced the button with a
# dropdown whose label is one word. That is the whole of a 29-day outage.
views = tool.recipe("fk_views")
check("the traffic report no longer looks for 'Custom Dates'",
      answered(lambda: not any("Custom Dates" in (s.find.what if s.find else "") for s in views.to_ask)))
check("it looks for the dropdown Flipkart actually has now",
      answered(lambda: any((s.find.what if s.find else "") == "Custom" for s in views.to_ask)))
# **AND MATCHED EXACTLY**, because a loose match for "custom" also hits the
# "Customer Segments" tab sitting beside it -- the chart-legend trap again.
# **AND THE CHIP ITSELF IS STILL EXACT, which is the part that matters:** a loose
# match for "custom" also hits the `Customer Segments` tab sitting beside it.
# **The two listings-report buttons are the named exceptions**, each with the
# icon-word measured on the end of it.
# **THE DAY CHOSEN IS READ BACK BEFORE ANYTHING IS REQUESTED OR TAKEN (AJ10, 2 Nov 2026, W7).** After `Done` the page says `Showing for duration: 31 Oct 2026`; Flipkart is known to clamp a range to the latest day it has, and a file of the wrong day is worse than none.
check("the traffic report reads the day chosen back off the page right after Done, in both phases, in Flipkart's own wording of the day it is about",
      answered(lambda: all(
          phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Done"][0] + 1].do == pages.WAIT_FOR
          and phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Done"][0] + 1].find.what == "Showing for duration"
          and phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Done"][0] + 1].find.near == "Showing for duration: {day_in_words}"
          and phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Done"][0] + 1].find.day_in_words_is == "flipkart"
          and phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Done"][0] + 1].find.day_in_words_of == pages.THE_DAY_IT_IS_ABOUT
          for phase in (views.to_ask, views.to_take))))
check("and right after that the listings table is put on the All chip under Others, in both phases, before any report button is looked for (the button is drawn on All only; it failed on Losing Conversion, 2 Nov)",
      answered(lambda: all(
          phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Showing for duration"][0] + 1].do == pages.CLICK
          and phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Showing for duration"][0] + 1].find.what == "All"
          and phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Showing for duration"][0] + 1].find.near == "Others"
          and phase[[i for i, s in enumerate(phase) if s.find is not None and s.find.what == "Showing for duration"][0] + 1].find.exact
          and [i for i, s in enumerate(phase) if s.find is not None and s.find.what == "All"][0]
          < [i for i, s in enumerate(phase) if s.find is not None and "Listings Report" in s.find.what][0]
          for phase in (views.to_ask, views.to_take))))
check("and the chip matches exactly, or it would also hit 'Customer Segments'",
      answered(lambda: all(s.find.exact for s in views.to_ask
                           if s.find is not None
                           and "Listings Report" not in s.find.what and s.find.what != "Showing for duration")))
check("the page is waited on for EITHER listings button before the look, each matched loosely, and the request press still skips only on the download button (AJ11b)",
      answered(lambda: (lambda ask, i: ask[i].do == pages.WAIT_FOR and ask[i + 1].do == pages.CLICK
                        and ask[i].find.what == "Request Listings Report" and not ask[i].find.exact
                        and ask[i].or_find.what == "Download Listings Report" and not ask[i].or_find.exact
                        and ask[i + 1].find.what == "Request Listings Report" and not ask[i + 1].find.exact
                        and ask[i + 1].only_if_absent.what == "Download Listings Report" and not ask[i + 1].only_if_absent.exact
                        and not any(s.only_if_absent is not None for s in views.to_take))(
          views.to_ask, [j for j, s in enumerate(views.to_ask) if s.do == pages.WAIT_FOR and s.find is not None and s.find.what == "Request Listings Report"][0])))
check("and still asks for the listings report, which has not changed",
      answered(lambda: any("Request Listings Report" in (s.find.what if s.find else "") for s in views.to_ask)))
# **AND ASKS FOR ALL OF IT AS SOMETHING PRESSABLE, NEVER AS A CONTROL.**
#
# **THIS IS WHAT THE FIRST FLIPKART RUN THIS PRODUCT EVER MADE COST, 2026-09-11.**
# It failed saying *"could not find the date range dropdown"*, and the control
# was on the page throughout. Read off his own panel afterwards, element by
# element: `Custom`, `Latest` and `Done` are each a `div` or a `span` with **no
# role, no control tag and `cursor: pointer`** -- and of the eighty-six pressable
# things on that page not one period chip is a button, a link or carries a role.
#
# **SO THE WHOLE PAGE IS OUTSIDE WHAT `BY_ROLE_AND_TEXT` CAN SEE**, which is the
# Meesho sidebar fault on the other portal. Held here so it cannot come back:
# a lookup on this recipe asking for a control again goes red.
# **EXCEPT THE TAB ITSELF, WHICH REALLY IS A CONTROL -- measured 2026-09-14.**
# `Traffic Report` is a `button` carrying `role="tab"`, the only thing on this
# page that is not a bare div. Everything else stays pressable-only.
check("every lookup on the traffic report asks for something PRESSABLE, except the tab",
      answered(lambda: all(s.find.how == pages.BY_PRESSABLE_TEXT
                           for s in (views.to_ask + views.to_take)
                           if s.find is not None and s.find.what not in ("Traffic Report", "Showing for duration"))))
check("and the tab is asked for as the control it really is",
      answered(lambda: all(s.find.how == pages.BY_ROLE_AND_TEXT
                           for s in (views.to_ask + views.to_take)
                           if s.find is not None and s.find.what == "Traffic Report")))
# **AND THE RANGE IS ACCEPTED IN BOTH PHASES, because nothing is drawn until it
# is.** With the period on `Latest` there is no request button and no download
# button anywhere on the page -- only the app's own stylesheet carrying the
# classes for a component it has not drawn.
check("and both phases accept the range, which is what draws the two buttons",
      answered(lambda: all(any((s.find.what if s.find else "") == "Done" for s in phase)
                           for phase in (views.to_ask, views.to_take))))
# **AND THE ADDRESS CARRIES THE THREE PIECES THE PAGE DEFAULTS WRONG WITHOUT.**
# Measured twice on 2026-09-11: without them Flipkart draws `selectedPeriod=weekly`
# over a whole week and `activeProductType=significant_visibility_drop`, a filtered
# slice of his catalogue -- a real, signed-in, fully drawn report of the wrong
# scope, which a file fetched from it would have been believed to be.
check("and the traffic address asks for one latest day over the whole catalogue",
      answered(lambda: all(piece in views.to_ask[0].address
                           for piece in ("selectedPeriod=latest", "activeProductType=ALL"))))

# ----------------------- WHAT FLIPKART NOW BUILDS INSIDE THE PAGE

check("the two reports Flipkart builds inside the page are named",
      answered(lambda: set(tool.BUILDS_IN_THE_PAGE_SINCE) == {"fk_orders", "fk_returns"}))
check("with the day it started", answered(lambda: tool.BUILDS_IN_THE_PAGE_SINCE["fk_orders"] == "2026-08-22"))
check("and both are real reports", answered(lambda: all(r in tool.RECIPES for r in tool.BUILDS_IN_THE_PAGE_SINCE)))

# ------------------------------------------ nothing of one seller's is here

SOURCE = Path(tool.__file__).read_text(encoding="utf-8")
check("the seller's own panel name is not in this file", answered(lambda: "xuptj" not in SOURCE))
check("and no seller's business name", answered(lambda: "rumee" not in SOURCE.lower()))
# **MEESHO KEEPS ITS SECTIONS UNDER DIFFERENT ADDRESSES, and there is no single
# prefix.** Orders under `fulfillment`, payments under `payouts`, the stock file
# under `services`, the dashboard under `growth`. Read live on 2026-08-28 after
# `…/growth/<slug>/orders` drew NOTHING AT ALL four times running -- Meesho does
# not refuse an address it does not know, it serves a page that never finishes.
check("every Meesho section leaves room for the seller's own slug",
      answered(lambda: all("{panel}" in one
                           for one in (tool.FULFILMENT, tool.PAYOUTS, tool.SERVICES))))
check("orders and returns are under fulfillment",
      answered(lambda: "/fulfillment/" in tool.FULFILMENT))
check("payments are under payouts, not with them",
      answered(lambda: "/payouts/" in tool.PAYOUTS and tool.PAYOUTS != tool.FULFILMENT))
check("and the stock file is under services, not with either",
      answered(lambda: "/services/" in tool.SERVICES and tool.SERVICES != tool.FULFILMENT))
# **THE ONE THAT WOULD HAVE CAUGHT THE FAULT:** every Meesho report must go to the
# section it really lives in.
WHERE_EACH_GOES = {
    "me_orders": "/fulfillment/", "me_returns": "/fulfillment/",
    "me_claims": "/fulfillment/",
    "me_payments": "/payouts/", "me_catalog": "/services/",
}
check("each Meesho report goes to the section it really lives in",
      answered(lambda: all(
          any(section in s.address for s in tool.RECIPES[r].to_take if s.address)
          for r, section in WHERE_EACH_GOES.items())))
check("and not one of them is asked for under the dashboard's own section",
      answered(lambda: not any(
          "/growth/" in s.address
          for r in WHERE_EACH_GOES for s in tool.RECIPES[r].to_take if s.address)))
# **THE TAB IS PART OF THE ADDRESS ON RETURNS**, and it is the one carrying what
# has actually come back.
check("returns names the tab it needs in the address itself",
      answered(lambda: any("returnTracking" in s.address
                           for s in tool.RECIPES["me_returns"].to_take if s.address)))
check("a Meesho recipe asked for without one is refused", answered(lambda: refuses(lambda: tool.steps_for("me_orders", ""))))
check("with a reason saying it is the seller's own data",
      answered(lambda: "seller's own data" in said(lambda: tool.steps_for("me_orders", ""))))
# **FLIPKART NEEDS NONE**, so it is not asked for -- a requirement that applies to
# one platform must not block the other.
check("while a Flipkart recipe needs no panel name at all",
      answered(lambda: tool.steps_for("fk_claims", "")[0].address.startswith("https://seller.flipkart.com/")))
check("the panel name really is filled in", answered(lambda: PANEL in tool.steps_for("me_orders", PANEL)[0].address))
check("a report with no recipe is refused", answered(lambda: refuses(lambda: tool.recipe("me_nonsense"))))
check("and so is asking for its steps", answered(lambda: refuses(lambda: tool.steps_for("me_nonsense", PANEL))))

# ------------------------------------------- reached by address, every one

for report_id in tool.every_recipe():
    # **ASKED THROUGH `answered`, BECAUSE `steps_for` CAN NOW REFUSE.** It reads
    # the whole recipe before it hands out a step -- one naming the wrong
    # portal's wording of a day is refused there rather than walked -- and a call
    # made outside this guard ends the whole run with a traceback the moment
    # somebody puts that fault in. **A run that stops is not a check going red**,
    # which is the exact fault this file's own `answered` was written for. Found
    # by putting that fault back and watching this file fall over instead of
    # going red.
    first = answered(lambda: tool.steps_for(report_id, PANEL)[0])
    check(f"{report_id} reaches its page by address rather than by clicking about",
          answered(lambda: first.do == pages.GO and first.address.startswith("https://")))

# ------------------------------------------- which platform needs a browser

# **THESE TWO SAID "STILL NEED A BROWSER" AND COUNTED RECIPES, WHICH IS NOT THE
# SAME NUMBER.** `reports.py` declares fourteen Flipkart reports and seven Meesho
# ones on this door. Thirteen and four had a recipe. So both checks were green
# while four declared reports had nothing at all behind them, and nothing
# anywhere in the project said so -- the door was being measured by what it had
# built rather than by what it had been asked for. They now say what they count,
# and the coverage check below is the one that holds the two together.
check("fifteen Flipkart reports can be fetched by this door -- all of them, since the keywords (2026-09-15)",
      answered(lambda: len(tool.on_the_browser_door_for("flipkart")) == 15))
check("and ten Meesho ones, now that the views card, the ads sweep and the quality page are built (N025)",
      answered(lambda: len(tool.on_the_browser_door_for("meesho")) == 10))
# **AMAZON NEEDS NONE, and that is the number the others should fall to.**
check("Amazon needs the browser for nine reports (the ads included): the traffic by child item, All Listings, Referral Fee Preview (lane 1 jobs 7 and 8), and returns, SAFE-T claims, orders, settlements and account health (N018); only the suppressed listings still use the API",
      answered(lambda: tool.on_the_browser_door_for("amazon") == ("az_ads", "az_claims", "az_fee_preview", "az_health", "az_listings", "az_orders", "az_returns", "az_settlements", "az_traffic")))
# **THE TWO-PHASE AMAZON WALK (lane 1 job 8): Inventory Reports, Request Report, then Download from the same list.** Amazon builds the file (up to 45 minutes,
# once in 24 hours) and shows a row that goes In Progress -> Done, or is Cancelled. The page itself has not been looked at: every control name below is
# the sample's and the brief's, and the first live walk must confirm the page's wording (see DONE_AP8).
for az_id, az_name, az_minutes in (("az_listings", "All Listings Report", 30), ("az_fee_preview", "Referral Fee Preview Report", 45)):
    two = answered(lambda: tool.RECIPES[az_id])
    ask = two.to_ask if two else ()
    take = two.to_take if two else ()
    check(f"{az_id} is a two-phase walk: ask, then come back for it, with the minutes Amazon says on the log",
          two is not None and two.two_phase and len(ask) == 5 and len(take) == 3 and two.ready_in_minutes == az_minutes)
    check(f"{az_id} opens Inventory Reports (Products > Product reports) for both phases, and the address carries nothing of the seller's own",
          bool(ask) and bool(take) and ask[0].do == pages.GO and take[0].do == pages.GO
          and ask[0].address == take[0].address == "https://sellercentral.amazon.in/listing/reports"
          and answered(lambda: len(tool.steps_for(az_id, "")) == 5))
    # **THE LIVE PAGE (seen 26 Oct 2026, N018) IS NOT "A REQUEST BUTTON BESIDE EACH REPORT'S NAME":** a `Select Report Type` dropdown (a `kat-dropdown`, its options inside an open shadow root) is
    # opened and the report's own words pressed, and only then does a `Request Report` button appear below it.
    check(f"{az_id} opens the report type dropdown, presses the words {az_name}, then the one Request Report button -- never another report's button",
          len(ask) == 5 and [s.do for s in ask[1:]] == [pages.WAIT_FOR, pages.CLICK, pages.CLICK, pages.CLICK]
          and ask[2].find.what == "Select Report Type" and ask[1].find == ask[2].find
          and ask[3].find.what == az_name and ask[3].find.how == pages.BY_PRESSABLE_TEXT
          and ask[4].find.what == "Request Report" and ask[4].find.how == pages.BY_PRESSABLE_TEXT and ask[4].find.near == "")
    check(f"{az_id} takes only the Download button of the {az_name} row requested on the run's own day, so an old finished row is never taken for today's "
          "and a Cancelled or In Progress row, which has no Download button, is never pressed; the failure names Cancelled",
          len(take) == 3 and take[1].do == pages.WAIT_FOR and take[2].do == pages.TAKE_FILE and take[1].find == take[2].find
          and take[2].find.what == "Download" and take[2].find.near == "{day_in_words}" and take[2].find.also_saying == az_name
          and take[2].find.day_in_words_is == "amazon" and take[2].find.day_in_words_of == pages.THE_DAY_IT_WAS_MADE
          and "Cancelled" in take[2].find.called)
check("Amazon's wording of a day is written down, with the measured day-first numeric forms for Amazon alone (N018; 05/06/2026 is two days to two readers, so no other portal may use them)",
      answered(lambda: tool.the_days_in_words("amazon", date(2026, 6, 5))
               == ("5 Jun 2026", "05 Jun 2026", "Jun 5, 2026", "Jun 05, 2026", "2026-06-05", "5 June 2026", "5 Jun, 2026", "05 Jun, 2026", "05/06/26", "05/06/2026", "5/6/2026")))
# **AMAZON RETURNS THROUGH THE BROWSER (N018, 26 Oct 2026), measured on his own Seller Central:** Orders > Order reports > Seller fulfilled return reports (`/returns/report`)
# opens on "All Returns" and "last day" (yesterday); the button is a real `<button>` reading `Request`; the finished list is one row per request with ONE `Download` link
# (a TSV) and a "Requested On" that reads `25 October 2026 at 10:31:17 pm IST`.
AZR = answered(lambda: tool.RECIPES["az_returns"])
AZR_ASK = AZR.to_ask if AZR else ()
AZR_TAKE = AZR.to_take if AZR else ()
check("az_returns is a two-phase walk: four steps to ask (the exact day typed before Request), three to take",
      AZR is not None and AZR.two_phase and len(AZR_ASK) == 4 and len(AZR_TAKE) == 3)
check("az_returns asks for the exact day: it chooses Exact dates and types the day month/day/year into the two boxes, between waiting for the page and pressing Request (AJ12, R168)",
      len(AZR_ASK) == 4 and AZR_ASK[2].do == pages.PICK_RANGE and AZR_ASK[2].choose_first == "Exact dates"
      and AZR_ASK[2].typed_as == "{mm}/{dd}/{yyyy}" and AZR_ASK[2].range_days == 1)
check("az_returns opens the Seller fulfilled return reports page for both phases, the address carrying nothing of the seller's own",
      bool(AZR_ASK) and bool(AZR_TAKE) and AZR_ASK[0].do == pages.GO and AZR_TAKE[0].do == pages.GO
      and AZR_ASK[0].address == AZR_TAKE[0].address == "https://sellercentral.amazon.in/returns/report")
check("az_returns presses only the one real Request button, never a neighbour",
      len(AZR_ASK) == 4 and AZR_ASK[3].do == pages.CLICK and AZR_ASK[3].find.how == pages.BY_ROLE_AND_TEXT and AZR_ASK[3].find.what == "Request"
      and AZR_ASK[1].do == pages.WAIT_FOR and AZR_ASK[1].find == AZR_ASK[3].find)
# **THE ROW IS NAMED BY THE DAY IT COVERS, IN ITS ONE-DAY WORDING (AJ12, R168) -- NOT YET SEEN LIVE.** Several owed days are asked on the same run, so "made today" would name them all; and the one-day wording is the strict one, so an old
# rolling "last day" row is never taken for the day.
check("az_returns takes only the Download of the All Returns row that covers the day, in Amazon's one-day row wording, so an old row is never taken for the day",
      len(AZR_TAKE) == 3 and AZR_TAKE[2].do == pages.TAKE_FILE and AZR_TAKE[1].find == AZR_TAKE[2].find
      and AZR_TAKE[2].find.what == ".tsv" and AZR_TAKE[2].find.near == "{day_in_words}" and AZR_TAKE[2].find.also_saying == "All Returns"
      and AZR_TAKE[2].find.how == pages.BY_THE_LINK_ENDING
      and AZR_TAKE[2].find.day_in_words_is == "amazon-one-day" and AZR_TAKE[2].find.day_in_words_of == pages.THE_DAY_IT_IS_ABOUT)
# **AMAZON'S ORDER REPORTS AND SETTLEMENT STATEMENTS DATE A ROW WITH NUMBERS ONLY (N018, seen 26 Oct 2026; Control's ruling of the same day).** Order report rows read
# `26/10/26, 6:36:33 am India Standard Time`, and statement rows `13/10/2026 – 20/10/2026`, `6/10/2026 – 13/10/2026`, `29/9/2026 – 6/10/2026`: the DAY COMES FIRST (19/10, 20/10, 26/10
# can only be day-first) and neither the day nor the month carries a nought on the statements. This is the MEASURED EXCEPTION to the rule against purely numeric spellings, for
# Amazon's India panel only.
check("Amazon's day-first numeric spellings are written down: dd/mm/yy (orders), dd/mm/yyyy, and d/m/yyyy with no noughts (statements)",
      answered(lambda: {"06/10/26", "06/10/2026", "6/10/2026"} <= set(tool.the_days_in_words("amazon", date(2026, 10, 6))))
      and answered(lambda: "29/9/2026" in tool.the_days_in_words("amazon", date(2026, 9, 29))))
check("THE NUMERIC EXCEPTION IS AMAZON'S ALONE: no other platform's wording uses the two-digit year or the nought-free month, so no other portal's row can be matched on a day/month guess",
      answered(lambda: all("{yy}" not in shape and "{m}" not in shape
                           for whose, shapes in tool.HOW_A_DAY_IS_WRITTEN.items() if tool.portal_of_wording(whose) != "amazon" for shape in shapes))
      and answered(lambda: any("{yy}" in shape for shape in tool.HOW_A_DAY_IS_WRITTEN["amazon"])))
check("Amazon writes a requested-on day with the whole month name (25 October 2026), and that spelling is one of the day's spellings",
      answered(lambda: "25 October 2026" in tool.the_days_in_words("amazon", date(2026, 10, 25))))
# **AMAZON SAFE-T CLAIMS THROUGH THE BROWSER (N018, 26 Oct 2026), measured on his own Seller Central:** Orders > Manage claims > Manage SAFE-T claims > Download the SAFE-T Report
# (`/safet-claims/reports`). Two dropdowns read `Choose Report Type` (Refund & Replacement, SAFE-T Claims) and `Choose Report Dates` (Yesterday, Last 7 / 30 / 60 days, Exact dates), then a
# `Generate Report` button; the list below reads `SAFE-T Claims Report | Aug 27, 2026 to Oct 26, 2026 | Oct 26, 2026, 06:45:36 AM GMT+5:30 | Download`. The options are CHOSEN BY PRESSING
# the words, one press to open and one on the option -- no new kind of step is needed.
AZC = answered(lambda: tool.RECIPES["az_claims"])
AZC_ASK = AZC.to_ask if AZC else ()
AZC_TAKE = AZC.to_take if AZC else ()
check("az_claims is a two-phase walk: seven steps to ask, three to take",
      AZC is not None and AZC.two_phase and len(AZC_ASK) == 7 and len(AZC_TAKE) == 3)
check("az_claims opens the SAFE-T report page for both phases, the address carrying nothing of the seller's own",
      bool(AZC_ASK) and bool(AZC_TAKE) and AZC_ASK[0].do == pages.GO and AZC_TAKE[0].do == pages.GO
      and AZC_ASK[0].address == AZC_TAKE[0].address == "https://sellercentral.amazon.in/safet-claims/reports")
check("az_claims chooses SAFE-T Claims and then the last 30 days, each by opening its dropdown and pressing the option's own words, and presses Generate Report last",
      len(AZC_ASK) == 7 and [s.do for s in AZC_ASK[2:]] == [pages.CLICK] * 5
      and [s.find.what for s in AZC_ASK[2:]] == ["Choose Report Type", "SAFE-T Claims", "Choose Report Dates", "Last 30 days", "Generate Report"]
      and AZC_ASK[1].do == pages.WAIT_FOR and AZC_ASK[1].find == AZC_ASK[2].find)
check("az_claims takes only the Download of the SAFE-T Claims Report row made on the run's own day, never the Refund & Replacement one or an old one",
      len(AZC_TAKE) == 3 and AZC_TAKE[2].do == pages.TAKE_FILE and AZC_TAKE[1].find == AZC_TAKE[2].find
      and AZC_TAKE[2].find.what == "Download" and AZC_TAKE[2].find.near == "{day_in_words}" and AZC_TAKE[2].find.also_saying == "SAFE-T Claims Report"
      and AZC_TAKE[2].find.day_in_words_is == "amazon" and AZC_TAKE[2].find.day_in_words_of == pages.THE_DAY_IT_WAS_MADE)
check("az_claims is not asked a second time in a day: the Generate Report press is skipped when today's SAFE-T Claims Report row is there, the row looked for by Amazon's day wording and the day it was made",
      len(AZC_ASK) == 7 and AZC_ASK[6].only_if_absent is not None and AZC_ASK[6].only_if_absent.what == "Download"
      and AZC_ASK[6].only_if_absent.near == "{day_in_words}" and AZC_ASK[6].only_if_absent.also_saying == "SAFE-T Claims Report"
      and AZC_ASK[6].only_if_absent.day_in_words_is == "amazon" and AZC_ASK[6].only_if_absent.day_in_words_of == pages.THE_DAY_IT_WAS_MADE)
# **AMAZON ORDERS THROUGH THE BROWSER (N018, 26 Oct 2026), measured on his own Seller Central:** Orders > Order reports > All Orders (`/order-reports-and-feeds/reports/allOrders`). A radio reads
# `Last Updated Date`, the date range opens on `Date range: Last day`, a real button reads `Request`; the list below reads `Last Updated Date | <batch> | 19/10/26, 6:36:33 am ... | 26/10/26,
# 6:36:33 am India Standard Time | Ready | Download` and takes about 40 seconds. **NOT YET RUN LIVE.**
AZO = answered(lambda: tool.RECIPES["az_orders"])
AZO_ASK = AZO.to_ask if AZO else ()
AZO_TAKE = AZO.to_take if AZO else ()
check("az_orders is a two-phase walk: six steps to ask, two to take",
      AZO is not None and AZO.two_phase and len(AZO_ASK) == 6 and len(AZO_TAKE) == 2)
check("az_orders opens the All Orders report page for both phases, the address carrying nothing of the seller's own",
      bool(AZO_ASK) and bool(AZO_TAKE) and AZO_ASK[0].do == pages.GO and AZO_TAKE[0].do == pages.GO
      and AZO_ASK[0].address == AZO_TAKE[0].address == "https://sellercentral.amazon.in/order-reports-and-feeds/reports/allOrders")
check("az_orders asks for the report by LAST UPDATED date (the way the order reader keys it), types the exact days, reads the finished rows already listed, and presses the one real Request button last",
      len(AZO_ASK) == 6 and [s.do for s in AZO_ASK[1:]] == [pages.WAIT_FOR, pages.CLICK, pages.PICK_RANGE, pages.NOTE_THE_ROWS, pages.CLICK]
      and AZO_ASK[2].find.what == "Last Updated Date" and AZO_ASK[1].find == AZO_ASK[2].find
      and AZO_ASK[3].choose_first == "Exact dates"
      and AZO_ASK[5].find.how == pages.BY_PRESSABLE_TEXT and AZO_ASK[5].find.what == "Request")
# **"REQUEST REPORT" IS THE SECTION HEADING (a collapse toggle), THE BUTTON READS EXACTLY "REQUEST" (his screenshot and console, 27 Oct 2026):** pressing the heading logged "Asked for it" and made no row.
check("az_orders never presses the Request Report heading: its button is looked for by the exact words Request",
      len(AZO_ASK) == 6 and AZO_ASK[5].find.what == "Request" and "Request Report" not in AZO_ASK[5].find.called)
# **R1200, Control's answer of 23 Dec 2026: NEVER A ROW PICKED BY ITS DAY ALONE** (last night's file shows the same days). The rows already listed are read just before the press; the collect takes only a finished row that was not among them.
check("az_orders reads the finished rows just before the press and takes only the finished row that was not among them, never one named by its day",
      len(AZO_TAKE) == 2 and AZO_TAKE[1].do == pages.TAKE_THE_NEW_ROW and AZO_TAKE[1].find.what == "Download"
      and AZO_TAKE[1].find.near == "" and AZO_TAKE[1].find.day_in_words_is == "" and AZO_TAKE[1].find.also_saying == "Last Updated Date"
      and AZO_ASK[4].find.what == "Download" and AZO_ASK[4].find.also_saying == "Last Updated Date" and AZO_ASK[4].find.near == "")
# **AMAZON SETTLEMENTS THROUGH THE BROWSER (N018, 26 Oct 2026; Control's ruling of the same day):** Finance > Manage payments > All Statements (`/payments/past-settlements`): one row per WEEKLY statement, `13/10/2026 – 20/10/2026`,
# each closed one with a `Download Flat File V2` button. Nothing is asked for. **EVERY CLOSED STATEMENT THE LIST SHOWS THAT THE SELLER'S DRIVE DOES NOT ALREADY HOLD IS TAKEN (not just the newest, not named by a day)**, each filed under the day it ENDED, so a missed
# run or a late-closed week is picked up next time; when none is new there is nothing to fetch. **NOT YET RUN LIVE.**
AZS = answered(lambda: tool.RECIPES["az_settlements"])
AZS_STEPS = AZS.to_take if AZS else ()
check("az_settlements is a one-phase take of three steps: nothing to ask for, Amazon already made the statement",
      AZS is not None and not AZS.two_phase and len(AZS_STEPS) == 3)
check("az_settlements opens All Statements, waits for the statements table ITSELF (its Statement Period heading), then takes",
      len(AZS_STEPS) == 3 and AZS_STEPS[0].do == pages.GO and AZS_STEPS[0].address == "https://sellercentral.amazon.in/payments/past-settlements"
      and AZS_STEPS[1].do == pages.WAIT_FOR and AZS_STEPS[1].find.what == "Statement Period" and AZS_STEPS[1].none_means_nothing_to_fetch == ""
      and AZS_STEPS[2].do == pages.TAKE_EVERY_NEW)
check("az_settlements takes EVERY closed statement's Download Flat File V2 that Drive does not already hold, NOT named by any day (a day would skip a week closed late or a missed run)",
      len(AZS_STEPS) == 3 and AZS_STEPS[2].find.what == "Download Flat File V2" and AZS_STEPS[2].find.how == pages.BY_PRESSABLE_TEXT
      and AZS_STEPS[2].find.near == "" and AZS_STEPS[2].find.day_in_words_is == "")
check("and when no closed statement is new that is NOTHING TO FETCH in words, never a failure, only because the table was waited for on the step before",
      len(AZS_STEPS) == 3 and "nothing to fetch" in AZS_STEPS[2].none_means_nothing_to_fetch and AZS_STEPS[1].find.how == pages.BY_TEXT)
check("only that one step may say that nothing new is nothing to fetch, across every recipe",
      answered(lambda: [(r, i) for r in tool.every_recipe() for i, s in enumerate(tool.recipe(r).to_ask + tool.recipe(r).to_take) if s.none_means_nothing_to_fetch] == [("az_settlements", 2)]))
# **AMAZON'S ACCOUNT HEALTH THROUGH THE BROWSER (N018, his ruling D726), read off his own Seller Central on 26 Oct 2026:** Account health > Manage account health (`/performance/dashboard`) shows the rating (a whole number,
# beside its label) and four rates (`1.4%`, with `2 of 111 orders` and `30 days` in the same card, which is why a rate is read as a PERCENTAGE). No download: the day is written as its own one-row file.
AZH = answered(lambda: tool.RECIPES["az_health"])
AZH_STEPS = AZH.to_take if AZH else ()
check("az_health is a one-phase read of thirteen steps: open, wait, five figures, five status words, write the day",
      AZH is not None and not AZH.two_phase and len(AZH_STEPS) == 13)
check("az_health opens the Account Health dashboard and waits for the rating label itself before reading anything",
      len(AZH_STEPS) == 13 and AZH_STEPS[0].do == pages.GO and AZH_STEPS[0].address == "https://sellercentral.amazon.in/performance/dashboard"
      and AZH_STEPS[1].do == pages.WAIT_FOR and AZH_STEPS[1].find.what == "Account Health Rating")
check("az_health reads the rating as a whole number and the four rates as percentages, each by its own label, in the order the file's columns are read",
      len(AZH_STEPS) == 13 and [s.find.what for s in AZH_STEPS[2:7]] == ["Account Health Rating", "Order Defect Rate", "Late Dispatch Rate", "Pre-fulfilment Cancel Rate", "Valid Tracking Rate"]
      and [s.reads for s in AZH_STEPS[2:7]] == ["", "percent", "percent", "percent", "percent"] and all(s.do == pages.READ_NUMBER for s in AZH_STEPS[2:7]))
check("and it ends by writing the day as its own file", len(AZH_STEPS) == 13 and AZH_STEPS[12].do == pages.ADD_TO_THE_LIST)
check("az_health then reads Amazon's own status word beside each of the five, each into a column of its own named for the label and 'Status', and a blank is not a failure",
      len(AZH_STEPS) == 13 and all(s.do == pages.READ_NUMBER and s.reads == "status" for s in AZH_STEPS[7:12])
      and [s.find.what for s in AZH_STEPS[7:12]] == ["Account Health Rating", "Order Defect Rate", "Late Dispatch Rate", "Pre-fulfilment Cancel Rate", "Valid Tracking Rate"]
      and [s.find.called for s in AZH_STEPS[7:12]] == ["Account Health Status", "Order Defect Rate Status", "Late Dispatch Rate Status", "Pre-fulfilment Cancel Rate Status", "Valid Tracking Rate Status"])
check("only the health recipe asks for a percentage or a status word, across every recipe",
      answered(lambda: sorted({r for r in tool.every_recipe() for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take) if s.reads}) == ["az_health"]))
# **AMAZON ADS THROUGH THE BROWSER (N018, his ruling D726, Control's word to build it anyway, and his word D728: AutoSync creates the saved report itself the first time), measured on his own Amazon Ads console on 26 Oct 2026:**
# advertising.amazon.in/reporting lists his saved reports; a row's `Actions` menu offers Download latest, Run, Edit, Copy, Delete; a run takes about three minutes; the row shows `Last run  26 Oct, 2026  9:40 AM IST`.
# The Create report form (`/reporting/new?templateId=campaign`) has a `Report name` box, a period button reading `Last seven days` whose presets include `Yesterday`, and `Submit`. **THE WALK CREATES THE ONE SAVED REPORT
# NAMED `Kartaan campaign by day` (Campaign template, Yesterday, once, CSV) ONLY WHEN IT IS NOT IN THE LIST, then only RUNS it and takes its latest file** -- it deletes nothing and touches no campaign, budget or spend. **NOT YET RUN LIVE.**
AZA = answered(lambda: tool.RECIPES["az_ads"])
AZA_STEPS = AZA.to_take if AZA else ()
AZA_ROW = pages.Find(pages.BY_THE_BUTTON_BESIDE, "Kartaan campaign by day", also_saying="Actions", called="the Actions menu of the saved report Kartaan campaign by day")
check("az_ads is a ONE-phase walk, so the ads site is visited once: eighteen steps (open, prove the list, create the saved report only if missing x8, wait for its row, open its Actions, Run, pause, load the list again, wait for today's row, open its Actions, take)",
      AZA is not None and not AZA.two_phase and len(AZA_STEPS) == 18 and not AZA.to_ask)
check("az_ads opens the reporting page first and again to refresh it, an address that carries nothing of the seller's own, and proves the list drew (the Create report button) before deciding anything",
      bool(AZA_STEPS) and AZA_STEPS[0].address == AZA_STEPS[14].address == "https://advertising.amazon.in/reporting" and AZA_STEPS[14].do == pages.GO
      and AZA_STEPS[1].do == pages.WAIT_FOR and AZA_STEPS[1].find.what == "Create report" and AZA_STEPS[1].only_if_absent is None)
_create = AZA_STEPS[2:10] if len(AZA_STEPS) == 18 else ()
check("THE CREATING STEPS ARE EACH DONE ONLY WHEN THE SAVED ROW IS NOT THERE: open the template, name it, choose Yesterday, submit -- the row looked for by its own name, nothing else created",
      len(_create) == 8 and all(s.only_if_absent is not None and s.only_if_absent.how == pages.BY_THE_BUTTON_BESIDE and s.only_if_absent.what == "Kartaan campaign by day"
                                for s in _create)
      and [s.do for s in _create] == [pages.GO, pages.WAIT_FOR, pages.TYPE_IN, pages.CLICK, pages.CLICK, pages.CLICK, pages.CLICK, pages.CLICK]
      and _create[0].address == "https://advertising.amazon.in/reporting/new?templateId=campaign"
      and _create[1].find.how == pages.BY_THE_CONTROL_BESIDE and _create[1].find.what == "Report name"
      and _create[2].find.how == pages.BY_THE_CONTROL_BESIDE and _create[2].find.what == "Report name" and _create[2].words == "Kartaan campaign by day"
      and [s.find.what for s in _create[3:]] == ["option-root-Date range", "option-root-Date", "Last seven days", "Last 30 days", "Submit"])
check("then it waits for the saved row (found or just made), and opens ITS Actions and presses Run only when that row does not already show today -- a report just created has run once and is not run again",
      len(AZA_STEPS) == 18 and AZA_STEPS[10].do == pages.WAIT_FOR and AZA_STEPS[10].find == AZA_ROW and AZA_STEPS[10].only_if_absent is None
      and AZA_STEPS[11].do == pages.CLICK and AZA_STEPS[11].find == AZA_ROW and AZA_STEPS[12].do == pages.CLICK and AZA_STEPS[12].find.what == "Run"
      and all(s.only_if_absent is not None and s.only_if_absent.near == "{day_in_words}" and s.only_if_absent.day_in_words_is == "amazon"
              and s.only_if_absent.day_in_words_of == pages.THE_DAY_IT_WAS_MADE for s in AZA_STEPS[11:13]))
check("only the creating steps and the run steps of ads, the asking step of the three Amazon reports that must not be asked twice in a day, and Flipkart traffic's request (not made when its report is already built), use a condition, across every recipe",
      answered(lambda: sorted({r for r in tool.every_recipe() for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take) if s.only_if_absent is not None}) == ["az_ads", "az_claims", "az_fee_preview", "az_listings", "fk_views"]))
check("and Flipkart traffic's request is the one step skipped when the Download Listings Report button is already there, in the asking phase only, with the request itself still the step it skips",
      answered(lambda: [s for s in views.to_take if s.only_if_absent is not None] == []
               and [(s.find.what, s.only_if_absent.what, s.only_if_absent.exact)
                    for s in views.to_ask if s.only_if_absent is not None]
               == [("Request Listings Report", "Download Listings Report", False)]))
check("and it takes the latest file only from a row whose LAST RUN is today AND WHOSE STATUS READS Completed, so neither yesterday's file nor a file still being made is taken (his Chrome, 27 Oct 2026: Last run shows the new time the moment Run is pressed while the status still reads Processing), after the pause and the list loaded again",
      len(AZA_STEPS) == 18 and AZA_STEPS[15].do == pages.WAIT_FOR and AZA_STEPS[15].find.how == pages.BY_TEXT and AZA_STEPS[15].find.what == "Completed"
      and AZA_STEPS[15].find.also_saying == "Kartaan campaign by day" and AZA_STEPS[15].find.near == "{day_in_words}"
      and AZA_STEPS[15].find.day_in_words_is == "amazon" and AZA_STEPS[15].find.day_in_words_of == pages.THE_DAY_IT_WAS_MADE and AZA_STEPS[15].patience == 120
      and AZA_STEPS[16].find.how == pages.BY_THE_BUTTON_BESIDE and AZA_STEPS[16].find.near == "{day_in_words}" and AZA_STEPS[16].find.what == "Kartaan campaign by day"
      and AZA_STEPS[17].do == pages.TAKE_FILE and AZA_STEPS[17].find.what == "Download latest")
check("THE RUN IS GIVEN TIME TO FINISH BEFORE THE LIST IS LOADED AGAIN: a pause of at least eight minutes after Run (the run takes about seven, 30 per-day rows, his Chrome 27 Oct 2026), so the list is loaded once the file is made and not seconds after Run",
      len(AZA_STEPS) == 18 and AZA_STEPS[13].do == pages.WAIT and AZA_STEPS[13].patience >= 480 and AZA_STEPS[13].only_if_absent is None and AZA_STEPS[14].do == pages.GO)
# **THE ADS SITE IS VISITED ONCE IN A RUN (his word, 27 Oct 2026: "this is nothing like human").** The night asks every report first and collects the two-phase ones at the END, so a two-phase ads report went to
# advertising.amazon.in to ask and again to collect, with Seller Central between. Counted here the way the night walks: each Amazon report's asking steps (or its one phase), then the collecting steps of the two-phase ones.
def _visits_to(host, steps_in_order):
    visits, there = 0, False
    for step in steps_in_order:
        if step.do != pages.GO:
            continue
        now = host in step.address
        if now and not there:
            visits += 1
        there = now
    return visits


def _a_night_of_amazon_steps():
    from reports import REPORTS as every_report
    amazon = [r.id for r in every_report if r.platform == "amazon" and r.id in tool.RECIPES]
    asking = [s for r in amazon for s in (tool.RECIPES[r].to_ask if tool.RECIPES[r].two_phase else tool.RECIPES[r].to_take)]
    collecting = [s for r in amazon if tool.RECIPES[r].two_phase for s in tool.RECIPES[r].to_take]
    return asking + collecting


check("A RUN GOES TO THE AMAZON ADS SITE EXACTLY ONCE, however many pages of it the work needs, and never comes back to it after Seller Central",
      answered(lambda: _visits_to("advertising.amazon.in", _a_night_of_amazon_steps())) == 1)
check("and the counting itself sees a second visit when there is one (so the check above could fail)",
      _visits_to("b.example", [pages.Step(pages.GO, address="https://b.example/1", patience=1, why="x"),
                               pages.Step(pages.GO, address="https://a.example/2", patience=1, why="x"),
                               pages.Step(pages.GO, address="https://b.example/3", patience=1, why="x")]) == 2)
check("Amazon's ads console writes a day like `26 Oct, 2026`, and that is one of the day's spellings",
      answered(lambda: "26 Oct, 2026" in tool.the_days_in_words("amazon", date(2026, 10, 26))))
# **MEESHO'S PRODUCT QUALITY PAGE (N025), read off his own panel on 26 Oct 2026:** side menu Quality -> `.../cataloging/<slug>/product-optimiser`, no download; the page is read, tab by tab, into ONE FILE A DAY.
MEQ = answered(lambda: tool.RECIPES["me_quality"])
MEQ_STEPS = MEQ.to_take if MEQ else ()
check("me_quality is a one-phase read of two steps: open the quality page, read it",
      MEQ is not None and not MEQ.two_phase and len(MEQ_STEPS) == 2 and MEQ_STEPS[0].do == pages.GO and MEQ_STEPS[1].do == pages.READ_THE_TABLE)
check("it opens the cataloging product-optimiser page under the seller's own panel slug, which is never written down",
      len(MEQ_STEPS) == 2 and MEQ_STEPS[0].address == "https://supplier.meesho.com/panel/v3/new/cataloging/{panel}/product-optimiser" and MEQ_STEPS[1].table == "meesho-quality")
# **THE AMAZON WALK, read against his real sample (BusinessReport-22-10-26.csv, the By Child Item report) and the address Control used.**
AZ = answered(lambda: tool.RECIPES["az_traffic"])
AZ_STEPS = AZ.to_take if AZ else ()
check("the Amazon traffic recipe is a one-phase take: nothing to ask for, the page gives the file for the day at once",
      AZ is not None and not AZ.two_phase and len(AZ_STEPS) == 3)
check("it opens Business Reports at Detail Page Sales and Traffic by Child Item, the one day in both ends of the range, written plainly",
      bool(AZ_STEPS) and AZ_STEPS[0].do == pages.GO
      and AZ_STEPS[0].address == ("https://sellercentral.amazon.in/business-reports#/report"
                                  "?id=102%3ADetailSalesTrafficByChildItem&fromDate={day}&toDate={day}")
      and "{day_in_words}" not in AZ_STEPS[0].address)
check("it waits for Download (.csv) to be on the page, then takes the file by pressing exactly that, nothing else on the page pressed",
      len(AZ_STEPS) == 3 and AZ_STEPS[1].do == pages.WAIT_FOR and AZ_STEPS[2].do == pages.TAKE_FILE
      and AZ_STEPS[1].find == AZ_STEPS[2].find and AZ_STEPS[2].find.what == "Download (.csv)"
      and AZ_STEPS[2].find.exact and AZ_STEPS[2].find.near == "")
check("the walk needs no panel name: Amazon's address carries none of the seller's own",
      answered(lambda: len(tool.steps_for("az_traffic", "")) == 3))
check("a platform this does not know is refused", answered(lambda: refuses(lambda: tool.on_the_browser_door_for("etsy"))))
# The prefix is written down, not worked out. `platform[:2]` gives "fl" for
# Flipkart while every id begins `fk_`, which answered zero -- the opposite of
# the truth, and exactly the number this is for.
check("the prefixes are written down rather than derived from the name",
      answered(lambda: tool.PREFIXES["flipkart"] == "fk_"))

# ------------------------------- declared and built, held against each other

# **THE HOLE THIS CLOSES.** `reports.py` is the one list of what Kartaan fetches.
# This file is how the browser ones are fetched. Nothing anywhere compared the
# two, so a report could be declared and simply never fetched -- and four were:
# `fk_keywords`, `me_views`, `me_ads` and `me_claims`. `me_claims` has a recipe
# now; the ads sweep, declared as the three files it really is, brought two more
# with it -- so five stand here today. Every check about the door counted
# recipes, so every check was green.
#
# **THE RULE IS NOT "EVERY REPORT HAS A RECIPE".** Some genuinely cannot be
# fetched by this door yet. The rule is that every one of them is accounted for:
# built, or named with the reason it is not. A report that is neither is a report
# nobody will ever notice is missing.
DECLARED_ON_THE_BROWSER_DOOR = {
    rid for rid, r in KARTAAN_REPORTS.items() if r.door == NEEDS_A_BROWSER
} | {"az_orders", "az_returns"}  # AS7b: asked of the API first, and the browser walk keeps them where the keys do not cover them
# **THREE ANSWERS NOW, NOT TWO.** A report has a recipe, or is written down as
# one this door cannot reach, or is fetched by a different report's run -- the ads
# sweep writes three files from one pair of calls. **A report in none of the three
# is a report nothing fetches with nothing anywhere saying so**, which is what
# this line has always been for.
check("every report that needs a browser is built, or fetched by another, or says why not",
      answered(lambda: DECLARED_ON_THE_BROWSER_DOOR
               == set(tool.RECIPES) | set(tool.NOT_YET_A_RECIPE) | set(tool.MADE_BY_ANOTHER)))
check("and none of them is in two of those three at once",
      answered(lambda: not (set(tool.RECIPES) & set(tool.MADE_BY_ANOTHER))
               and not (set(tool.NOT_YET_A_RECIPE) & set(tool.MADE_BY_ANOTHER))))
# **AND EACH ONE NAMES WHAT FETCHES IT**, or a seller reads "this arrives somehow".
check("and each one fetched by another says so in a sentence somebody can read",
      answered(lambda: all(len(why.split()) >= 8 for why in tool.MADE_BY_ANOTHER.values())))
# **AND THE ONE THAT FETCHES THEM REALLY EXISTS.** Written against a report that
# was later renamed, these two would quietly be fetched by nothing.
check("and the report that fetches them has a recipe of its own",
      answered(lambda: all(
          set(tool.KARTAAN_REPORTS[rid].depends_on if hasattr(tool, "KARTAAN_REPORTS")
              else KARTAAN_REPORTS[rid].depends_on) <= set(tool.RECIPES)
          for rid in tool.MADE_BY_ANOTHER)))
check("and none of them is called both built and not built",
      answered(lambda: not set(tool.RECIPES) & set(tool.NOT_YET_A_RECIPE)))
# **NAMED ONE BY ONE RATHER THAN COUNTED.** A count taken from the list it checks
# moves with the list, so one of these quietly gaining a recipe -- or quietly
# losing one -- would look like the list simply being a different length. These
# five are the whole of what this door cannot reach, and the number should fall.
# **AND THE NUMBER HAS FALLEN BY ONE, WHICH IS WHAT THE LINE ABOVE ASKED FOR.**
# `me_views` left this list on 2026-09-11: the door learned to read a number off a
# page and to write a one-row file for the day, so the reason it carried -- *"the door
# has no step for reading a number off a page"* -- stopped being true.
# **AND ON 2026-09-15 IT FELL TO NOUGHT.** `fk_keywords` left: the door learned to
# read the keyword pop-ups off the traffic report, and the part the reference left
# to a person -- opening the report and choosing the day -- is recipe steps.
check("there is no report left that this door cannot reach (SAFE-T claims joined the recipes, N018)",
      answered(lambda: set(tool.NOT_YET_A_RECIPE) == set()))
# **AND THE TWO CHECKS THAT USED TO ASK MORE OF THIS LIST ARE GONE, 2026-10-03,
# BECAUSE AN EMPTY LIST MADE THEM PASS BY LOOKING AT NOTHING.** They asked that
# each entry was a report Kartaan declares, and that each said why in a sentence
# somebody could read. With the list empty -- and the check directly above
# PROVING it empty -- both answered true about no entries at all, for ever, while
# being counted among the checks this file reports as passing. **Golden Rule 24s
# addition of 2026-10-02, in his own words: a check that looks at nothing passes,
# and that is worse than no check.** Found by an independent review of this work
# before it was committed.
#
# **AND NOTHING WENT WITH THEM.** Both are the same two rules asked of
# `MADE_BY_ANOTHER` above, which has two entries, so each is still exercised
# against something real rather than against nothing. **The day a report comes
# back onto this list, they have to be written again** -- said here rather than
# left for somebody to notice.

# ------------------------------------------------------------ the records

check("a recipe cannot be edited after it is written",
      answered(lambda: refuses(lambda: setattr(tool.recipe("me_orders"), "ready_in_minutes", 99))))


# **A PLAIN NUMBER, not one worked out from the lists it is checking.** A count
# derived from the thing it measures moves with it, so a recipe disappearing looks
# like the list simply being shorter -- which the prover already caught once in
# this package.
# ------------------------------------------- which ROW something is on

# **HIS OWN RETURNS PAGE KEEPS EVERY EXPORT EVER MADE**, ten of them on
# 2026-08-28, each row reading `completed_delivered_last_2_week | 25 Aug 2026,
# 04:49 PM | Download`. Looking for "Download" finds ten and refuses -- right,
# and useless. The recipe knows which day it wants, so it says so.
NAMED_ROWS = [s.find for r in tool.RECIPES.values()
              for s in (r.to_ask + r.to_take) if s.find is not None and s.find.near]
check("something on the returns page is asked for by its row",
      answered(lambda: len(NAMED_ROWS) >= 1))
# **AND EVERY ONE OF THEM NAMES THE DAY.** A row named by something that never
# changes is the same row for ever -- it would fetch the same old file every
# night while looking like it worked.
check("and every row named is named by the day, one way or the other",
      answered(lambda: all("{day}" in f.near or "{day_in_words}" in f.near or (f.what, f.near) in pages.PLACES_NOT_ROWS
                           for f in NAMED_ROWS)))
check("and the one chip allowed to be told by a label instead of a day is allowed only as an exact press: a file take, a wait or a loose match of the same words is still refused",
      answered(lambda: all(
          (pages.why_step_is_refused(s) is None) == ok for s, ok in (
              (pages.Step(pages.CLICK, find=pages.Find(pages.BY_PRESSABLE_TEXT, "All", near="Others"), why="x"), True),
              (pages.Step(pages.TAKE_FILE, find=pages.Find(pages.BY_PRESSABLE_TEXT, "All", near="Others"), why="x"), False),
              (pages.Step(pages.WAIT_FOR, find=pages.Find(pages.BY_PRESSABLE_TEXT, "All", near="Others"), why="x"), False),
              (pages.Step(pages.CLICK, find=pages.Find(pages.BY_PRESSABLE_TEXT, "All", exact=False, near="Others"), why="x"), False),
              (pages.Step(pages.CLICK, find=pages.Find(pages.BY_PRESSABLE_TEXT, "New", near="Others"), why="x"), False)))))

# **TWO WAYS OF WRITING A DAY, BOTH NEEDED, BOTH ON MEESHO**, read off his own
# panel on 2026-08-28.
#
# An ORDERS row reads `2026-08-23_2026-08-23_2026-08-28 | 25 Aug 2026, 04:47 PM |
# Download` -- the day it is ABOUT written plainly, and the day it was MADE in
# words. **The day it is about is the stronger of the two**: it still finds the
# right file when an older day is being fetched, which is exactly when it
# matters.
check("the orders file is named by the day it is ABOUT",
      answered(lambda: any(s.find is not None and s.find.near == "{from}_{day}_"
                           for s in tool.RECIPES["me_orders"].to_take)))
# A RETURNS row carries no data date at all -- a returns export is always the
# last two weeks -- so all it has is the day it was made, in the platform's own
# wording.
check("while the returns file can only be named by the day it was MADE",
      answered(lambda: any(s.find is not None and s.find.near == "{day_in_words}"
                           for s in tool.RECIPES["me_returns"].to_take)))
# A recipe that named a row without the day is refused outright.
check("a row named without the day is refused",
      answered(lambda: pages.why_step_is_refused(pages.Step(
          pages.CLICK, find=pages.Find(pages.BY_TEXT, "Download", near="Exported Files"),
          why="x")) is not None))
check("and one that names the day is not",
      answered(lambda: pages.why_step_is_refused(pages.Step(
          pages.CLICK, find=pages.Find(pages.BY_TEXT, "Download", near="{day}"),
          why="x")) is None))

# **HOW MEESHO WRITES A DAY -- SIX SPELLINGS, NOT ONE, AND THAT IS THE A53
# CORRECTION.** The reference builds six and takes a row carrying any of them
# (`content/meesho.js findExportDownloadByTodayDate`). What stood here was the
# one spelling off one recorded row, which is the shape of mistake that has cost
# this project a week in both directions.
#
# **EVERY EXPECTATION BELOW IS TYPED OUT BY HAND**, never built from the shapes,
# so a shape edited into nonsense reddens these rather than moving with them.
ME_25_AUG = ("2026-08-25", "25 Aug 2026", "25 Aug 2026", "25 Aug", "25/08/2026", "25-08-2026")
check("a day is written every way Meesho has been met writing one",
      answered(lambda: tool.the_days_in_words("meesho", date(2026, 8, 25)) == ME_25_AUG))
# **THE ROW HE READ OFF HIS OWN PANEL ON 2026-08-28 IS AMONG THEM.**
check("and the wording off his own returns panel is one of them",
      answered(lambda: "25 Aug 2026" in tool.the_days_in_words("meesho", date(2026, 8, 25))))
# **BOTH NOUGHTS, WHICH IS THE WHOLE OF THE TOLERANCE.** The page shows
# `1 Sep 2026`; a matcher that knew only `01 Sep 2026` would find nothing for the
# first nine days of every month, and one that knew only `1 Sep 2026` would miss
# a panel that had padded it.
check("a single-figure day is offered both with the nought and without",
      answered(lambda: "1 Sep 2026" in tool.the_days_in_words("meesho", date(2026, 9, 1))
               and "01 Sep 2026" in tool.the_days_in_words("meesho", date(2026, 9, 1))))
check("and the month by name, not by number",
      answered(lambda: "31 Dec 2026" in tool.the_days_in_words("meesho", date(2026, 12, 31))))

# **AND HOW FLIPKART'S REPORTS CENTRE WRITES ONE, WHICH IS NOT THE SAME.** Four
# of the reference's five put the MONTH FIRST -- its own comment records a real
# row reading `Jun 10 2026 To Jun 11 2026`. `DOCS.md:1766` records a row reading
# `05 Jun 2026` instead, which is not among the reference's five at all.
#
# **TWO WRITTEN RECORDS OF ONE PORTAL DISAGREE, SO BOTH ARE TRIED.** Choosing
# between them is what went wrong on 2026-09-10; carrying both is what the
# reference itself does whenever it meets more than one wording.
# **A SEVENTH SINCE 2026-09-11: the full month name with no year**, read off his
# own listings Downloads History, whose rows say `11 September, 11:10 PM`.
# **AN EIGHTH SINCE 2026-09-14: the month first, a comma and the nought**, read
# off his returns Previous Downloads, whose rows say `16:24, Sep 06, 2026`.
FK_5_JUN = ("Jun 5 2026", "Jun 05 2026", "Jun 5, 2026", "Jun 05, 2026", "5 Jun 2026",
            "2026-06-05", "05 Jun 2026", "5 June")
check("a day is written every way Flipkart's Reports Centre has been recorded writing one",
      answered(lambda: tool.the_days_in_words("flipkart", date(2026, 6, 5)) == FK_5_JUN))
check("the reference's own month-first spelling is among them",
      answered(lambda: "Jun 5 2026" in tool.the_days_in_words("flipkart", date(2026, 6, 5))))
# **AND THE DOCUMENT'S, WHICH THE REFERENCE'S MATCHER EXCLUDES.** Containment
# does not rescue it: a row is narrowed by `To 06 Jun 2026`, and `To 6 Jun 2026`
# is not inside that, because the nought falls between the `To ` and the `6`.
check("and the spelling DOCS.md:1766 recorded, which the reference's five leave out",
      answered(lambda: "05 Jun 2026" in tool.the_days_in_words("flipkart", date(2026, 6, 5))))
check("and the end of the range that names the row is written every way too",
      answered(lambda: "06 Jun 2026" in tool.the_days_in_words("flipkart", date(2026, 6, 6))
               and "Jun 6 2026" in tool.the_days_in_words("flipkart", date(2026, 6, 6))))
check("a day over nine is written plainly, with nothing added",
      answered(lambda: "31 Dec 2026" in tool.the_days_in_words("flipkart", date(2026, 12, 31))))
# **THE TWO PORTALS ARE STILL NOT ONE THING.** If this ever went green the other
# way, one shared list would do -- and every other check here would still pass
# while a lookup narrowed to a row the other portal writes.
check("THE TWO PORTALS ARE ASKED SEPARATELY AND ANSWER DIFFERENTLY",
      answered(lambda: tool.the_days_in_words("meesho", date(2026, 9, 1))
               != tool.the_days_in_words("flipkart", date(2026, 9, 1))))
# **A SPELLING IS A SHAPE, AND EVERY PIECE IT CAN NAME HAS TO BE ANSWERED.** A
# piece nobody fills in stays on the page as its own four or six characters, and
# the lookup narrows to a row nothing carries -- silently, at night. Both names
# for the day are asked for together because they are the pair most easily
# confused for one another.
check("every piece a shape can name is answered",
      answered(lambda: tool.a_day_written("{yyyy}|{mm}|{dd}|{Mon}|{d}", date(2026, 6, 5))
               == "2026|06|05|Jun|5"))
check("and the padded day and the plain one are two different pieces, not one",
      answered(lambda: tool.a_day_written("{dd}{d}", date(2026, 6, 5)) == "055"))
check("and every piece the shapes actually use is one this fills in",
      answered(lambda: all("{" not in tool.a_day_written(shape, date(2026, 6, 5))
                           for shapes in tool.HOW_A_DAY_IS_WRITTEN.values()
                           for shape in shapes)))
# **ONE LIST OF SPELLINGS PER PORTAL, LOOKED UP BY NAME.**
check("the three portals' wordings are written down and no others (Amazon's added by lane 1 job 8), plus Amazon's strict one-day row wording (AJ12)",
      answered(lambda: sorted(tool.HOW_A_DAY_IS_WRITTEN) == ["amazon", "amazon-one-day", "flipkart", "meesho"]))
# **THE ROWS SEEN ON HIS PAGES ON 2 NOV 2026 (rolling "last day" rows) ARE NOT THE ONE-DAY ROW OF ANY DAY THEY TOUCH; the rows an exact day is expected to write ARE -- those two written from the page's own look, NOT YET SEEN.**
_ROLLING_RETURNS_ROW = "01-Nov-2026 to 02-Nov-2026"
check("an old rolling 'last day' row is never the one-day row of any day it touches, while a row that covers exactly the day is",
      answered(lambda: not any(shape in _ROLLING_RETURNS_ROW for day in (date(2026, 11, 1), date(2026, 11, 2))
                               for shape in tool.the_days_in_words("amazon-one-day", day)))
      and answered(lambda: any(shape in "01-Nov-2026 to 01-Nov-2026" for shape in tool.the_days_in_words("amazon-one-day", date(2026, 11, 1)))))
check("Amazon's one-day row wording belongs to Amazon, and its shape is the one strict one (returns), which is none of the looser spellings a rolling row would also carry",
      answered(lambda: tool.portal_of_wording("amazon-one-day") == "amazon" and tool.portal_of_wording("meesho") == "meesho")
      and answered(lambda: tool.the_days_in_words("amazon-one-day", date(2026, 11, 1))
                   == ("01-Nov-2026 to 01-Nov-2026",))
      and answered(lambda: not set(tool.HOW_AMAZON_WRITES_A_ONE_DAY_ROW) & set(tool.HOW_AMAZON_WRITES_A_DAY)))
check("while a portal nobody has written a wording for is refused, by name",
      answered(lambda: "etsy" in said(lambda: tool.the_days_in_words("etsy",
                                                                    date(2026, 9, 1)))))

# ------------------- and every recipe names its OWN portal's wording (A52)

# **THE FIVE REPORTS THIS FIXES, NAMED ONE BY ONE.** `me_returns` and `me_claims`
# have looked for a row named `2026-08-25` since the day they were written;
# Flipkart's three joined them the night they were given a row to match. Not one
# of those strings appears on either portal.
# **WORKED OUT INSIDE `answered`, for the same reason as `by_the_cursor` above.**
def names_a_row_in_words():
    return sorted(
        r for r in tool.every_recipe()
        for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
        if s.find is not None and "{day_in_words}" in s.find.near
    )


# **SEVEN SINCE 2026-09-11: `fk_listings` joined them.** Its Downloads History
# holds four `Listing` rows from four different days, so the word alone finds
# four and refuses -- the row has to be named by the day the file was MADE.
check("exactly the thirteen reports that name a row by the day in words do so (Amazon's listings and fee reports joined, lane 1 job 8; returns, N018; az_orders no longer does, R1200)",
      answered(lambda: sorted(set(names_a_row_in_words()))
               == ["az_ads", "az_claims", "az_fee_preview", "az_listings", "az_returns", "fk_listings", "fk_orders", "fk_payments", "fk_returns", "fk_views",
                   "me_claims", "me_returns", "me_views"]))
# **AND THE SIXTH NAMES NO ROW AT ALL -- IT NAMES A CARD.** On his dashboard the
# words `Orders` match twice, the sidebar item and the card, and the card carries
# its own day. So the same tool that says which ROW a file is on says which CARD a
# number is in, and it is the same question: which of these is today's.
check("and the sixth is the views card, which carries its own day",
      answered(lambda: all("{day_in_words}" in s.find.near
                           for s in tool.recipe("me_views").to_take if s.find is not None)))
# **SEVEN LOOKUPS: the Reports Centre three on both their wait and their taking,
# and `fk_listings` on its taking alone** -- its wait is for the Downloads menu,
# which carries no day.
# **SIX SINCE 2026-09-14**: returns left the Reports Centre and names its row on
# the taking alone, like listings.
check("the Reports Centre two name it on BOTH the wait and the taking, listings and returns on their taking",
      answered(lambda: len([r for r in names_a_row_in_words() if r.startswith("fk_")]) == 8))  # the traffic report names the day after Done in both phases (AJ10)
check("every one of them says whose wording it means",
      answered(lambda: all(s.find.day_in_words_is
                           for r in tool.every_recipe()
                           for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                           if s.find is not None and "{day_in_words}" in s.find.near)))
check("and it is its own report's portal, taken from the report list rather than its name",
      answered(lambda: all(tool.why_the_wording_is_wrong(r) is None for r in tool.every_recipe())))
# **THE MEESHO TWO AND THE FLIPKART THREE, SAID SEPARATELY.** "Every recipe is
# consistent" would pass just as well if every one of them said Meesho.
check("the two Meesho ones ask for Meesho's wording",
      answered(lambda: all(s.find.day_in_words_is == "meesho"
                           for r in ("me_returns", "me_claims")
                           for s in tool.recipe(r).to_take
                           if s.find is not None and s.find.day_in_words_is)))
check("and the three Flipkart ones ask for Flipkart's",
      answered(lambda: all(s.find.day_in_words_is == "flipkart"
                           for r in ("fk_orders", "fk_returns", "fk_payments")
                           for s in tool.recipe(r).to_take
                           if s.find is not None and s.find.day_in_words_is)))
# ------------------- and WHICH day each portal names a row by (A53)
#
# **THE OTHER HALF OF THE SAME QUESTION, AND IT WAS MISSED TWICE.** Saying whose
# wording answers `1 Sep` against `01 Sep`. It says nothing about which day is
# written on the row -- and the two portals answer that differently:
#
#   Meesho    the day the export was MADE   `25 Aug 2026, 04:49 PM`
#   Flipkart  the end of the range, which IS the day the data is about
#
# Filled with the wrong one, a run on 25 August looked for `24 Aug 2026` on a row
# reading `25 Aug 2026`. Nothing found, every night, in silence.
check("every lookup naming a row in words also says WHICH day",
      answered(lambda: all(s.find.day_in_words_of
                           for r in tool.every_recipe()
                           for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                           if s.find is not None and "{day_in_words}" in s.find.near)))
# **THE TWO PORTALS SAID SEPARATELY.** "Every recipe says something" would pass
# just as well if both of them said the same thing -- which is the bug.
check("Meesho's two name the row by the day the export was MADE",
      answered(lambda: all(s.find.day_in_words_of == pages.THE_DAY_IT_WAS_MADE
                           for r in ("me_returns", "me_claims")
                           for s in tool.recipe(r).to_take
                           if s.find is not None and s.find.day_in_words_of)))
check("and the Reports Centre two by the day the data is ABOUT, which is the end of its range",
      answered(lambda: all(s.find.day_in_words_of == pages.THE_DAY_IT_IS_ABOUT
                           for r in ("fk_orders", "fk_payments")
                           for s in tool.recipe(r).to_take
                           if s.find is not None and s.find.day_in_words_of)))
# **WHILE FLIPKART'S RETURNS LIST NAMES A ROW BY THE DAY IT WAS ASKED FOR**, like
# Meesho's -- `16:24, Sep 14, 2026`, measured on 2026-09-14.
check("and Flipkart's returns list by the day the file was MADE",
      answered(lambda: tool.recipe("fk_returns").to_take[-1].find.day_in_words_of
               == pages.THE_DAY_IT_WAS_MADE))
check("SO THE TWO PORTALS REALLY DO ANSWER IT DIFFERENTLY, which is the whole point",
      answered(lambda: tool.recipe("me_returns").to_take[-1].find.day_in_words_of
               != tool.recipe("fk_orders").to_take[-1].find.day_in_words_of))

# ------------- and the report's own kind, because the day names three rows here
#
# **THE DAY IS ENOUGH ON MEESHO AND IS NOT ENOUGH ON FLIPKART, and that is the
# whole of this.** Orders, returns and settled transactions are all asked for on
# the same night over the same range, so on any ordinary morning the Requested
# list holds three rows all ending `To 06 Jun 2026`. Narrowed by the day alone
# one lookup matches all three, the newest-of-several rule takes whichever is
# topmost, and **the payments file lands under the orders name and is read into
# the seller's books as sales.** The reference asks the kind FIRST and the date
# second, of the same row (`content/flipkart.js` `findReportRowDownloadBtn`).


def rc_lookups(report_id):
    return [s.find for s in tool.recipe(report_id).to_take
            if s.find is not None and s.find.near]


check("BOTH FLIPKART LOOKUPS THAT NAME A ROW ALSO NAME THE KIND OF REPORT IT IS FOR",
      answered(lambda: all(one.also_saying
                           for r in ("fk_orders", "fk_payments")
                           for one in rc_lookups(r))))
# **THE WAIT AS WELL AS THE TAKING.** A wait that passes on somebody else's
# finished row hands the next step a report that is still being built.
check("and it is two lookups each, the wait for a finished report and the taking",
      answered(lambda: all(len(rc_lookups(r)) == 2
                           for r in ("fk_orders", "fk_payments"))))
# **IT IS THE WORDING THE REQUEST ITSELF ASKED FOR**, which is what the row
# carries -- not a second spelling of it kept somewhere else to drift.
check("and the kind each names is the sub-kind its own request asked Flipkart for",
      answered(lambda: [rc_lookups(r)[0].also_saying
                        for r in ("fk_orders", "fk_payments")]
               == ["Orders", "Settled Transactions"]))
# **AND NO TWO OF THEM ARE THE SAME.** Two lookups naming the same kind would pass
# every check above and narrow nothing at all.
check("AND THE TWO DO NOT NAME THE SAME KIND, or nothing is narrowed",
      answered(lambda: len({rc_lookups(r)[0].also_saying
                            for r in ("fk_orders", "fk_payments")}) == 2))
# **AND THE RETURNS ROW NAMES ONLY A READY FILE**, read off the row itself:
# `... | Ready to download | Download`.
check("and Flipkart's returns row names only a file that is ready",
      answered(lambda: [one.also_saying for one in rc_lookups("fk_returns")] == ["Ready to download"]))
# **MEESHO NAMES NO KIND, and that is right rather than an omission.** Its panel
# lists one report's own exports, so the day already names the row; the two that
# survive it are two exports of the same report on the same morning.
check("while no Meesho lookup names one, because its panel holds one report's own exports",
      answered(lambda: not any(one.also_saying
                               for r in tool.every_recipe() if r.startswith("me_")
                               for one in rc_lookups(r))))

# ------------------- the two controls on Flipkart that toggle (A53)
#
# **THE REFERENCE PRESSES BOTH AGAIN WHILE IT WAITS, and both were dropped.** Its
# StepD re-presses the date box on every third look for the Custom chip, and
# re-presses the chip once while waiting for the calendar -- because both toggle,
# so a press that arrived while the sub-page was still drawing opened nothing.
def presses_again():
    return sorted({(r, s.do) for r in tool.every_recipe()
                   for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                   if s.press_again is not None})


check("the reports-centre three press a toggling control again, and nothing else does",
      answered(lambda: sorted({r for r, _ in presses_again()}) == sorted(RC)))
check("each of them does it twice -- once waiting for the chip, once for the calendar",
      answered(lambda: sorted(do for r, do in presses_again() if r == "fk_orders")
               == [pages.CLICK, pages.PICK_RANGE]))
# **WHICH CONTROL IS PRESSED AGAIN IS NOT THE SAME ONE BOTH TIMES**, and getting
# that the wrong way round would press the chip to open the box.
check("waiting for the chip presses the DATE BOX again",
      answered(lambda: [s.press_again.by.how for s in tool.recipe("fk_orders").to_ask
                        if s.press_again is not None and s.do == pages.CLICK]
               == [tool.BY_THE_CONTROL_BESIDE]))
check("and waiting for the calendar presses the CHIP again",
      answered(lambda: [s.press_again.by.what for s in tool.recipe("fk_orders").to_ask
                        if s.press_again is not None and s.do == pages.PICK_RANGE]
               == ["Custom"]))

# ------------- the date range box is the BOX, never the words (A53)
#
# **PRESSING THE WORDS COULD NEVER HAVE WORKED.** "Select Date Range" is a plain
# leaf: no control tag, no role, no pointer cursor, so nothing pressable matches
# it -- and the box beside it carries its VALUE rather than those words, so
# nothing reading words matches that either. The wording was carried over from
# Meesho's orders step, where Meesho really does have a pressable box.
check("Flipkart's date range step reaches the box, not the words",
      answered(lambda: [s.find.how for s in tool.recipe("fk_orders").to_ask
                        if s.find is not None and s.find.what == "Select Date Range"
                        and s.do == pages.CLICK]
               == [tool.BY_THE_CONTROL_BESIDE]))
check("and no Flipkart step asks for those words as something pressable, which finds nothing",
      answered(lambda: not any(s.find is not None and s.find.what == "Select Date Range"
                               and s.find.how == tool.BY_PRESSABLE_TEXT
                               for r in tool.every_recipe() if r.startswith("fk_")
                               for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take))))
# **AND MEESHO IS NOT MOVED WITH IT.** Meesho's orders page really does have a
# pressable box carrying those words, and that step is untouched -- a finding
# about one platform applied to the other is how a working thing gets broken
# alongside a broken one.
check("while Meesho's orders step still presses the words, because Meesho really has a box",
      answered(lambda: any(s.find is not None and s.find.what == "Select Date Range"
                           and s.find.how == tool.BY_PRESSABLE_TEXT
                           for s in tool.recipe("me_orders").to_take)))

# **A RECIPE NAMING THE OTHER PORTAL'S WORDING IS REFUSED, and the fault is put
# back here to watch it go red.** It would look perfectly correct in the file,
# submit perfectly correctly on the night, and then look for `6 Jun 2026` on a
# page that only ever writes `06 Jun 2026`.
_was = tool.RECIPES["fk_returns"]
try:
    _spoilt = _was.to_take[-1]
    tool.RECIPES["fk_returns"] = replace(_was, to_take=_was.to_take[:-1] + (
        replace(_spoilt, find=replace(_spoilt.find, day_in_words_is="meesho")),))
    check("a Flipkart recipe asking for Meesho's wording is refused",
          answered(lambda: tool.why_the_wording_is_wrong("fk_returns") is not None))
    check("and the refusal names both portals, so the fix is obvious",
          answered(lambda: "flipkart" in tool.why_the_wording_is_wrong("fk_returns")
                   and "meesho" in tool.why_the_wording_is_wrong("fk_returns")))
    # **AND NO STEP AT ALL IS HANDED OUT FOR IT.** Refused only by a check, the
    # recipe would still walk on the night.
    check("and no steps are handed out for it at all",
          answered(lambda: "meesho" in said(lambda: tool.steps_for("fk_returns", PANEL, collecting=True))))
    # **A WORDING NOBODY HAS WRITTEN DOWN IS ITS OWN REFUSAL**, and it is a
    # different one: this is a typo, the one above is the wrong portal.
    tool.RECIPES["fk_returns"] = replace(_was, to_take=_was.to_take[:-1] + (
        replace(_spoilt, find=replace(_spoilt.find, day_in_words_is="flipkartt")),))
    check("a wording nobody has written down is refused too, and says so differently",
          answered(lambda: "no wording of a day is written down"
                   in (tool.why_the_wording_is_wrong("fk_returns") or "")))
finally:
    tool.RECIPES["fk_returns"] = _was
check("and the book was put back exactly as it was found",
      answered(lambda: tool.recipe("fk_returns").to_take[-1].find.day_in_words_is == "flipkart"))


# ------------------------- which way each platform is looked at, and why

# **READ OFF BOTH OF HIS REAL PANELS ON 2026-08-27.** Meesho's has no control on
# it at all -- no button, no link, no role attribute anywhere -- so asking for a
# control there finds nothing, ever, and every Meesho report would have reported
# a renamed button that was never a button. Flipkart's dashboard has thirty-two
# painted controls and eight kinds of role.
MEESHO_LOOKUPS = [s.find for r in ("me_orders", "me_catalog", "me_returns", "me_payments",
                                   "me_claims")
                  for s in (tool.RECIPES[r].to_ask + tool.RECIPES[r].to_take) if s.find]
# **AND THE SENTENCE ABOVE IS NOW TOO WIDE BY ONE THING, MEASURED ON HIS OWN
# PANEL ON 2026-09-11 WITH THE PAYMENTS EXPORT MODAL OPEN.** The 2026-08-27
# reading was taken of Meesho's ordinary panels, and on those it holds. **Inside
# that modal there IS a real `<button>`** -- and by the time the last step runs
# two things read "Download": the opener at the top right, a `div` wearing
# `role="button"`, and that `<button>` in the modal. Words match both. Pressable
# matches both. **Asking for a control matches both as well**, which was tried
# and failed on his own panel, because `role="button"` is precisely how a page
# declares a div to be a control. Only the TAG separates them, which is how the
# reference has separated them for months.
#
# **SO THE EXCEPTION IS NAMED HERE RATHER THAN THE RULE BEING LOOSENED**, exactly
# as the payments opener is named below. The old sentence still holds in full: no
# Meesho lookup asks for a control, and the line below keeps saying so.
MEESHO_ASKING_FOR_A_BUTTON = sorted({
    (r, one.find.what)
    for r in ("me_orders", "me_catalog", "me_returns", "me_payments", "me_claims")
    for one in (tool.RECIPES[r].to_ask + tool.RECIPES[r].to_take)
    if one.find is not None and one.find.how == tool.BY_A_REAL_BUTTON})
FLIPKART_LOOKUPS = [s.find for r in tool.every_recipe() if r.startswith("fk_")
                    for s in (tool.RECIPES[r].to_ask + tool.RECIPES[r].to_take) if s.find]

check("there are Meesho lookups to judge", answered(lambda: len(MEESHO_LOOKUPS) > 10))
check("still NOT ONE Meesho lookup asks for a control, because a role is what both wear",
      answered(lambda: not any(f.how == tool.BY_ROLE_AND_TEXT for f in MEESHO_LOOKUPS)))
check("the only Meesho lookup asking for a real button is the payments file itself",
      answered(lambda: MEESHO_ASKING_FOR_A_BUTTON == [("me_payments", "Download")]))
check("and every other Meesho lookup is by words or by pressable words",
      answered(lambda: all(f.how in (tool.BY_TEXT, tool.BY_PRESSABLE_TEXT)
                           for f in MEESHO_LOOKUPS
                           if not (f.how == tool.BY_A_REAL_BUTTON and f.what == "Download"))))
# **AND FLIPKART IS NOT MOVED WITH IT.** A finding about one platform applied to
# the other is how a working thing gets broken alongside a broken one.
check("Flipkart still asks for controls, which it really has",
      answered(lambda: any(f.how == tool.BY_ROLE_AND_TEXT for f in FLIPKART_LOOKUPS)))

# **BUT EVERY MENU ITEM IS ASKED FOR AS A PRESSABLE THING ON BOTH PLATFORMS**,
# and that is measured. On his own Flipkart Reports Centre with the request
# dialog open: `Fulfilment Reports` as WORDS matches EIGHT things and refuses;
# as something pressable, one. `Orders` as words matches three; pressable, one.
# The words are in headings and in the list of reports already requested -- only
# one of them can be pressed.
CLICKED = [s.find for r in tool.RECIPES.values()
           for s in (r.to_ask + r.to_take) if s.do == pages.CLICK and s.find is not None]
check("there are things being clicked to judge", answered(lambda: len(CLICKED) > 20))
# **AND THERE IS NOW ONE THING CLICKED BY PLAIN WORDS, WHICH THIS LINE USED TO
# FORBID OUTRIGHT. IT IS REWRITTEN WITH THE CHANGE AND NAMED, rather than
# loosened to "some of them are".** Meesho's payments download menu is a bare
# `<p>` -- the reference says so in its own source and looks through
# `p, button, [role="button"]` for it, requiring nothing pressable -- and on his
# own panel on 2026-09-11 asking for something pressable found NOTHING AT ALL
# after forty-five seconds. The identically-shaped claims opener WAS found the
# same morning, which is the measurement that rules out treating the two pages
# as one: payments lives under `payouts`, claims under `fulfillment`.
#
# **THE WHOLE WORD IS STILL REQUIRED, AND THAT IS THE HALF THAT MATTERS.** The
# nine-day payments outage was a LOOSE match on two things reading the same
# words, not a pressable one.
# **AND A SECOND SINCE 2026-09-14: FLIPKART'S RETURNS `Date of Closure`.** It is
# a `DIV` with `cursor: auto`, measured, and the words themselves open the
# calendar -- the text box beside them drew nothing when pressed. The reference
# clicks the words too (`content/flipkart.js:2658-2679`). Named, not loosened.
check("the only things clicked by plain words are Meesho's payments menu and Flipkart's returns date filter",
      answered(lambda: sorted({(r, one.find.what) for r in tool.every_recipe()
                               for one in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                               if one.do == pages.CLICK and one.find is not None
                               and one.find.how == tool.BY_TEXT})
               == [("fk_returns", "Date of Closure"), ("me_payments", "Download")]))
check("and it is asked for as the whole word, because a loose one is what cost nine days",
      answered(lambda: all(f.exact for f in CLICKED if f.how == tool.BY_TEXT)))
# **AND THE OTHER EXCEPTION IS NAMED RATHER THAN LEFT IN THE SET.** Flipkart's
# date box carries no words of its own -- what an input carries is its value,
# which there is the range currently showing -- so it is reached by the label
# beside it. It is still not plain words: `BY_THE_CONTROL_BESIDE` presses the
# box, never the words.
# **AND A SECOND NAMED EXCEPTION SINCE 2026-09-11: the button on the row some
# words name.** The Reports Centre request dialog's sub-kind is a `span` with
# `cursor: auto` -- a row heading, measured -- and what starts a request is a
# real button reading `REQUEST REPORT`, one on every row. So the words name the
# row and the button beside them is pressed, exactly as the box-beside way does.
# **A THIRD NAMED EXCEPTION SINCE 27 OCT 2026: the thing the page names itself (`data-test-id`).** The ads Create report form writes "Date range" twice (the column checkbox row and the report period field) and the words cannot tell them apart; the column checkbox is the row named `option-root-Date range` (his console output), and `option-root-Date` is the Date column.
check("every one of them is pressable, a thing beside some words, that one menu, or the ads column rows named by the page itself",
      answered(lambda: all(f.how in (tool.BY_PRESSABLE_TEXT, tool.BY_ROLE_AND_TEXT,
                                     tool.BY_THE_CONTROL_BESIDE, tool.BY_THE_BUTTON_BESIDE,
                                     tool.BY_TEXT, tool.BY_TEST_ID, tool.BY_THE_LABEL_IN_TEST_ID)
                           for f in CLICKED)))
check("and the label-in-test-id way (the row found by the page's own name, pressed by the label inside it: his Chrome, 27 Oct 2026) is used by the two ads column rows and nowhere else",
      answered(lambda: sorted({r for r in tool.every_recipe() for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take) if s.find is not None and s.find.how == tool.BY_THE_LABEL_IN_TEST_ID}) == ["az_ads"]
               and not any(s.find is not None and s.find.how == tool.BY_TEST_ID for r in tool.every_recipe() for s in (tool.recipe(r).to_ask + tool.recipe(r).to_take))))
check("and the button-beside way is asked for on the Reports Centre two and nowhere else (Amazon's ads console row actions joined, N018)",
      answered(lambda: sorted({r for r in tool.every_recipe()
                               for one in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                               if one.find is not None
                               and one.find.how == tool.BY_THE_BUTTON_BESIDE})
               == ["az_ads", "fk_orders", "fk_payments"]))
# **AND IT SAYS WHAT ELSE THAT ROW SAYS, WHICH IS THE WHOLE OF WHY IT FINDS ONE
# THING.** `Orders` is a leaf in the dialog's row AND a leaf in the list of
# reports already requested behind it; both walk up to a button. Without this it
# finds two and refuses.
check("and every use of it says what else that row says, or it would find two",
      answered(lambda: all(one.find.also_saying == ("Actions" if r == "az_ads" else "REQUEST REPORT")
                           for r in tool.every_recipe()
                           for one in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                           if one.find is not None
                           and one.find.how == tool.BY_THE_BUTTON_BESIDE)))
# **AND IT IS NO LONGER ONLY THE DATE RANGE, WHICH IS THE 2026-09-11 CHANGE.**
# Flipkart names a control in one element and puts the control in a sibling all
# over its portal, measured: the Reports Centre date box, the ads Report Type box
# and Date box, and the listings history row where **the file name itself is the
# control and the only stable word beside it is `Listing`**.
# **AND THE LISTINGS ROW LEFT THIS LIST ON 2026-09-14.** Measured on his own
# Downloads History that afternoon: every row now ends in a real `<button>`
# reading `Download`, and pressing the file name -- what this way pressed --
# started no download in ninety seconds. The reference presses the button in the
# Listing row (`content/flipkart.js` `findReadyListingDownloadBtn`), and so does
# the recipe now, as a control on the row made that day that says `Listing`.
check("the box-beside way is asked for exactly where Flipkart names a control it does not carry, and where Amazon's ads form names its Report name box (N018)",
      answered(lambda: sorted({r for r in tool.every_recipe()
                               for one in (tool.recipe(r).to_ask + tool.recipe(r).to_take)
                               if one.find is not None
                               and one.find.how == tool.BY_THE_CONTROL_BESIDE})
               == ["az_ads", "fk_ads_daily", "fk_ads_fsn", "fk_ads_kw", "fk_ads_orders",
                   "fk_ads_overall", "fk_ads_placements", "fk_ads_search",
                   "fk_orders", "fk_payments"]))
# **WAITING IS DIFFERENT FROM PRESSING.** Waiting for a heading or a status to
# appear is safe as plain words -- it presses nothing.
check("while waiting for something may still be plain words, because it presses nothing",
      answered(lambda: any(s.find.how == tool.BY_TEXT for r in tool.RECIPES.values()
                           for s in (r.to_ask + r.to_take)
                           if s.do == pages.WAIT_FOR and s.find is not None)))


# ------------------------------------- how a signed-out portal is known

# **FOUND BY LOADING THE EXTENSION INTO A REAL CHROME**, which refused to build a
# door at all because this list did not exist yet. It said so out loud rather
# than answering "signed in" for ever, which is what the refusal is for.
check("there are words that only a signed-out portal shows",
      answered(lambda: len(tool.SIGNED_OUT_SIGNS) >= 2))
# **TWO OF THEM ARE NEEDED ON A PAGE.** One turns up on a signed-in page easily
# -- Flipkart's own signed-in sidebar carries "Growth" -- while the public menu
# carries the whole set at once. Fewer than two here and the rule could never
# fire at all.
check("they are Flipkart's public marketing menu, read off the real signed-out site",
      answered(lambda: "Fees and Commission" in tool.SIGNED_OUT_SIGNS
               and "Shopsy" in tool.SIGNED_OUT_SIGNS))
# **NOT A WORD OF A SIGNED-IN PAGE.** A sign that also appears once somebody is
# signed in would pause every run for a reason that is not true.
check("and none of them is a word the seller's own panel uses",
      answered(lambda: "Growth" not in tool.SIGNED_OUT_SIGNS
               and "Orders" not in tool.SIGNED_OUT_SIGNS))
# **MEESHO IS DELIBERATELY NOT IN IT.** Its signed-out page is a sign-in form,
# and a box asking for a password is a portal asking whoever reads it. Nothing
# has been read off a signed-out Meesho panel, and a guess would be worse.
check("nothing is guessed about Meesho, which is answered by the password box",
      answered(lambda: not any("meesho" in one.lower() for one in tool.SIGNED_OUT_SIGNS)))
# They ship to every seller, so nothing of one seller's is in them.
check("and none of them names a panel or an address",
      answered(lambda: not any("/" in one or "." in one for one in tool.SIGNED_OUT_SIGNS)))


# ------------------------------- the two things Meesho's orders export needs
#
# **BOTH OF THESE ARE THE REFERENCE'S OWN BEHAVIOUR, CARRIED ACROSS AS IT IS.**
# It has fetched this report every night for months and Kartaan has never fetched
# it once, so where the two differ the reference is right until something
# measured says otherwise.

_orders = tool.recipe("me_orders").to_take

# **ONE: THIRTY-FIVE SECONDS BETWEEN ASKING AND LOADING THE PAGE AGAIN**
# (`content/meesho.js:947`). Meesho builds the file on its own servers, the page
# shows nothing at all while it happens, and the list of finished files is drawn
# AS the page loads. Reloaded straight away, the list is built before the file
# exists and the file is simply not in it. **The 300 seconds of patience the last
# step used to carry could not recover that** -- a drawn list gains no rows while
# it is looked at.
_asked = max(i for i, one in enumerate(_orders)
             if one.do == pages.CLICK and one.find.what == "Export data")
_loaded_again = min(i for i, one in enumerate(_orders) if one.do == pages.GO and i > _asked)
check("me_orders waits between asking for the export and loading the page again",
      answered(lambda: any(one.do == pages.WAIT for one in _orders[_asked + 1:_loaded_again])))
# **THE ORDER IS THE POINT, NOT THE PRESENCE.** A wait AFTER the page is loaded
# again would be exactly as useless as no wait at all, and would read in the
# recipe as though this had been fixed.
check("and it is the reference's own thirty-five seconds, which it has waited every night",
      answered(lambda: [one.patience for one in _orders[_asked + 1:_loaded_again]
                        if one.do == pages.WAIT] == [35]))
# --------------------------- and what Meesho's returns panel needs, for the same
#                             reason: a list drawn once and never again

# **MEASURED ON HIS OWN PANEL, 2026-09-11: "taking the finished file: could not
# find Download. It is not on the page at all."** The export had been asked for
# and the file was not in the list yet. This step then waited a hundred and twenty
# seconds at an OPEN panel -- and Meesho draws that list AS the panel opens, so
# those two minutes were two minutes of looking at the same picture. The only way
# to see a newer list is to shut the panel, leave it shut, and open it again.
_returns_take = tool.recipe("me_returns").to_take[-1].look_again
check("me_returns shuts and opens its panel again rather than staring at a list that cannot change",
      answered(lambda: _returns_take is not None))
# **NINE ROUNDS THIRTY SECONDS APART, AND THEY ARE THE REFERENCE'S OWN.** Its
# returns loop is bounded by a five-minute deadline with a thirty-second sleep
# each round (`content/meesho.js handleReturns`), and five minutes of
# thirty-second sleeps is nine of them. **Orders is six because the reference
# writes six there in so many words** -- two different loops, two different
# numbers, and folding them into one would be inventing a third.
check("and it is nine rounds thirty seconds apart, which is the reference's own five minutes",
      answered(lambda: _returns_take.times == 9 and _returns_take.after == 30))
# **AND WHAT IT SHUTS AND OPENS IS THE PANEL THE FILE IS LISTED INSIDE**, whose
# whole label is a count of files. Reopening anything else would leave the list
# exactly as stale as not reopening at all.
check("and the thing it shuts and opens is the panel the file is listed inside",
      answered(lambda: "files ready" in _returns_take.by.what and not _returns_take.by.exact))
# **AND ITS PATIENCE CAME DOWN TO THIRTY WITH THEM, WHICH IS NOT TIDYING.** Each
# round may burn the patience twice over, so nine rounds at the hundred and twenty
# it used to carry is a worst case of forty-seven minutes -- past the twenty-five
# `doors.ARMED_FOR_MS` believes a walk for, which would have it swept up as
# "stopped part way through and never said why". `extension/doors.test.js` works
# that bound out from the recipes themselves and would go red.
check("and its patience came down with them, so the walk still fits inside the armed cancel",
      answered(lambda: tool.recipe("me_returns").to_take[-1].patience == 30))

# **AND TWO REPORTS IN THE BOOK WAIT WITH NOTHING TO LOOK AT, NOT ONE. THIS LINE
# SAID ONE AND IS REWRITTEN WITH THE CHANGE.** `me_catalog` joined it on
# 2026-09-11: its download button is drawn switched off and switched on a moment
# later, and there is nothing a `wait-for` could watch, because the button it
# would watch for is already there. **Both waits are the reference's own numbers**
# -- thirty-five seconds for orders, two and a half rounded up to three for the
# stock panel -- and nothing else in the book may grow one without saying why here.
check("orders, the stock file and the Amazon ads report (its run takes about three minutes and the list cannot be watched into refreshing, 27 Oct 2026) are the only waits with nothing to look at",
      answered(lambda: [r for r in sorted(tool.every_recipe())
                        if any(s.do == pages.WAIT
                               for s in tool.recipe(r).to_ask + tool.recipe(r).to_take)]
               == ["az_ads", "me_catalog", "me_orders"]))

# **TWO: THE MENU IS SHUT AND OPENED AGAIN BETWEEN LOOKS**
# (`content/meesho.js:860-878`, six times, thirty seconds apart). Meesho draws
# the list of finished exports as the download menu OPENS, so an open menu shows
# what was ready at that moment and never changes. Waiting on it is watching a
# photograph.
_take = _orders[-1]
check("me_orders says what to shut and open again while it waits for the finished file",
      answered(lambda: _take.do == pages.TAKE_FILE and _take.look_again is not None))
check("and the thing it shuts and opens is the download menu the file is listed inside",
      answered(lambda: _take.look_again.by.what == "Download Orders Data"))
check("six times, thirty seconds apart, which are the reference's own numbers",
      answered(lambda: (_take.look_again.times, _take.look_again.after) == (6, 30)))
# **AND THE OLD 300 IS GONE.** Five minutes of patience on an open menu was the
# fault: it looked like waiting and bought nothing at all.
check("and it no longer waits five minutes on a menu that will never change",
      answered(lambda: _take.patience <= 60))


# **AND THE STEPS THAT COME OUT OF `steps_for` STILL CARRY IT.**
#
# **THIS IS A REAL FAULT THAT WAS CAUGHT THE HOUR IT WAS MADE, and the check is
# here so it cannot come back.** `steps_for` used to rebuild each step by naming
# every field, so `look_again` -- added the same day -- was silently taken off
# again on the way out. The recipe said reopen the menu, the door was handed a
# step that said nothing of the kind, and the file was never found. Nothing about
# the recipe looked wrong.
_handed_over = tool.steps_for("me_orders", "some-slug")[-1]
check("the step handed to the door still carries what to shut and open again",
      answered(lambda: _handed_over.look_again is not None
               and _handed_over.look_again.times == 6))
check("and the panel name was still filled into the addresses on the way",
      answered(lambda: all("{panel}" not in one.address
                           for one in tool.steps_for("me_orders", "some-slug"))))


# **AND NOTHING ABOVE ENDED BY THROWING RATHER THAN BY ANSWERING.** Answering
# with nothing keeps the run alive; this is what stops a check phrased as "this
# word is NOT in what it said" going green because there was nothing to look in.
check(f"nothing above ended by throwing rather than by answering -- {THREW}", not THREW)


EXPECTED = 467
if ran != EXPECTED:
    print(f"FAIL  checks went missing -- {ran} ran, {EXPECTED} expected")
    failures.append("count")

print(f"\n{len(failures)} FAILED ({ran} checks)" if failures else f"\nall {ran} checks passed")
sys.exit(1 if failures else 0)
