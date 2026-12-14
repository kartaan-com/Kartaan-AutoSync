"""Past Amazon orders and returns, for days a person names, by the seller's own SP-API keys (R1003, RH1-B).

**STARTED BY HAND ONLY**: the workflow's `amazon_history` button (`AMAZON_HISTORY`), e.g. `2026-01-01:2026-08-25,2026-09-01`. A night
fetches the newest days; nothing else reaches a month already gone.

**AMAZON'S LIMITS** are the span of one request: orders 30 days ("limited to 30 days. However, you can select any start date"), returns 60
(`amazon.py` `max_days`, developer-docs.amazon report-type-values pages, read 14 Dec 2026). One range file may name 31 days at most
(`landing.MOST_DAYS_IN_A_RANGE_FILE`), so each request takes the smaller of the two. `createReport` is one a minute after a burst of 15.

**NOTHING IS REMEMBERED BETWEEN RUNS.** Running the same days again asks again and replaces the same-named files.
"""

from datetime import date, timedelta

import amazon
from amazon_door import Throttled
from landing import MOST_DAYS_IN_A_RANGE_FILE, file_name_for_range
from reports import report as kartaan_report

# The reports with a past: settlements cannot be asked for, and the rest are pictures of today.
REPORTS = ("az_orders", "az_returns")

# How many times a report still being built is looked at again before it is left (with `how_long_to_wait`, about 40 minutes).
ROUNDS = 12
# Requests one press may make, so that asking and waiting end inside the job's 60 minutes. 1 January to 18 September needs 20.
MOST_ASKS = 24


def spans(said: str, today: date):
    """`"a:b,c"` as [(first, last), ...]. Anything wrong refuses the whole line, before Amazon is asked for anything."""
    out = []
    for part in (one.strip() for one in said.split(",")):
        first, _, last = part.partition(":")
        try:
            span = (date.fromisoformat(first.strip()), date.fromisoformat((last or first).strip()))
        except ValueError:
            raise ValueError(f"{part!r} is not a day or a first:last pair, like 2026-01-01:2026-01-31.") from None
        if span[0] > span[1]:
            raise ValueError(f"{part!r} ends before it starts.")
        if span[1] >= today:
            raise ValueError(f"{part!r} reaches a day that is not over yet.")
        out.append(span)
    return out


def pieces(first: date, last: date, at_most: int):
    """The span cut into requests of at most `at_most` days, oldest first."""
    while first <= last:
        end = min(last, first + timedelta(days=at_most - 1))
        yield first, end
        first = end + timedelta(days=1)


def run(door, put_file, say, sleep, asked: str, today: date) -> int:
    """Ask Amazon for every piece, then collect each. 0 when every piece landed or Amazon had nothing for it, else 1.

    `put_file(report_id, file_name, body)` is the Drive door; `sleep` is handed in so the checks do not wait.
    """
    try:
        wanted = spans(asked, today)
    except ValueError as wrong:
        say(f"Nothing was asked for: {wrong}")
        return 1
    asks = [(report_id, first, last) for report_id in REPORTS for span in wanted
            for first, last in pieces(*span, min(amazon.amazon_report(report_id).max_days, MOST_DAYS_IN_A_RANGE_FILE))]
    if len(asks) > MOST_ASKS:
        say(f"Nothing was asked for: that is {len(asks)} requests to Amazon and one run takes {MOST_ASKS}. Name fewer days.")
        return 1
    waiting = []
    bad = 0
    _, burst = amazon.RATE_LIMITS["createReport"]
    for spent, (report_id, first, last) in enumerate(asks):
        what = f"{report_id} {first} to {last}"
        if spent >= burst:
            sleep(amazon.seconds_between("createReport"))
        try:
            waiting.append((report_id, first, last, door.ask_for(report_id, first, last)))
            say(f"{what}: asked Amazon for it.")
        except Exception as wrong:  # noqa: BLE001 - said against its own piece; the others are still asked
            bad += 1
            say(f"{what}: NOT ASKED. {wrong}")
    for attempt in range(ROUNDS):
        if not waiting:
            break
        sleep(amazon.how_long_to_wait(attempt))
        still = []
        for report_id, first, last, theirs in waiting:
            what = f"{report_id} {first} to {last}"
            try:
                where = door.where_it_got(theirs)
                if where.state == amazon.WAITING:
                    still.append((report_id, first, last, theirs))
                elif where.state == amazon.NOTHING_TO_FETCH:
                    say(f"{what}: Amazon has nothing for these days.")
                elif where.state == amazon.READY:
                    body = door.download(where.document_id)
                    if not body:
                        raise RuntimeError("Amazon gave a file with nothing in it, so nothing was written.")
                    name = file_name_for_range(kartaan_report(report_id), first, last)
                    put_file(report_id, name, body)
                    say(f"{what}: landed {name} ({len(body)} bytes).")
                else:
                    raise RuntimeError(where.say)
            except Throttled:
                still.append((report_id, first, last, theirs))
            except Exception as wrong:  # noqa: BLE001 - said against its own piece; the others are still collected
                bad += 1
                say(f"{what}: FAILED. {wrong}")
        waiting = still
    for report_id, first, last, _ in waiting:
        say(f"{report_id} {first} to {last}: Amazon had not finished it. Run the same days again.")
    return 1 if bad or waiting else 0
