"""What a report IS. Shape 1 of the contract (D100).

**ONE LIST, AND IT IS THE WHOLE DESIGN.** The single best thing in the working
reference is that `config.js` is the only place a report is described: adding one
is one entry plus one handler, and nothing else. That idea carries over exactly,
with one field added -- `door` -- and that one word is what moves a report off the
browser the day its API arrives, instead of a rewrite.

**NOTHING TENANT-SPECIFIC EVER APPEARS HERE (D27, D30, D92).** The reference holds
a Meesho supplier slug, twenty-seven Drive folder ids and forty-five catalogue ids
in its own source. That cannot ship: this list is the same for every seller (D12),
and what differs per seller -- which reports are switched on (D7), their own folder
ids, their own account -- is the seller's data, entered once and stored. There is a
check below that reads this file and refuses an id, a slug or a folder key.

**THE FIELDS THAT ARE NOT DECORATION**, each paid for by a real failure:

  door             `api` or `browser`. Classes B, and most of A and C, do not
                   exist on the API side at all.
  owes_previous_day  A run today fetches YESTERDAY's data. Confusing the run date
                   with the data date means retrying the wrong day for ever.
  cannot_backfill  A sentence, or None, shown to the seller. **A report whose
                   past cannot be asked for at all** -- a picture of how things
                   stand now, or a rolling window the platform chooses.
                   **MEESHO PAYMENTS IS NOT ONE OF THEM AND USED TO BE LISTED AS
                   ONE (D132).** What was really measured is narrower: an UNDATED
                   daily fetch hands back whatever the current settlement batch
                   is. That is true, and it says nothing about whether a period
                   can be ASKED for -- which it can. A re-fetch that quietly
                   returns the wrong day is still worse than a refusal, and that
                   is what `owes_previous_day` and the day board are for.
  needs_a_person   A report that cannot run unattended says so. `fk_keywords`
                   waits five minutes for somebody to navigate to a page and then
                   fails; it has produced 11 files in 30 days. Naming it is what
                   lets the board stop counting it as a nightly failure.
  depends_on       Rule 10. A dependent report says "blocked by X", never its own
                   error. Six of the seven ad reports read a campaign list the
                   seventh produces; when that one fails, one cause is reported as
                   six failures.
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple

# How often a report is fetched.
DAILY = "daily"
EVERY_THREE_DAYS = "every-three-days"
ONLY_WHEN_ASKED = "only-when-asked"
# **WHEN THE PLATFORM ITSELF PUBLISHES ONE, and no oftener (cycle 46, R2#7).**
#
# Amazon schedules settlement reports on its own cycle -- roughly a fortnight --
# and there is no way to ask for one. Declared `daily`, the board expected one
# every single day, every day without one read as missing, the days-late clock
# ticked up, and **the alarm could never be cleared, because nothing was ever
# going to arrive for that day.**
#
# **An alarm nobody can clear is an alarm everybody mutes**, and then the one
# that matters goes unread with it. That is the whole cost D108 is written
# against.
#
# It is NOT `only-when-asked`: those are left off the board entirely because
# nothing fetches them. These ARE fetched, every night, by looking for a new one
# -- so they belong on the board, and a day the platform published nothing is a
# day with nothing owed rather than a day that is late.
WHEN_THEY_PUBLISH_IT = "when-they-publish-it"
EVERY = (DAILY, EVERY_THREE_DAYS, ONLY_WHEN_ASKED, WHEN_THEY_PUBLISH_IT)

# Which door it comes through. The whole point of the design (D100).
API = "api"
BROWSER = "browser"
DOORS = (API, BROWSER)

PLATFORMS = ("flipkart", "meesho", "amazon")


@dataclass(frozen=True)
class Report:
    """One report. Frozen, because a list that anything can edit is not one list.

    The reference's job objects were plain mutable objects and a backfill tool
    mutated one in place; the next job in the same run read the mutation. Frozen
    is not tidiness -- it is that fault made impossible.
    """

    id: str
    platform: str
    name: str
    door: str
    every: str
    extension: str
    # A run today fetches yesterday's data. Almost all of them do.
    owes_previous_day: bool = True
    # None means it CAN be re-fetched. A string is the reason it cannot, in words
    # a person reads -- never a bare False, which tells nobody why.
    cannot_backfill: Optional[str] = None
    # **THE BROWSER BOX MAY ASK A PAST DAY EVEN THOUGH THE KEYS' NIGHT MAY NOT (R1200, D2050).** True only for a report whose browser walk types exact dates:
    # the extension's recipe then carries no refusal, while `cannot_backfill` stays what the nightly run (schedule.py) reads.
    the_box_can_ask_past_days: bool = False
    # Reports this one cannot run without. Rule 10.
    depends_on: Tuple[str, ...] = field(default_factory=tuple)
    # It needs somebody sitting there. Almost nothing should be this.
    needs_a_person: bool = False
    # **A PICTURE OF NOW, ASKED OF THE API (AS7b).** Told apart from `cannot_backfill`, which is true of Amazon orders too (the browser page
    # takes the last day only) though the API takes an exact day: the runner's snapshot handling (an ask kept for days, a fresh ask after a
    # landing) is for pictures of now and must not reach a day-keyed report.
    snapshot: bool = False


def why_report_is_refused(report) -> Optional[str]:
    """What is wrong with a report entry, in words, or None.

    **ASKED OF EVERY ENTRY BY A CHECK, so a bad one cannot ship.** The reference
    had a report whose Drive folder id was the literal string `PLACEHOLDER` for
    weeks; the job ran, "succeeded", and uploaded into nowhere. A list nothing
    validates is a list that quietly contains that.
    """
    if not isinstance(report, Report):
        return "That is not a report entry."
    if not report.id:
        return "A report has to have an id."
    if report.id != report.id.lower() or " " in report.id:
        return f"{report.id!r} is not a usable id -- lower case, no spaces."
    if report.platform not in PLATFORMS:
        return f"{report.id}: {report.platform!r} is not a platform Kartaan knows."
    if report.door not in DOORS:
        return f"{report.id}: {report.door!r} is not a door. It is {API!r} or {BROWSER!r}."
    if report.every not in EVERY:
        return f"{report.id}: {report.every!r} is not how often anything runs."
    if not report.name:
        return f"{report.id}: a report needs a name somebody can read."
    if not report.extension or report.extension.startswith("."):
        return f"{report.id}: the extension is written without its dot -- 'csv', not '.csv'."
    # **A REFUSAL WITHOUT A REASON IS THE THING THIS FIELD EXISTS TO PREVENT.**
    if report.cannot_backfill is not None and not str(report.cannot_backfill).strip():
        return (
            f"{report.id}: says it cannot be re-fetched and does not say why. "
            "The reason is the whole point of the field."
        )
    if report.id in report.depends_on:
        return f"{report.id}: cannot depend on itself."
    return None


# --------------------------------------------------------------- the list


# **THE SNAPSHOT REPORTS, and why they are marked rather than just left alone.**
# A catalogue export and a views scrape are pictures of RIGHT NOW. There is no
# history to ask for, so "re-fetch me the 3rd" cannot be honoured by anybody -- and
# a re-fetch that silently returns today's picture under the 3rd's name is the
# Class E fault that put eleven unreadable files into Drive.
_SNAPSHOT = (
    "This is a picture of how things stand right now. The platform keeps no "
    "history to ask for, so a past day cannot be fetched again -- only the day it "
    "was taken."
)

# **WHAT USED TO BE HERE WAS UNTRUE, AND IT WAS SHOWN TO SELLERS (D132).**
#
# `_MEESHO_PAYMENTS` said Meesho "ignores the date range and always hands back
# the current settlement batch" and that "a past day cannot be fetched again".
# **His own Drive disproves it**: `05_2026.xlsx` holds 879 rows covering April
# AND May, downloaded well after both months ended. The portal offers a custom
# range and honours it.
#
# **The observation behind the sentence was real; the rule taken from it was
# not.** What was measured is that an UNDATED daily fetch returns the current
# batch -- re-measured on his 96 real payment files, eight groups of
# byte-identical files and every group consecutive days, because Meesho settles
# in batches. Nothing in that touched the question of asking for a period, and it
# was written into the log as proven anyway.
#
# So Meesho payments carries no such sentence, and a seller asking for a past
# period is asking for something real.

REPORTS: Tuple[Report, ...] = (
    # ---- Flipkart. Its Seller API exists; the application is not live, so these
    # ---- are on the browser door until it is. Moving one is one word.
    Report("fk_orders", "flipkart", "Flipkart orders", BROWSER, DAILY, "xlsx"),
    Report("fk_returns", "flipkart", "Flipkart returns", BROWSER, DAILY, "csv"),
    Report("fk_payments", "flipkart", "Flipkart payments", BROWSER, DAILY, "xlsx"),
    Report("fk_claims", "flipkart", "Flipkart claims", BROWSER, DAILY, "xlsx"),
    Report("fk_views", "flipkart", "Flipkart listing traffic", BROWSER, DAILY, "xlsx"),
    Report(
        "fk_keywords",
        "flipkart",
        "Flipkart search keywords",
        BROWSER,
        DAILY,
        "csv",
        cannot_backfill=_SNAPSHOT,
        # **OFF BY HIS RULING (2026-09-21, reaffirmed 2026-10-03), AND THE BOARD SAYS SO (job 49).** The recipe is kept, but the
        # extension's timed list leaves this report out (`screen.js` OFF_THE_TIMED_LIST), so nothing fetches it. Without this flag
        # the board counted it as a report missing every day -- a failure that is not one. With it the board reads "needs
        # somebody", which is what a report nobody is fetching should say.
        needs_a_person=True,
    ),
    Report(
        "fk_quality_insights",
        "flipkart",
        "Flipkart product quality insights",
        BROWSER,
        DAILY,
        "csv",
        # **A PAGE AS IT STANDS TODAY**, so a past day cannot be had.
        cannot_backfill=_SNAPSHOT,
    ),
    Report(
        "fk_listings",
        "flipkart",
        "Flipkart listings",
        BROWSER,
        EVERY_THREE_DAYS,
        "xls",
        cannot_backfill=_SNAPSHOT,
    ),
    # The seven ad reports. Six of them read a campaign list the daily one
    # produces -- so they DECLARE that, and one cause shows as one problem.
    Report("fk_ads_daily", "flipkart", "Flipkart ads, by day", BROWSER, DAILY, "csv"),
    Report("fk_ads_fsn", "flipkart", "Flipkart ads, by product", BROWSER, DAILY, "csv",
           depends_on=("fk_ads_daily",)),
    Report("fk_ads_placements", "flipkart", "Flipkart ads, where they showed", BROWSER, DAILY, "csv",
           depends_on=("fk_ads_daily",)),
    Report("fk_ads_overall", "flipkart", "Flipkart ads, overall", BROWSER, DAILY, "csv",
           depends_on=("fk_ads_daily",)),
    Report("fk_ads_search", "flipkart", "Flipkart ads, search terms", BROWSER, DAILY, "csv",
           depends_on=("fk_ads_daily",)),
    Report("fk_ads_orders", "flipkart", "Flipkart ads, orders won", BROWSER, DAILY, "csv",
           depends_on=("fk_ads_daily",)),
    # **BACK ON (his correction, 6 Nov 2026, AS9 R238):** his 12 Oct words were about ORGANIC keywords (`fk_keywords`); keyword ADS are still on Flipkart.
    Report("fk_ads_kw", "flipkart", "Flipkart ads, keywords", BROWSER, DAILY, "csv",
           depends_on=("fk_ads_daily",)),
    # ---- Meesho. No public API and Akamai in front of the portal, so the browser
    # ---- door is not a staging post here -- it is where these live until Meesho
    # ---- says otherwise.
    Report("me_orders", "meesho", "Meesho orders", BROWSER, DAILY, "csv"),
    Report(
        "me_returns",
        "meesho",
        "Meesho returns",
        BROWSER,
        DAILY,
        "csv",
        cannot_backfill=(
            "Meesho exports whatever is in the Delivered tab now, with no date "
            "range to ask for. Overlapping days are expected and are settled by "
            "the tracking number."
        ),
    ),
    # **`xlsx`, NOT `zip`, and that is what his own files say.** Eighty-four of
    # his ninety-five real payment exports are a plain spreadsheet; the other
    # eleven are a zip with one spreadsheet inside, and the door unwraps those on
    # the way in. So what lands is always a spreadsheet, and the name says so.
    Report("me_payments", "meesho", "Meesho payments", BROWSER, DAILY, "xlsx"),
    Report("me_claims", "meesho", "Meesho claims", BROWSER, DAILY, "csv",
           cannot_backfill=(
               "Meesho exports a rolling window rather than a chosen day. "
               "Overlapping days are expected and are settled by the ticket number."
           )),
    Report("me_catalog", "meesho", "Meesho catalogue and stock", BROWSER, DAILY, "xlsx",
           cannot_backfill=_SNAPSHOT),
    # **THE ONE REPORT THAT IS NOT A FILE ANYWHERE.** Meesho shows the day's
    # views and orders on a card on its dashboard and sells no export of them.
    # So it is read off the page and written as a one-row file for the day (his D473: one new
    # file a day, named by its day, like every other report).
    Report("me_views", "meesho", "Meesho views", BROWSER, DAILY, "csv",
           cannot_backfill=_SNAPSHOT),
    # **THE TWO MEESHO TABLES WITH NO DOWNLOAD BUTTON (plan jobs 44 and 43).** Product performance is a sliding seven-day window that
    # Meesho moves and the seller cannot, and pricing is how things stand today; neither can be asked for a past day. One file a day,
    # kept exactly as the page showed it.
    Report("me_product_performance", "meesho", "Meesho product performance", BROWSER, DAILY, "csv",
           cannot_backfill=_SNAPSHOT),
    Report("me_pricing", "meesho", "Meesho pricing", BROWSER, DAILY, "csv", cannot_backfill=_SNAPSHOT),
    # **THE MEESHO PRODUCT QUALITY PAGE (N025, his yes: one file a day).** Side menu Quality (`.../cataloging/<slug>/product-optimiser`), no download: the store score (1-2 star ratings over total ratings), the top customer feedback reasons, the three
    # tab counts and every product of every tab with its band, own percentage and reasons, read off the page. How the page stands today, so a past day cannot be had.
    Report("me_quality", "meesho", "Meesho product quality", BROWSER, DAILY, "csv", cannot_backfill=_SNAPSHOT),
    # **THREE THINGS COME OUT OF THE ADS SWEEP AND ONLY ONE OF THEM WAS EVER
    # DECLARED.** Measured in the working reference on 2026-09-08, by reading
    # every place a Drive folder is named in its own source: its single ads job
    # writes into THREE folders -- master, summary and catalogue -- and its own
    # `ME_ADS` folder receives nothing at all. **The `meesho_ads.xlsx` name in
    # its config is dead**, and that is where the `xlsx` which used to stand here
    # came from. Every one of the three is a CSV the page builds, so `csv`.
    #
    # **THEY ARE THREE REPORTS RATHER THAN ONE BECAUSE THEY ARE THREE FILES.**
    # Different columns and a different one-row-per-what: a report carries one
    # extension and lands as one file, so one entry cannot describe three. They
    # are written the way the seven Flipkart ad reports already are -- one of
    # them fetches the campaign list and the rest declare they cannot run without
    # it, so one cause shows as one problem (Rule 10).
    #
    # **NONE OF THE THREE CAN BE FETCHED BY THE BROWSER DOOR AS IT STANDS**, and
    # that is said out loud in `recipes.py` rather than left as a hole.
    Report("me_ads", "meesho", "Meesho ads, campaigns so far", BROWSER, DAILY, "csv",
           # **A LIFETIME TOTAL STAMPED WITH THE DAY IT WAS READ.** One row per
           # live campaign, its takings since it began, written over the same row
           # every run. Nobody can be asked what that total stood at on a past
           # day, so a re-fetch under a past day's name is the Class E fault
           # again -- today's picture filed under the 3rd.
           cannot_backfill=(
               "This is a campaign's takings since it began, read on the day it was "
               "taken. Meesho keeps no record of what that total stood at on an "
               "earlier day, so only the day it was taken can be fetched."
           )),
    # **THESE TWO ASK FOR A DAY AND ARE GIVEN IT.** The campaign details address
    # is called with the wanted day at both ends of its range, so a past day is a
    # real thing to ask for and neither carries a refusal.
    Report("me_ads_summary", "meesho", "Meesho ads, by campaign by day", BROWSER, DAILY, "csv",
           depends_on=("me_ads",)),
    Report("me_ads_catalog", "meesho", "Meesho ads, by catalogue by day", BROWSER, DAILY, "csv",
           depends_on=("me_ads",)),
    # ---- Amazon. **The one platform already approved and documented, with no
    # ---- browser anywhere near it.** This is the report the whole spine gets
    # ---- proven on, precisely because nothing is built there yet and so nothing
    # ---- can break by being touched.
    # **BY THE BROWSER SINCE N018 (his ruling D726).** Orders > Order reports > All Orders, by Last Updated date, last day; the same tab-separated order file the reader already reads. A rolling day from the
    # request, so a past day cannot be asked for again by the run.
    # **AS7b (D947/D949): THE NIGHTLY RUN ASKS FOR IT BY THE API WHERE THE SELLER'S KEYS ALLOW THIS REPORT; a day the API did not bring has no verified line, so the extension's browser walk takes it.** Same file name either way. The newest day only, as the browser walk.
    Report("az_orders", "amazon", "Amazon orders", API, DAILY, "csv", the_box_can_ask_past_days=True,
           cannot_backfill="Amazon's All Orders page is asked for the last day only, so a day already gone cannot be fetched again by the run (the page itself offers exact dates, which the walk does not use yet)."),
    # **AMAZON MAKES THIS ONE ITSELF AND THERE IS NO WAY TO ASK FOR IT.** Its own
    # documentation: settlement reports cannot be requested. So a day it did not
    # publish one is not a day anybody is owed anything.
    # **BY THE BROWSER SINCE N018 (his ruling D726):** Finance > Manage payments > All Statements, the "Download Flat File V2" of EVERY closed weekly statement the Drive does not already hold, each filed under the day it ended, so a past day is nothing special: whatever is missing is picked up (Control's ruling, 26 Oct 2026).
    Report("az_settlements", "amazon", "Amazon settlements", BROWSER, WHEN_THEY_PUBLISH_IT, "csv"),
    # **BY THE BROWSER SINCE N018 (his ruling D726, 25 Oct 2026: Amazon no longer goes through the SP-API).** Seller Central > Orders > Order reports > Seller fulfilled return
    # reports > All Returns; the file is the same tab-separated return file the reader already reads. **BY EXACT DATE SINCE AJ12 (R168):** the page's "Exact dates" takes the day typed, so a missed day is owed and asked for
    # again like every other go-back report.
    # **AS7b (D947/D949): by the API where the keys allow this report, the browser walk where they do not (see az_orders).**
    Report("az_returns", "amazon", "Amazon returns", API, DAILY, "csv"),
    # **ONE SNAPSHOT BY THE API DOOR (v0.1.21 job 6): what Amazon hides from buyers and why.** A picture of now, asked with no dates, so
    # a past day cannot be fetched again. **`az_health` IS NOT HERE ON PURPOSE:** Amazon's page does not state its file format and
    # `landing.what_it_really_is` refuses any body that starts with `{` as "a message rather than a report", so listed here it would
    # cost two rationed requests a night and land nothing. It joins this list with the landing rule once the first real file (plan
    # sample A5) shows the bytes. The door side (`amazon.py`) is ready.
    Report("az_suppressed", "amazon", "Amazon suppressed listings", API, DAILY, "csv", cannot_backfill=_SNAPSHOT, snapshot=True),
    # **THE ONE AMAZON REPORT FETCHED BY WALKING THE PAGE (AutoSync v0.1.21 lane 1 job 7, his preference: the browser walk, so it works for every seller, with or
    # without API keys).** Business Reports > By ASIN > Detail Page Sales and Traffic by Child Item, one day, Download (.csv). Amazon takes a past day, so it
    # can be asked for again.
    Report("az_traffic", "amazon", "Amazon listing traffic", BROWSER, DAILY, "csv"),
    # **AMAZON'S SAFE-T CLAIMS BY THE BROWSER (N018, his ruling D726).** Seller Central > Orders > Manage claims > Manage SAFE-T claims > Download the SAFE-T Report, type "SAFE-T Claims",
    # dates Yesterday / last 7, 30, 60 days / Exact dates; Amazon builds it in seconds. The recipe chooses the two dropdown options by pressing their words (no new step), not yet run live;
    # the reader is `claims.read_safet_records`.
    Report("az_claims", "amazon", "Amazon SAFE-T claims", BROWSER, DAILY, "csv",
           cannot_backfill="The page offers Yesterday, the last 7, 30 or 60 days, or exact dates; the run asks for one of the relative ones, so a day already gone cannot be fetched again by the run. "
                           "Overlapping files are expected and are settled by the SAFE-T claim id."),
    # **AMAZON'S ACCOUNT HEALTH BY THE BROWSER (N018, his ruling D726).** Account health > Manage account health: five figures on the page (the rating and four rates), no download, so they are read off the
    # page and written as the day's own one-row file, like Meesho's views. How the page stands today, so a past day cannot be had.
    Report("az_health", "amazon", "Amazon account health", BROWSER, DAILY, "csv", cannot_backfill=_SNAPSHOT),
    # **AMAZON ADS BY THE BROWSER (N018, his ruling D726; Control's word: build it anyway; D728 refined 26 Oct 2026).** Amazon Ads console (`advertising.amazon.in`) > Reporting: ONE saved Campaign report named `Kartaan campaign by day` (the Date column, the last 30 days, once, CSV) is
    # created by the walk the first time it is missing; every run takes its latest file, one row per campaign per day of the last 30 days, so a day missed on an earlier run and a first look-back are covered by every run. A day with no ads is no row at all: nothing to process.
    Report("az_ads", "amazon", "Amazon ads, campaigns by day", BROWSER, DAILY, "csv",
           cannot_backfill="Every run takes the saved report's last 30 days, so a day that was missed is already in the newest file; the ads site is visited once per run, not once per owed day."),
    # **THE TWO AMAZON FILES MADE ON REQUEST (AutoSync v0.1.21 lane 1 job 8).** Seller Central > Products > Product reports (Inventory Reports): the seller
    # presses Request Report, Amazon builds a tab-separated text file (up to 45 minutes, a new one at most once in 24 hours) and a row with a Download button
    # appears. Both are pictures of right now. Amazon's own text says ".txt" and the files are landed as such.
    # All Listings holds every listing, active AND inactive, with a `status` column.
    Report("az_listings", "amazon", "Amazon All Listings", BROWSER, EVERY_THREE_DAYS, "txt", cannot_backfill=_SNAPSHOT),
    # Amazon's own fee estimate per SKU; a row Amazon has no estimate for says `--`.
    Report("az_fee_preview", "amazon", "Amazon Referral Fee Preview", BROWSER, EVERY_THREE_DAYS, "txt", cannot_backfill=_SNAPSHOT),
)


BY_ID = {r.id: r for r in REPORTS}


def report(report_id: str) -> Report:
    """One report by its id, or a refusal naming it.

    **REFUSES RATHER THAN ANSWERING None.** A lookup that answers nothing for an
    id nobody knows lets a typo travel: the reference had a job list and a
    manifest slot list keyed separately, and a slot naming a job that did not
    exist read as "missing" for ever with nothing to explain it.
    """
    found = BY_ID.get(report_id)
    if found is None:
        raise KeyError(f"{report_id!r} is not a report Kartaan knows about.")
    return found


def on_the_browser_door() -> Tuple[Report, ...]:
    """Every report that still needs a browser. The number that should fall."""
    return tuple(r for r in REPORTS if r.door == BROWSER)


def on_the_api_door() -> Tuple[Report, ...]:
    """Every report that can be fetched with nobody present.

    **THIS IS WHAT THE SCHEDULED JOB IS ALLOWED TO TRY, and it is asked here
    rather than worked out by whoever is asking.** The job runs in GitHub Actions
    and the browser is on the seller's own desk (D107) -- those two cannot reach
    each other, so a job that helped itself to the whole list would spend every
    night failing on twenty-one reports it was never able to fetch, and the log
    would say the platform was broken.

    Written beside its twin on purpose. Each caller filtering the list itself is
    a second copy of one fact, and the day a report moves from `browser` to `api`
    -- which D100 says is one word -- the copy that nobody remembered is the one
    that goes on being wrong.
    """
    return tuple(r for r in REPORTS if r.door == API)


def blocked_by(report_id: str, failed_ids) -> Optional[str]:
    """Which of this report's dependencies failed, or None. Rule 10.

    **THE POINT IS THAT ONE CAUSE SHOWS AS ONE PROBLEM.** Six ad reports failing
    because the campaign list did not arrive is one failure, not seven, and a
    board that counts seven tells nobody how many things are actually wrong.
    """
    failed = set(failed_ids or ())
    stopped = [d for d in report(report_id).depends_on if d in failed]
    if not stopped:
        return None
    return ", ".join(stopped)
