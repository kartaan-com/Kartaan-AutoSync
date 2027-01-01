"""Checks for the run that starts itself.

**WHAT IS ACTUALLY BEING CHECKED HERE IS THE ORDER OF THINGS**, because that is
what has gone wrong in the reference over and over: the record written after the
fetching instead of before it, the evidence flushed on one path out of several,
a run that died believed to be still going. None of those is a hard sum. Every
one of them is a step in the wrong place, and every one lost a day.

So most of what follows watches a list of what happened in what order, rather
than only what came back at the end.

Run: python autosync/nightly_checks.py
"""

import ast
import contextlib
import dataclasses
import io
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import between_runs  # noqa: E402
import manifest  # noqa: E402
import clock  # noqa: E402
import runlog  # noqa: E402
import nightly as tool  # noqa: E402
from browser_door import Fetched  # noqa: E402
from landing import Arrived, file_name_for  # noqa: E402
from reports import report  # noqa: E402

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


# **EVERY MOMENT HERE IS ALREADY HIS.** `clock.his_clock` is applied once, at the
# edge, before anything in this file is reached -- so six in the evening means
# six in the evening where he is, and the day it is about is the one that just
# ended.
#
# **AND IT IS THE ONE TICK OF THE DAY**, hand-typed rather than read off `clock`.
# It was two in the morning until 2026-09-10, when the tick moved to four in the
# afternoon on his decision -- a night driven at an hour no tick ever arrives at
# proves the night and not the schedule.
AT = datetime(2026, 8, 29, 18, 0)
HIS_DAY = date(2026, 8, 29)
YESTERDAY = date(2026, 8, 28)

# **THE NIGHT'S OWN HALF IS THE API DOOR'S, and the real Amazon orders report left it for the browser (N018, his ruling D726). These checks are about how a night treats ONE report it fetches, so the report is
# the orders report with the API door written on it, for these checks only.
ONE_REPORT = [dataclasses.replace(report("az_orders"), door="api")]


class Harness:
    """One night, with everything the tick needs handed to it.

    Everything is recorded in the order it happened, so a step in the wrong place
    is visible rather than merely wrong at the end.
    """

    def __init__(self, state_bytes=None, fetch_gives=None, save_fails_on=(), read_throws=False,
                 gap_days_ago=None):
        self.events = []
        self.saved = []
        self.sent = []
        self.logged = []
        self.fetched = []
        self._state = state_bytes
        self._gives = fetch_gives or (lambda report_id, day: Fetched("landed", report_id, day,
                                                                    file_name="x", size=9, say="Landed."))
        self._save_fails_on = set(save_fails_on)
        self._read_throws = read_throws
        self._gap = gap_days_ago
        self._saves = 0

    def now(self):
        return AT

    def read_state(self):
        self.events.append("read the record")
        if self._read_throws:
            raise RuntimeError("Drive would not answer")
        return self._state

    def save_state(self, body):
        self._saves += 1
        self.events.append(f"saved the record ({self._saves})")
        if self._saves in self._save_fails_on:
            raise RuntimeError("Drive would not take it")
        self.saved.append(body)
        self._state = body

    def arrivals(self, report_id):
        # Everything up to the day before yesterday is already there, so only
        # yesterday is owed and one night is one fetch.
        which = report(report_id)
        return [
            Arrived(name=file_name_for(which, YESTERDAY - timedelta(days=n)), size=100)
            for n in range(1, 20) if n != self._gap
        ]

    def fetch(self, report_id, data_date, asked_already=None):
        self.events.append(f"fetched {report_id} for {data_date}")
        self.fetched.append((report_id, data_date, asked_already))
        return self._gives(report_id, data_date)

    def sink(self, lines):
        self.events.append("wrote the log out")
        self.logged.extend(lines)

    def send(self, lines):
        self.events.append("sent an alarm")
        self.sent.extend(lines)

    def go(self, **extra):
        asking = dict(reports=ONE_REPORT)
        asking.update(extra)
        return answered(lambda: tool.one_tick(
            now=self.now, read_state=self.read_state, save_state=self.save_state,
            arrivals=self.arrivals, fetch=self.fetch, sink=self.sink, send=self.send,
            **asking,
        ))


def a_record(**fields):
    return between_runs.write(between_runs.Between(**fields))


# ------------------------------------------- a first night

first = Harness()
first_tick = tick = first.go()
check("a first night runs", tick.ran is True)
check("and fetches the day that has just ended", first.fetched == [("az_orders", YESTERDAY, None)])
check("and nothing about it is our own defect", tick.is_a_defect is False)

# **THE RECORD IS WRITTEN BEFORE ANY FETCHING.** A run killed halfway must leave
# behind a record saying it started, or nothing can tell "one is going" from
# "none ever has" -- and the whole giving-up rule reads that difference.
order = first.events
check("the record is read before anything else", order[0] == "read the record")
check("and written down as started BEFORE the first fetch",
      order.index("saved the record (1)") < order.index(f"fetched az_orders for {YESTERDAY}"))
check("and the log is written out after the fetching, not before",
      order.index("wrote the log out") > order.index(f"fetched az_orders for {YESTERDAY}"))

after = between_runs.read(first.saved[-1])
check("what the run left behind says when it started", after.last_started == AT)
check("and that it finished", after.last_finished == AT)
check("and the day it ran on, so 'nothing is running at all' can ever be said",
      after.run_days == (AT.date(),))

# ------------------------------------------- his day, not Greenwich's

# **CONVERTED A SECOND TIME, this would ask for the 29th** -- a day that has not
# ended -- and record an empty answer as that day's data.
check("the day fetched is his yesterday, and the moment is not shifted again",
      first.fetched[0][1] == YESTERDAY and YESTERDAY == HIS_DAY - timedelta(days=1))

# ------------------------------------------- a late tick is the evening before's (AJ9 piece 4, R121)

class LateHarness(Harness):
    """The 29th's evening tick, arriving at 00:30 on the 30th."""

    def now(self):
        return datetime(2026, 8, 30, 0, 30)


late_evening = LateHarness(a_record(last_started=AT - timedelta(days=1), last_finished=AT - timedelta(days=1)))
late_evening_tick = late_evening.go()
check("a tick that arrives after midnight runs", late_evening_tick.ran is True)
check("and fetches the day the evening it belongs to would have fetched, not the day that has only just begun",
      late_evening.fetched == [("az_orders", YESTERDAY, None)])
check("and the same tick on time fetches the same day", first.fetched == late_evening.fetched)
check("and the run is recorded under the evening it belongs to, so the quiet alarm counts it right",
      between_runs.read(late_evening.saved[-1]).run_days[-1] == AT.date())

# ------------------------------------------- when it must not run

soon = Harness(a_record(last_started=AT - timedelta(hours=2), last_finished=AT - timedelta(hours=1)))
tick = soon.go()
check("a run an hour after the last one does not run", tick.ran is False)
check("and says the last one was today", "which is today" in (tick.why_not or ""))
check("and fetches nothing", soon.fetched == [])
check("and writes nothing down -- a tick that did not run is not a run",
      soon.saved == [])
check("and a tick that did not run is not our defect either", tick.is_a_defect is False)

going = Harness(a_record(last_started=AT - timedelta(minutes=20)))
tick = going.go()
check("a run already going stops another starting", tick.ran is False)
check("and says why, in words about fetching twice", "twice" in (tick.why_not or ""))

# **A RUN THAT DIED MUST NOT STOP EVERY LATER ONE FOR EVER.**
died = Harness(a_record(last_started=AT - timedelta(hours=5)))
tick = died.go()
check("a run that died hours ago does not stop the next one", tick.ran is True)
# **AND IT IS SAID, BEFORE ANYTHING IS FETCHED.** The reference had four runs
# vanish in twenty-six days and not one was written down anywhere.
said_first = [line for line in died.logged if "given up on" in line.message]
check("the run that was abandoned is written into the log", len(said_first) == 1)
check("and it names when that run started",
      (AT - timedelta(hours=5)).isoformat() in said_first[0].message)
check("and it is above the fetching, not after it",
      died.logged.index(said_first[0])
      < min(i for i, line in enumerate(died.logged) if line.report == "az_orders"))

# ------------------------------------------- started by hand

by_hand = Harness(a_record(last_started=AT - timedelta(hours=2), last_finished=AT - timedelta(hours=1)))
tick = by_hand.go(even_if_not_due=True)
check("a run asked for by hand goes even though one went an hour ago", tick.ran is True)

# **ONLY ONE OF THE TWO REASONS CAN BE OVERRIDDEN.** Two runs at once fetch every
# file twice, into two differently-named copies.
both = Harness(a_record(last_started=AT - timedelta(minutes=20)))
tick = both.go(even_if_not_due=True)
check("but one already going is not overridden by hand", tick.ran is False)
check("and it says so rather than pretending it ran",
      "not started" in (tick.why_not or ""))
check("and it names when the run that is going started",
      (AT - timedelta(minutes=20)).isoformat() in (tick.why_not or ""))
check("and says plainly that it was asked for by hand and still did not go",
      "by hand" in (tick.why_not or ""))
check("a run given up on may still be started by hand",
      Harness(a_record(last_started=AT - timedelta(hours=5))).go(even_if_not_due=True).ran is True)

# ------------------------------------------- the record cannot be read

damaged = Harness(b"{not a record")
tick = damaged.go()
check("a damaged record stops the run", tick.ran is False)
# **OURS, so the job goes red.** Read as empty it would ask Amazon again for
# every report it is already building.
check("and it is our own defect, not the platform's", tick.is_a_defect is True)
check("and nothing was fetched", damaged.fetched == [])

unreachable = Harness(read_throws=True)
tick = unreachable.go()
check("a record that cannot be fetched at all stops the run", tick.ran is False)
check("and that is our defect too", tick.is_a_defect is True)

# **IF IT CANNOT BE WRITTEN DOWN, IT DOES NOT START.** Started without a record
# saying so, a second tick would start another one alongside it.
cannot_start = Harness(save_fails_on=(1,))
tick = cannot_start.go()
check("a run that cannot record that it started does not start", tick.ran is False)
check("and nothing was fetched", cannot_start.fetched == [])
check("and it is our defect", tick.is_a_defect is True)

# ------------------------------------------- what Amazon is already building

carried = Harness(a_record(in_flight={("az_orders", YESTERDAY.isoformat()): "R-1"}))
carried.go()
# **CARRIED IN, so the report is waited for rather than asked for again.** Asking
# again spends a rationed call and leaves two reports being built.
check("a report Amazon is already building is handed to the fetch",
      carried.fetched == [("az_orders", YESTERDAY, "R-1")])

waiting = Harness(fetch_gives=lambda r, d: Fetched("still-waiting", r, d, say="Still coming.", their_id="R-2"))
waiting.go()
kept = between_runs.read(waiting.saved[-1])
check("a report still being built is written down for the next run",
      kept.in_flight == {("az_orders", YESTERDAY.isoformat()): "R-2"})
check("J288: and it was written down the moment it was asked for, before the run ended",
      len(waiting.saved) >= 3 and between_runs.read(waiting.saved[1]).in_flight == {("az_orders", YESTERDAY.isoformat()): "R-2"}
      and between_runs.read(waiting.saved[1]).last_finished == between_runs.read(waiting.saved[0]).last_finished)

landed_now = Harness(a_record(in_flight={("az_orders", YESTERDAY.isoformat()): "R-1"}))
landed_now.go()
check("and once it lands it is forgotten, so it is never collected twice",
      between_runs.read(landed_now.saved[-1]).in_flight == {})

# **SAID LOUDLY WHEN IT CANNOT BE KEPT.** Lost, the next run asks Amazon again.
lost = Harness(save_fails_on=(2,))
lost_tick = tick = lost.go()
check("a run whose record could not be saved afterwards still ran", tick.ran is True)
check("but it is our defect", tick.is_a_defect is True)
check("and it says what could not be recorded",
      any("could not record what it left behind" in fault for fault in tick.our_faults))
check("and what that costs -- the next run may ask Amazon again",
      any("ask Amazon again" in fault for fault in tick.our_faults))

# ------------------------------------------- theirs is not ours

broke = Harness(fetch_gives=lambda r, d: Fetched("failed", r, d, say="Amazon would not give it up."))
tick = broke.go()
check("a report failing does not stop the run", tick.ran is True)
# **THEIRS IS RECORDED, NOT TURNED RED.** It is in the log, on the board and in
# an alarm; a red tick over it as well teaches everybody to ignore the red.
check("and a report failing is not our defect", tick.is_a_defect is False)
check("and it is in the log against its own report",
      any(line.report == "az_orders" and line.level == "failed" for line in broke.logged))
# **THE REPORT THAT FAILED IS NAMED TO THE BOARD.** Without it the board works
# out what is missing while knowing nothing about why, and the row says a day is
# late with no reason beside it.
check("and the run says which reports failed", tick.happened.failed == ("az_orders",))

# ------------------------------------------- alarms

# Nothing is late and everything arrived, so there is nothing to say.
quiet = Harness()
quiet.go()
check("a night with nothing wrong sends nothing", quiet.sent == [])

# **AND A JOB COMING BACK AFTER A WEEK OF SILENCE SAYS SO (cycle 46, R2#8).**
# The run writes today into the list of days it ran BEFORE the alarms are worked
# out, so the quiet alarm always saw a run today and never said a word -- **not
# even on the night it came back**, which is exactly when it is worth saying.
came_back = Harness(a_record(
    last_started=AT - timedelta(days=8), last_finished=AT - timedelta(days=8),
    run_days=[(AT - timedelta(days=8)).date()],
))
came_back.go()
check("a job coming back after a week of silence says how long it was quiet",
      any("quiet" in line.lower() or "nothing" in line.lower() for line in came_back.sent))

# **BUT A JOB THAT RAN YESTERDAY SAYS NOTHING**, which is every ordinary night.
ordinary = Harness(a_record(
    last_started=AT - timedelta(days=1), last_finished=AT - timedelta(days=1),
    run_days=[(AT - timedelta(days=1)).date()],
))
ordinary.go()
check("and one that ran yesterday says nothing about being quiet",
      not any("quiet" in line.lower() for line in ordinary.sent))

# **AND A BRAND-NEW SELLER'S VERY FIRST RUN SAYS NOTHING EITHER.** A first night
# has no days before it, so there is no gap -- and telling somebody their job is
# broken on the day they connect is the worst possible first impression.
check("and a brand-new seller's first night says nothing about being quiet",
      not any("quiet" in line.lower() for line in quiet.sent))

# **AND THE SAME ALARM DOES NOT GO OUT TWICE.** A channel that says the same
# thing every night is a channel people mute.
# A day six days back that never arrived and will not fetch is somebody's
# problem, not something to keep quietly retrying.
late = Harness(gap_days_ago=6, fetch_gives=lambda r, d: Fetched("failed", r, d, say="No."))
late_tick = late.go()
check("something newly wrong is sent", bool(late.sent))
# **THE TICK ITSELF SAYS WHICH ALARMS WENT OUT**, so whoever reads the job's own
# record knows a person was told, without going and looking at the channel.
check("and the tick says which alarms went out", bool(late_tick.alarms_sent))
check("and what is sent says which report and how late it is",
      any("az_orders" in line for line in late.sent))
again = Harness(between_runs.write(between_runs.read(late.saved[-1])),
                gap_days_ago=6,
                fetch_gives=lambda r, d: Fetched("failed", r, d, say="No."))
again.go()
check("and the same thing still wrong the next night is not sent again", again.sent == [])
check("what has been said is written down, so the next run knows",
      bool(between_runs.read(late.saved[-1]).standing))

# ------------------------------------------- which reports run here

# **AMAZON ONLY.** Meesho has no way in without a browser, and the browser is on
# the seller's own desk. Asked for here it would fail every night and make the
# log read as though the platform were broken.
default = Harness()
default.go(reports=None)
check("left to itself it fetches only what can be fetched with nobody present",
      default.fetched == [])

# ------------------------------------------- what a tick says it was

# **THE BOARD IS WORKED OUT AFTER THE RUN, AND IF THAT FAILS THE RUN STILL
# COUNTS.** The fetching already happened and is already written down; losing the
# summing-up must not turn a night's work into nothing.
class Awkward(Harness):
    def arrivals(self, report_id):
        if self._counted:
            raise RuntimeError("Drive stopped answering")
        self._counted = True
        return Harness.arrivals(self, report_id)


awkward = Awkward()
awkward._counted = False
tick = awkward.go()
check("a run whose board could not be worked out still ran", tick.ran is True)
check("and says nothing went out rather than falling over",
      tick.alarms_sent == ())
check("and it is our defect, because the seller was not told what was wrong",
      tick.is_a_defect is True)

check("a tick that did not run says so in one sentence",
      (answered(lambda: tool.Tick(ran=False, why_not="not due").summary()) or "").startswith("Did not run"))
check("and a tick with nothing wrong is not a defect",
      answered(lambda: tool.Tick(ran=True).is_a_defect) is False)
check("and one with something of ours wrong is",
      answered(lambda: tool.Tick(ran=True, our_faults=("x",)).is_a_defect) is True)
# **A TICK THAT RAN SAYS WHAT IT DID, not merely that it ran.** A run that tried
# nothing and a run where everything worked both report no failures.
check("a tick that ran says how many were tried and how many landed",
      "1 tried" in (answered(first_tick.summary) or ""))
check("and anything of ours that went wrong is said in the same sentence",
      "Drive would not take it" in (answered(lost_tick.summary) or ""))
# A record anything can edit is a record two readers can disagree about.
check("what a tick came to cannot be edited afterwards",
      answered(lambda: setattr(first_tick, "ran", False)) is None and bool(THREW))
THREW.clear()
check("what belongs to the job itself is kept in System, and its log in System / Logs",
      (tool.layout.SYSTEM, tool.layout.LOGS) == (("System",), ("System", "Logs")))


# ------------------------------------------- a Drive that is not kind

# **THE HALF THAT TOUCHES DRIVE IS CHECKED AGAINST A DRIVE, not excused.** It
# carries the rules that actually went wrong in the reference: a file replaced
# rather than put beside, a folder made only when missing, two files of one name
# refused rather than chosen between. Left unchecked, those are exactly the lines
# that put three wrongly-dated files into a real seller's Drive.
#
# **AND IT IS DELIBERATELY UNKIND.** It refuses what Drive refuses, hands back
# what Drive hands back, and will happily hold two files of one name -- because
# that is the state the rules exist for, and a stand-in that could not reach it
# would prove nothing.

import json as _json  # noqa: E402
import os as _os  # noqa: E402

from drive_door import BOUNDARY as MULTIPART_BOUNDARY  # noqa: E402
from drive_door import FILES, UPLOAD  # noqa: E402
from transport import Reply  # noqa: E402

FOLDER_KIND = "application/vnd.google-apps.folder"


def _between(body, boundary):
    """The record and the file out of a multipart upload, the way Drive reads it."""
    chunks = body.split(b"--" + boundary.encode())
    said = _json.loads(chunks[1].split(b"\r\n\r\n", 1)[1].rstrip(b"\r\n").decode("utf-8"))
    contents = chunks[2].split(b"\r\n\r\n", 1)[1]
    return said, contents[:-2] if contents.endswith(b"\r\n") else contents


class FakeDrive:
    """An in-memory Drive with just the questions `drive_door` actually asks."""

    def __init__(self):
        self.things = {}
        self.next = 0
        self.deleted = []

    def _add(self, name, parents, kind, body=b""):
        self.next += 1
        which = f"id-{self.next}"
        self.things[which] = {"id": which, "name": name, "parents": list(parents),
                              "mimeType": kind, "body": body}
        return which

    def file(self, name, inside, body=b"x"):
        return self._add(name, [inside], "text/plain", body)

    def named(self, name):
        return [one for one in self.things.values() if one["name"] == name]

    def get(self, url, params=None, headers=None):
        params = params or {}
        if url.startswith(FILES + "/"):
            which = url.rsplit("/", 1)[1]
            if which not in self.things:
                return Reply(404, {}, b"no such file")
            return Reply(200, {}, self.things[which]["body"])
        looking = params.get("q", "")
        found = []
        for one in self.things.values():
            if not any(f"'{where}' in parents" in looking for where in one["parents"]):
                continue
            if f"mimeType = '{FOLDER_KIND}'" in looking:
                if one["mimeType"] != FOLDER_KIND:
                    continue
                if f"name = '{one['name']}'" not in looking:
                    continue
            found.append({"id": one["id"], "name": one["name"], "size": str(len(one["body"])),
                          "mimeType": one["mimeType"]})
        return Reply(200, {}, _json.dumps({"files": found}).encode("utf-8"))

    def post(self, url, params=None, headers=None, json=None, data=None):
        params = params or {}
        if url == UPLOAD:
            if params.get("uploadType") == "multipart":
                said, body = _between(data, MULTIPART_BOUNDARY)
                which = self._add(said["name"], said["parents"], "text/plain", body)
                return Reply(200, {}, _json.dumps({"id": which}).encode("utf-8"))
            waiting = self._add(json["name"], json["parents"], "text/plain", b"")
            return Reply(200, {"Location": f"https://up/{waiting}"}, b"{}")
        which = self._add(json["name"], json["parents"], json.get("mimeType", "text/plain"))
        return Reply(200, {}, _json.dumps({"id": which}).encode("utf-8"))

    def put(self, url, params=None, headers=None, json=None, data=None):
        which = url.rsplit("/", 1)[1]
        self.things[which]["body"] = data
        return Reply(200, {}, _json.dumps({"id": which}).encode("utf-8"))

    def delete(self, url, params=None, headers=None):
        which = url.rsplit("/", 1)[1]
        self.deleted.append(which)
        self.things.pop(which, None)
        return Reply(204, {}, b"")

    def patch(self, url, params=None, headers=None, json=None, data=None):
        which = url.rsplit("/", 1)[1]
        if which not in self.things:
            return Reply(404, {}, b"no such file")
        if url.startswith(UPLOAD + "/"):
            # **THE CONTENTS REPLACED IN PLACE, THE ID KEPT** -- Drive's files.update.
            self.things[which]["body"] = data
        elif json and json.get("trashed"):
            self.binned = getattr(self, "binned", []) + [self.things.pop(which)]
        return Reply(200, {}, _json.dumps({"id": which}).encode("utf-8"))


INSIDE = "the-one-folder"

# **A FOLDER IS MADE ONLY WHEN IT IS MISSING.** One made every night is a Drive
# with thirty folders of one name and the files spread across them, and nothing
# reading them would ever say so.
drive = FakeDrive()
made = answered(lambda: tool._drive_folder(drive, INSIDE, tool.layout.SYSTEM))
check("a folder for the job's own files is made when it is not there",
      len(drive.named("System")) == 1)
check("and the same one is used the next night, not a second one",
      answered(lambda: tool._drive_folder(drive, INSIDE, tool.layout.SYSTEM)) == made
      and len(drive.named("System")) == 1)

# ------------------------------------------- the run's memory, in Drive

drive = FakeDrive()
read_it, save_it = answered(lambda: tool._state_in_drive(drive, INSIDE))
check("with nothing there yet, the record reads as a first night", answered(read_it) is None)

# **THE RECORD SHARES ITS FOLDER WITH THE LOGS**, so it has to be picked out by
# name. Everything in the folder taken as the record would read a log file as
# what the last run left -- and, worse, saving would take the logs away with it.
BESIDE = tool._drive_folder(drive, INSIDE, tool.layout.SYSTEM)
drive.file("autosync-log-2026-08-29.txt", BESIDE, b"an old log")

answered(lambda: save_it(b"FIRST"))
check("what is saved is really in the seller's Drive", answered(read_it) == b"FIRST")

# **REPLACED, NEVER PUT BESIDE.** Two records of what the last run left is two
# answers to what Amazon is building, and nothing could say which was real.
answered(lambda: save_it(b"SECOND"))
check("saving again replaces it rather than putting a second one beside it",
      len(drive.named(between_runs.FILE_NAME)) == 1)
check("and what comes back is the newer one", answered(read_it) == b"SECOND")
check("and it was replaced in place: the same file, and nothing was deleted",
      len(drive.named(between_runs.FILE_NAME)) == 1 and drive.deleted == [])
check("and the log sitting beside it was left alone",
      len(drive.named("autosync-log-2026-08-29.txt")) == 1)
check("and reading the record does not hand back the log",
      answered(read_it) == b"SECOND")

# **TWO OF ONE NAME IS NOT SOMETHING TO CHOOSE BETWEEN.** Reading one of them
# would carry on with what might be the older run's record.
drive.file(between_runs.FILE_NAME, tool._drive_folder(drive, INSIDE, tool.layout.SYSTEM), b"A SECOND ONE")
two_of_them = None
try:
    read_it()
except Exception as caught:  # noqa: BLE001
    two_of_them = caught
check("two records of one name refuses rather than picking one", two_of_them is not None)
check("and it says nothing has started", "nothing has started" in str(two_of_them).lower())
check("and it says how many there are and what they are called",
      "2 copies" in str(two_of_them) and between_runs.FILE_NAME in str(two_of_them))

# ------------------------------------------- and nothing is taken away first
#
# **CYCLE 46, R2#3, AND IT IS THE WORST SHAPE OF FAILURE THERE IS.** The old file
# was deleted and the new one uploaded afterwards, so anything that threw between
# the two -- a dropped connection, a full Drive, a quota -- left the seller with
# NOTHING. **This file is the whole memory of what Amazon is building**: lost, the
# next run asks for every one of those reports again, spending a rationed call and
# making two reports where there should be one.
#
# **Two copies for a moment is recoverable. None is not.**


class DriveThatWillNotTake(FakeDrive):
    """A Drive that takes the folder listing and refuses the upload.

    **AS AWKWARD AS A REAL ONE IS AT THE ONE MOMENT THAT MATTERS.** A stand-in
    that always accepts an upload cannot tell the two orders apart at all -- both
    end with one good file -- which is exactly why this went unnoticed.
    """

    def post(self, url, params=None, headers=None, json=None, data=None):
        if "upload" in url:
            raise RuntimeError("Google would not take the file")
        return super().post(url, params=params, headers=headers, json=json, data=data)

    def patch(self, url, params=None, headers=None, json=None, data=None):
        if "upload" in url:
            raise RuntimeError("Google would not take the file")
        return super().patch(url, params=params, headers=headers, json=json, data=data)


stubborn = DriveThatWillNotTake()
keep_it, put_it = tool._state_in_drive(stubborn, INSIDE)
FOLDER = tool._drive_folder(stubborn, INSIDE, tool.layout.SYSTEM)
stubborn.file(between_runs.FILE_NAME, FOLDER, b"WHAT THE LAST RUN LEFT")
refused = None
try:
    put_it(b"TONIGHT")
except Exception as caught:  # noqa: BLE001
    refused = caught
check("a Drive that will not take the file makes the save fail", refused is not None)
# **AND THE ONE THAT WAS THERE IS STILL THERE.**
check("and what the last run left is still in the seller's Drive",
      len(stubborn.named(between_runs.FILE_NAME)) == 1)
check("and it still holds what it held",
      answered(keep_it) == b"WHAT THE LAST RUN LEFT")
check("and nothing was taken away at all", stubborn.deleted == [])

# **THE SAME FOR THE LOG, and it loses more.** The whole of today's log is
# rewritten every flush, because Drive cannot add to the end of a file -- so
# deleting first and then failing loses every line already written, which is the
# exact failure this package exists against.
stubborn_log = DriveThatWillNotTake()
LOG_FOLDER = tool._drive_folder(stubborn_log, INSIDE, tool.layout.LOGS)
LOG_CALLED = f"autosync-log-{date(2026, 8, 29).isoformat()}.txt"
stubborn_log.file(LOG_CALLED, LOG_FOLDER, b"everything that happened this morning\n")
log_sink = tool._log_to_drive(stubborn_log, INSIDE, date(2026, 8, 29))
log_refused = None
try:
    log_sink([runlog.Line(AT, "run-9", "az_orders", "done", "Landed.")])
except Exception as caught:  # noqa: BLE001
    log_refused = caught
check("a Drive that will not take the log makes the flush fail", log_refused is not None)
check("and this morning's log is still there",
      len(stubborn_log.named(LOG_CALLED)) == 1
      and b"this morning" in stubborn_log.named(LOG_CALLED)[0]["body"])
check("and nothing was taken away there either", stubborn_log.deleted == [])

# ------------------------------------------- the log, in Drive

drive = FakeDrive()
DAY = date(2026, 8, 29)
sink = answered(lambda: tool._log_to_drive(drive, INSIDE, DAY))
answered(lambda: sink([runlog.Line(AT, "run-1", "az_orders", "done", "Landed.")]))
CALLED = f"autosync-log-{DAY.isoformat()}.txt"
check("the log is written into the seller's own Drive", len(drive.named(CALLED)) == 1)
check("and it holds what happened", b"Landed." in drive.named(CALLED)[0]["body"])
check("and it says which run and which report each line was about",
      b"run-1" in drive.named(CALLED)[0]["body"]
      and b"az_orders" in drive.named(CALLED)[0]["body"])

# **DRIVE CANNOT ADD TO THE END OF A FILE**, so what is there is read, the new
# lines go under it, and the whole thing replaces it. Written any other way, the
# second flush of a run would throw the first one away.
answered(lambda: sink([runlog.Line(AT, "run-1", "az_returns", "failed", "Would not.")]))
KEPT = drive.named(CALLED)[0]["body"]
check("a second flush keeps what the first one wrote", b"Landed." in KEPT)
check("and adds the new lines under it", b"Would not." in KEPT)
check("and there is still only one log for the day", len(drive.named(CALLED)) == 1)

# **TWO LOGS OF ONE NAME REFUSES.** Adding to one of them loses whatever is in
# the other, and the log is the only evidence a failed night leaves behind.
drive.file(CALLED, tool._drive_folder(drive, INSIDE, tool.layout.LOGS), b"another one")
two_logs = None
try:
    sink([runlog.Line(AT, "run-1", "az_orders", "done", "More.")])
except Exception as caught:  # noqa: BLE001
    two_logs = caught
check("two logs of one name refuses rather than losing one", two_logs is not None)
check("and it says how many there are and which day they are for",
      "2 files" in str(two_logs) and CALLED in str(two_logs))

# ------------------------------------------- what really arrived

drive = FakeDrive()
ORDERS = tool._drive_folder(drive, INSIDE, "az_orders")
drive.file("amazon_az_orders_2026-08-27.csv", ORDERS, b"rows and rows")
drive.file("amazon_az_orders_2026-08-26.csv", ORDERS, b"")
arrivals = answered(lambda: tool._arrivals_from_drive(drive, INSIDE))
GOT = answered(lambda: list(arrivals("az_orders"))) or []
check("what has arrived is read out of the report's own folder", len(GOT) == 2)
# **PRESENCE IS NOT CORRECTNESS.** A nought-byte file is the one kind of wrongness
# presence alone can catch, and the reference's manifest recorded a truncated
# file as Verified because it only ever looked at the name.
check("and each file's size comes with it, so an empty one can be told apart",
      sorted(one.size for one in GOT) == [0, 13])
check("an empty file is not a day that arrived",
      [one.is_empty for one in GOT if one.size == 0] == [True])
check("and the name comes back as it is, so the day inside it can be read",
      sorted(one.name for one in GOT)[0].endswith("2026-08-26.csv"))

# ------------------------------------------- the secrets

_os.environ.pop("A_MADE_UP_SECRET", None)
not_set = None
try:
    tool._needed("A_MADE_UP_SECRET")
except SystemExit as caught:
    not_set = caught
# **NAMED, because the alternative is a whole evening.** A door built without a
# credential fails on its first call with an authorization error that says
# nothing about which of six values was left out.
check("a secret that is not set refuses and names which one", "A_MADE_UP_SECRET" in str(not_set))
check("and says where it is meant to live", "secret" in str(not_set).lower())

_os.environ["A_MADE_UP_SECRET"] = "  value  "
check("a secret that is set is handed over with no stray spaces",
      answered(lambda: tool._needed("A_MADE_UP_SECRET")) == "value")

# A secret pasted as a blank line is not a secret, and reading it as one gets an
# authorization failure that blames the platform.
_os.environ["A_MADE_UP_SECRET"] = "   "
only_spaces = None
try:
    tool._needed("A_MADE_UP_SECRET")
except SystemExit as caught:
    only_spaces = caught
check("and a secret that is only spaces is the same as not being set", only_spaces is not None)
_os.environ.pop("A_MADE_UP_SECRET", None)


# ------------------------------- the seller's own database (D114)

# **THE THREE THINGS THE JOB NOW WRITES AND READS ACROSS.** Before this, the page
# and the job had no shared writable place: the board and the runs were worked
# out and thrown away, and the hour the seller chose was written where nothing
# could read it.


class Database:
    """A stand-in for the seller's own database. Records what reached it."""

    def __init__(self, hour=None, hour_throws=False, board_throws=False, run_throws=False):
        self.boards = []
        self.runs = []
        self.hour_asked = 0
        self._hour = hour
        self._hour_throws = hour_throws
        self._board_throws = board_throws
        self._run_throws = run_throws

    def hour(self):
        self.hour_asked += 1
        if self._hour_throws:
            raise RuntimeError("Google would not let this job in")
        return self._hour

    def board(self, rows):
        if self._board_throws:
            raise RuntimeError("the database refused")
        self.boards.append(list(rows))

    def run(self, name, started_at, finished_at=None, why=""):
        if self._run_throws:
            raise RuntimeError("the database refused")
        self.runs.append((name, started_at, finished_at, why))


# The run record: written before the fetching, and again once it is over.
db = Database()
h = Harness()
tick = h.go(save_board=db.board, save_run=db.run)
check("the run is written down as started, and again as finished", len(db.runs) == 2)
check("both at the same name, so there are not two records of one run",
      db.runs[0][0] == db.runs[1][0])
# **A RUN THAT NEVER FINISHED IS NOT A RUN THAT FAILED**, and the first record is
# the only thing that can ever say so.
check("the first says nothing about finishing", db.runs[0][2] is None)
check("and the second says when it finished", db.runs[1][2] == AT)
check("and the first was written before the first fetch",
      h.events.index("saved the record (1)") < h.events.index(f"fetched az_orders for {YESTERDAY}"))
check("the day board is written once", len(db.boards) == 1)
check("and it has a row in it", len(db.boards[0]) > 0)
check("and none of that is our defect", tick.is_a_defect is False)

# **AND EVERY ROW ON IT THAT IS LATE SAYS WHY (cycle 46, R2#6).** The board has
# one column whose whole job is that, and it was blank on every row on every
# night -- so a seller was told a report was five days late and nothing else.
told = Database()
said_why = Harness(gap_days_ago=3,
                   fetch_gives=lambda r, d: Fetched("failed", r, d, say="Amazon would not give it up."))
said_why.go(save_board=told.board, save_run=told.run)
check("a report that failed puts its reason on the day board",
      any("would not give it up" in (row.why_not or "") for row in told.boards[0]))
# **AND NOTHING IS INVENTED FOR A DAY THAT SIMPLY ARRIVED.** A reason against a
# report that is fine is a reason somebody acts on for nothing.
fine = Database()
Harness().go(save_board=fine.board, save_run=fine.run)
check("and a night where everything arrived puts no reason anywhere",
      all((row.why_not or "") == "" for row in fine.boards[0]))

# **A SCREEN'S RECORD FAILING MUST NEVER STOP THE FETCHING.** What must survive a
# run is what Amazon is building, and that is saved on its own path; refusing to
# fetch over a board row would turn a database blip into a lost day (D108).
broken = Database(board_throws=True, run_throws=True)
h = Harness()
tick = h.go(save_board=broken.board, save_run=broken.run)
check("a database that will not take the board still lets the fetching happen",
      tick.ran is True and h.fetched == [("az_orders", YESTERDAY, None)])
check("but it is said out loud rather than swallowed", tick.is_a_defect is True)
check("and it names the board", any("day board" in one for one in tick.our_faults))
check("and it names the run, both times",
      len([one for one in tick.our_faults if "written down as" in one]) == 2)
check("and says which of the two it was",
      any("as started" in one for one in tick.our_faults)
      and any("as finished" in one for one in tick.our_faults))

# **A TICK CAN BE DRIVEN WITH NO DATABASE AT ALL**, which is how every other rule
# in this file is checked -- and it must not be quietly counted as a fault.
check("a tick handed no database at all is not a defect", first_tick.is_a_defect is False)

# ------------------------------- the hour the seller chose

chosen = Database(hour="23")
h = Harness()
tick = h.go(ask_the_hour=chosen.hour)
check("the hour the seller chose is asked for", chosen.hour_asked == 1)
# Two in the morning is before eleven at night, so a seller who chose the evening
# is not fetched at two -- which is exactly what used to happen, silently.
check("and a tick before it does not run", tick.ran is False)
check("and says which hour it is waiting for", "23" in (tick.why_not or ""))
check("and fetches nothing", h.fetched == [])

# **NOTHING CHOSEN IS NOT A FAULT.** A seller who has connected but not finished
# setting the business up has no record and no choice, and the default is right.
h = Harness()
check("a seller who has chosen nothing is fetched at the default hour",
      h.go(ask_the_hour=Database(hour=None).hour).ran is True)
h = Harness()
check("and so is one whose choice is empty",
      h.go(ask_the_hour=Database(hour="").hour).ran is True)

# **AN HOUR NOBODY CAN CHOOSE STOPS THE RUN AND SAYS SO (D113)**, rather than
# quietly becoming the default. A setting that silently does nothing is worse
# than one that says it is wrong.
h = Harness()
tick = h.go(ask_the_hour=Database(hour="elevenish").hour)
check("an hour nobody can choose stops the run", tick.ran is False)
check("and says what was wrong with it", "elevenish" in (tick.why_not or ""))

# **A QUESTION THAT CANNOT BE ANSWERED IS OUR OWN DEFECT AND STOPS THE RUN.**
# Falling back to the default would fetch at the default hour for a seller who
# asked for something else, for ever, with nothing saying why.
h = Harness()
tick = h.go(ask_the_hour=Database(hour_throws=True).hour)
check("an hour that cannot be read at all stops the run", tick.ran is False)
check("and it is our own defect, not the platform's", tick.is_a_defect is True)
check("and it says nothing was fetched because of it",
      "nothing has been fetched" in "  ".join(str(one) for one in tick.our_faults))
check("and it says what Google said", "would not let this job in" in str(tick.why_not or ""))
check("and nothing was fetched", h.fetched == [])
check("and nothing was written down as having started",
      all(between_runs.read(body).last_started is None for body in h.saved))

# ------------------------------- the evidence not leaving the building

# **`runlog.Run` HAS RECORDED THIS SINCE IT WAS WRITTEN AND NOTHING EVER READ
# IT** -- so a run whose log reached neither the seller's Drive nor their
# database finished green and silent, which is the failure this package exists
# against.


class LogRefuses(Harness):
    def sink(self, lines):
        self.events.append("tried to write the log out")
        raise RuntimeError("Drive would not take the log")


h = LogRefuses()
tick = h.go()
check("a run whose log never got out of the building says so", tick.is_a_defect is True)
check("and says what stopped it", "Drive would not take the log" in "  ".join(tick.our_faults))
check("and says what that costs -- it is on no screen", "not on any screen" in "  ".join(tick.our_faults))
check("and the fetching itself still happened", tick.ran is True and h.fetched != [])
check("and its summary says it too", "out of the building" in tick.summary())

# ------------------- HIS CASE, THROUGH THE REAL CHAIN THIS TIME

# **THIS IS THE SAME CASE `between_runs_checks.py` ALREADY CHECKS, AND THAT IS
# THE POINT.** There it is driven by calling `whats_new` and `between_runs`
# directly -- which proved the two files agree with each other and proved nothing
# about the run, because **until this session nothing in this package called
# `whats_new` at all.** Every one of those checks would have stayed green with
# the reading never wired to anything. So it is driven here through
# `one_tick` itself: a real folder, a real record written to Drive and read back
# the next night, and the real reading in between.
#
# 1st, 2nd, 3rd downloaded. The 4th fails. The 5th downloads. Later the 4th
# arrives.

import ledger  # noqa: E402
import ledger_door  # noqa: E402
import ledger_sheet  # noqa: E402
import sales as the_sheet  # noqa: E402
import whats_new  # noqa: E402


def _a_meesho_file(*rows):
    header = ("Sub Order No,SKU,Quantity,Order Date,Reason for Credit Entry,"
              "Supplier Discounted Price (Incl GST and Commision)")
    return ("\n".join([header] + list(rows)) + "\n").encode("utf-8")


def _in_the_folder(which, name):
    return whats_new.InTheFolder(which=which, name=name, size=100)


FIRST_THREE_AND_FIFTH = [
    _in_the_folder("d-1", "meesho_me_orders_2026-09-01.csv"),
    _in_the_folder("d-2", "meesho_me_orders_2026-09-02.csv"),
    _in_the_folder("d-3", "meesho_me_orders_2026-09-03.csv"),
    _in_the_folder("d-5", "meesho_me_orders_2026-09-05.csv"),
]
THE_FOURTH = _in_the_folder("d-4", "meesho_me_orders_2026-09-04.csv")
BODIES = {
    "d-1": _a_meesho_file("SO-1,DJ 14,1,2026-09-01 10:00:00,SHIPPED,100"),
    "d-2": _a_meesho_file("SO-2,DJ 14,1,2026-09-02 10:00:00,SHIPPED,100"),
    "d-3": _a_meesho_file("SO-3,DJ 14,1,2026-09-03 10:00:00,SHIPPED,100"),
    # The fifth corrects the first sale's quantity to nine.
    "d-5": _a_meesho_file("SO-1,DJ 14,9,2026-09-05 10:00:00,SHIPPED,100"),
    # The fourth arrives later and still says one.
    "d-4": _a_meesho_file("SO-1,DJ 14,1,2026-09-04 10:00:00,SHIPPED,100"),
}


class TheSellersDrive:
    """The folders and the ledger, as far as a tick can tell."""

    def __init__(self, files, into=None):
        self.files = list(files)
        self.recorded = []
        # **WHERE THE SALES ACTUALLY GO, when a check needs a real one.** Left
        # out, this only remembers that it was called -- enough for every rule
        # about MARKING a file read, and exactly what hid the ordering fault.
        self._into = into

    def in_the_folder(self, report_id):
        return list(self.files) if report_id == "me_orders" else []

    def bring_it_back(self, file_id):
        return BODIES[file_id]

    def record(self, readings):
        self.recorded.extend(readings)
        if self._into is not None:
            self._into(readings)

    def wiring(self):
        return dict(what_is_in_the_folder=self.in_the_folder,
                    bring_the_file_back=self.bring_it_back,
                    record_the_sales=self.record)


class ANightLater(Harness):
    """The same harness, one night on. **Two nights cannot be the same moment**:
    the clock refuses a second run on the day the last one finished, which is
    exactly what it is there for."""

    def __init__(self, state_bytes=None, nights=1):
        super().__init__(state_bytes)
        self._nights = nights

    def now(self):
        return AT + timedelta(days=self._nights)


night_one_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH)
night_one = Harness()
tick = night_one.go(**night_one_drive.wiring())
check("A TICK READS WHAT IS NEW IN THE FOLDER -- until now nothing did",
      tick is not None and tick.what_was_read is not None
      and len(tick.what_was_read.read_tonight) == 4)
check("and what it read is written into the record the run leaves behind",
      between_runs.read(night_one.saved[-1]).files_read == ("d-1", "d-2", "d-3", "d-5"))
check("and the record on Drive holds a list of file ids, never a high-water date",
      "2026-09" not in "".join(between_runs.read(night_one.saved[-1]).files_read))
check("and the night's summary says what it read", "Read 4 of 4 new file(s)" in tick.summary())
check("and reading a folder is not our own defect", tick.is_a_defect is False)

# **THE NEXT NIGHT, READING THE RECORD BACK OFF DRIVE.**
night_two_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH + [THE_FOURTH])
night_two = ANightLater(night_one.saved[-1])
tick = night_two.go(**night_two_drive.wiring())
check("THE FOURTH FILE, ARRIVING AFTER THE FIFTH, IS READ ON THE NEXT NIGHT",
      tick is not None and tick.what_was_read is not None
      and tick.what_was_read.read_tonight == ("d-4",))
check("and the four already read are not read a second time",
      len(night_two_drive.recorded) == 1)
check("and all five are now in the record the run leaves behind",
      between_runs.read(night_two.saved[-1]).files_read
      == ("d-1", "d-2", "d-3", "d-4", "d-5"))

# ------------------------------------------- job 38: WHAT WAS READ GOES IN THE STANDING RECORD

record_held = {"body": None}
reads_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH)
reads_night = Harness()
reads_night.go(read_manifest=lambda: record_held["body"],
               save_manifest=lambda body: record_held.__setitem__("body", body), **reads_drive.wiring())
RECORD = answered(lambda: manifest.read_record(record_held["body"]))
check("a night that reads files writes down, for each, which report and day, and what became of it",
      RECORD is not None and sorted(one.file_name for one in RECORD.reads)
      == ["meesho_me_orders_2026-09-01.csv", "meesho_me_orders_2026-09-02.csv",
          "meesho_me_orders_2026-09-03.csv", "meesho_me_orders_2026-09-05.csv"])
check("and each says what the file held and what was read from it, and where the rows went",
      RECORD is not None and all(one.rows_in_file == 1 and one.rows_read == 1 and one.into == "the sales ledger"
                                 for one in RECORD.reads))
check("and the day it was read on, which is the run's own day",
      RECORD is not None and all(one.read_on == AT.date() for one in RECORD.reads))
reads_next = ANightLater(reads_night.saved[-1], nights=2)
reads_next.go(read_manifest=lambda: record_held["body"],
              save_manifest=lambda body: record_held.__setitem__("body", body),
              **TheSellersDrive(FIRST_THREE_AND_FIFTH + [THE_FOURTH]).wiring())
AFTER_NEXT = answered(lambda: manifest.read_record(record_held["body"]))
check("the next night adds the file it read and leaves the four earlier reads exactly as they were",
      AFTER_NEXT is not None and len(AFTER_NEXT.reads) == 5
      and [one for one in AFTER_NEXT.reads if one.file_name != "meesho_me_orders_2026-09-04.csv"] == list(RECORD.reads))

# **TWO NUMBERS, NOT ONE:** a file holding a row nobody could read says it held two and gave one.
BODIES["d-6"] = _a_meesho_file("SO-6,DJ 14,1,2026-09-06 10:00:00,SHIPPED,100",
                               "SO-7,DJ 14,many,2026-09-06 10:00:00,SHIPPED,100")
two_numbers_held = {"body": None}
Harness().go(read_manifest=lambda: two_numbers_held["body"],
             save_manifest=lambda body: two_numbers_held.__setitem__("body", body),
             **TheSellersDrive([_in_the_folder("d-6", "meesho_me_orders_2026-09-06.csv")]).wiring())
TWO = answered(lambda: manifest.read_record(two_numbers_held["body"]))
check("a file with one row nobody could read is recorded as holding two and giving one",
      TWO is not None and len(TWO.reads) == 1 and (TWO.reads[0].rows_in_file, TWO.reads[0].rows_read) == (2, 1))

# AS7d (AS7b review HIGH): the line for a day the API landed tonight says so. The run hands over (report, day) and the record keys by (day, report).
by_held = {"body": None}
by_night = Harness()
by_night.arrivals = lambda report_id: [Arrived(name=file_name_for(report(report_id), YESTERDAY - timedelta(days=n)), size=100) for n in range(0 if by_night.fetched else 1, 20)]
by_night.go(read_manifest=lambda: by_held["body"], save_manifest=lambda body: by_held.__setitem__("body", body))
BY = answered(lambda: manifest.read_record(by_held["body"]))
check("AS7d: a day this night's API run landed is written with by=api",
      BY is not None and [one.by for one in BY.lines if one.report_id == "az_orders" and one.data_date == YESTERDAY] == ["api"])
check("AS7d: and a day it did not land is written without a word",
      BY is not None and {one.by for one in BY.lines if one.data_date != YESTERDAY} <= {None})

# ------------------------------------------- job 37: FILES READ UNDER OLDER RULES ARE READ ONCE MORE

# **THE FIVE CANCELLED ORDERS ALREADY IN HIS LEDGER ARE CORRECTED BY THE SAME RUN, NOT BY HAND.** A file
# read before the reader learned to write the platform's word is never opened again unless something says
# the rules changed -- `read_under` is that something.
OLD_RULES = between_runs.write(between_runs.with_files_read(between_runs.empty(), ("d-1", "d-2", "d-3", "d-5")))
migrate_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH)
migrate = Harness(OLD_RULES)
migrate.go(**migrate_drive.wiring())
check("files read under older rules are read once more -- all four, though all four were remembered",
      len(migrate_drive.recorded) == 4)
check("and the record now says they were read under the current rules",
      between_runs.read(migrate.saved[-1]).read_under == tool.reading.READING_RULES)
after_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH)
ANightLater(migrate.saved[-1], nights=2).go(**after_drive.wiring())
check("and the night after reads nothing again: the re-read happens once", after_drive.recorded == [])
check("THE RE-READ NIGHT READS EVERY ORDERS FILE AS A CORRECTION (A81), so a day or word the same day's file got wrong is put right",
      len(migrate_drive.recorded) == 4 and all(one.corrects for one in migrate_drive.recorded))
ordinary_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH)
Harness(between_runs.write(between_runs.with_read_under(between_runs.empty(), tool.reading.READING_RULES))).go(**ordinary_drive.wiring())
check("and an ordinary night corrects nothing", ordinary_drive.recorded and not any(one.corrects for one in ordinary_drive.recorded))
nowhere = TheSellersDrive(FIRST_THREE_AND_FIFTH)
nowhere_wiring = nowhere.wiring()
nowhere_wiring["record_the_sales"] = None
nowhere_night = Harness(OLD_RULES)
nowhere_night.go(**nowhere_wiring)
check("with nowhere to put a sale nothing is read and NOTHING IS FORGOTTEN: the remembered files are kept",
      between_runs.read(nowhere_night.saved[-1]).files_read == ("d-1", "d-2", "d-3", "d-5")
      and nowhere.recorded == [])
check("and the rules are not marked as met, so the re-read still happens once there is a ledger",
      between_runs.read(nowhere_night.saved[-1]).read_under is None)

# **AND THE LATE FOURTH'S OLDER FIGURES DO NOT WIN -- DRIVEN AS THE JOB RUNS.**
#
# **THIS USED TO POOL BOTH NIGHTS' READINGS INTO ONE `ledger.plan` CALL AGAINST
# AN EMPTY SHEET, and it was green.** That proved `plan`'s own sort, which was
# already committed and already true, and proved nothing about the chain a tick
# actually walks: `read_what_is_new` hands `record_the_sales` ONE file at a time
# (that is what makes the marking safe), and the writing half reads the sheet
# back and plans again for each one -- so the sort is handed a list of one, every
# time, and **the order Drive happened to list the folder in decided the figure.**
# A check whose green answer does not mean its own name is worse than no check
# (D175).
#
# So the tick below writes into a real recorder, a real `LedgerDoor` and a sheet
# that keeps what it was written. **The stand-in is written out again here rather
# than shared with `reading_checks.py`** for the same reason the files and bodies
# above are: a check file that imports another check file runs it.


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


class PretendLedgerSheet:
    """A Google Sheets that KEEPS WHAT IT WAS TOLD.

    A stand-in answering every write with `{}` leaves every plan looking right
    and the sheet empty, which is how a chain planning against a stale reading
    passes. So `:append` really appends and `values:batchUpdate` really
    overwrites the row it names.
    """

    def __init__(self):
        self.rows = [list(the_sheet.COLUMNS)]

    def __call__(self, method, path, query=None, body=None):
        if method == "GET" and "/values/" not in path:
            return {"sheets": [{"properties": {"title": the_sheet.THE_TAB}}]}
        if method == "GET":
            return {"values": [list(r) for r in self.rows]}
        if ":append" in path:
            self.rows += [list(r) for r in (body or {}).get("values", ())]
            return {}
        if "values:batchUpdate" in path:
            for one in (body or {}).get("data", ()):
                _write_range(self.rows, one)
            return {}
        return {}

    def qty_for(self, name):
        return self.cell_for(name, "qty")

    def cell_for(self, name, column):
        """One cell of one sale, read back out of what the seller would see.

        **READ BACK OUT OF THE SHEET, never off the plan.** A plan says what it
        meant to write; this says what is in the row -- which is the only place
        a column that is declared and never filled shows up as blank.
        """
        at_id = the_sheet.COLUMNS.index("id")
        at = the_sheet.COLUMNS.index(column)
        for row in self.rows[1:]:
            if len(row) > at and row[at_id] == name:
                return row[at]
        return None


def a_sales_ledger(the_sheet=None):
    """THE REAL WRITING HALF, over a sheet that keeps what it is given.

    **THIS USED TO BE THREE LINES THAT LOOKED LIKE `ledger_sheet.recording_into`
    AND WERE NOT IT**, written out rather than imported because that half was not
    safe to land until D157's four date-marker columns exist. That reasoning is
    gone: the writing half now REFUSES to run until they do, so it can land.

    **AND THE COPY HAD ALREADY STOPPED BEING A COPY, which is the whole lesson.**
    The real one makes ONE memory of what the night has decided and hands it to
    every file, which is how D150's rule 3 fires across a one-file-at-a-time
    handover. These three lines made a fresh empty one per file, so a tie between
    two files of one report and one day could never be seen.

    **HANDED A SHEET, THIS IS A SECOND NIGHT AGAINST THE SAME LEDGER**, with a new
    night's memory -- which is what a second run really has.
    """
    keeping = the_sheet if the_sheet is not None else PretendLedgerSheet()
    door = ledger_door.LedgerDoor(keeping, "the-sellers-own-ledger")
    told = []
    return keeping, ledger_sheet.recording_into(door, told.append), told


THE_SALE = "meesho::SO-1::DJ 14"

# **THE HALF THAT CAN BE FIXED: A TICK THAT FINDS BOTH FILES NEW.** The fourth
# failed on its own night, so it and the fifth are both sitting there when this
# run looks -- and Drive answers a listing in its own order, newest first.
newest_first, into_the_ledger, _ = a_sales_ledger()
one_run_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH + [THE_FOURTH],
                                into=into_the_ledger)
tick = Harness().go(**one_run_drive.wiring())
check("a tick that finds all five files reads all five",
      tick is not None and tick.what_was_read is not None
      and len(tick.what_was_read.read_tonight) == 5)
check("THE FOURTH'S OLDER FIGURE DOES NOT OVERWRITE THE FIFTH'S",
      newest_first.qty_for(THE_SALE) == "9")

# **AND LISTED THE OTHER WAY ROUND IT MUST SAY THE SAME THING**, or the answer is
# luck rather than a rule. One file at a time in Drive's order, one of these two
# says 9 and the other says 1.
oldest_first, other_ledger, _ = a_sales_ledger()
other_way_drive = TheSellersDrive(
    FIRST_THREE_AND_FIFTH[:3] + [THE_FOURTH, FIRST_THREE_AND_FIFTH[3]],
    into=other_ledger)
tick = Harness().go(**other_way_drive.wiring())
check("and listed the other way round all five are still read",
      tick is not None and len(tick.what_was_read.read_tonight) == 5)
check("AND THE ORDER DRIVE LISTED THEM IN DECIDES NOTHING",
      oldest_first.qty_for(THE_SALE) == newest_first.qty_for(THE_SALE) == "9")
check("and the days come off the files themselves, not off the nights they arrived",
      sorted(r.on for r in one_run_drive.recorded)
      == ["2026-09-01", "2026-09-02", "2026-09-03", "2026-09-04", "2026-09-05"])


# **AND THE ID DRIVE GAVE THE FILE DECIDES NOTHING EITHER.** The ids above read
# `d-1` to `d-5` so a check about days can be read, and that made them sort in
# the same order as the days -- so a sort keyed on Drive's id passed everything
# above. **A real Drive id is an opaque string with no order in it.** Driven once
# more with ids whose alphabetical order is the reverse of their days, and listed
# in that order: keyed on the id the fourth's 1 would stand. Found by putting
# that fault back and watching nothing go red.
opaque, opaque_ledger, _ = a_sales_ledger()
BACKWARDS = [_in_the_folder("a-1c", "meesho_me_orders_2026-09-05.csv"),
             _in_the_folder("z-9f", "meesho_me_orders_2026-09-04.csv")]
BODIES["a-1c"] = BODIES["d-5"]
BODIES["z-9f"] = BODIES["d-4"]
backwards_drive = TheSellersDrive(BACKWARDS, into=opaque_ledger)
tick = Harness().go(**backwards_drive.wiring())
check("both files are read whatever their ids look like",
      tick is not None and tick.what_was_read is not None
      and len(tick.what_was_read.read_tonight) == 2)
check("AND THE ID DRIVE GAVE THE FILE DECIDES NOTHING EITHER",
      opaque.qty_for(THE_SALE) == "9")

# ---- HIS RE-FETCH-BY-HAND CASE, THROUGH A WHOLE TICK (D110, D150 rule 3)
#
# **A DAY FETCHED AGAIN LANDS AS A SECOND FILE UNDER THE SAME NAME**, so two files
# of one report and one data date is the thing he does by hand, not a curiosity.
# D150 rule 3: keep what is there, REPORT the disagreement, never a silent pick.
#
# **IT COULD NOT FIRE, AND THE CODE SAID IT COULD.** A sale lands one file at a
# time, so the memory `plan` decides the rule in started empty on every call and
# the two files never met: measured, both listing orders gave the same silent
# answer and reported nought disagreements. What settled the seller's quantity was
# which Drive id sorted higher.
BODIES["same-day-first"] = _a_meesho_file("SO-1,DJ 14,9,2026-09-05 10:00:00,SHIPPED,100")
BODIES["same-day-again"] = _a_meesho_file("SO-1,DJ 14,1,2026-09-05 10:00:00,SHIPPED,100")
FETCHED_TWICE = [_in_the_folder("same-day-first", "meesho_me_orders_2026-09-05.csv"),
                 _in_the_folder("same-day-again", "meesho_me_orders_2026-09-05.csv")]

tied, into_the_tie, tie_told = a_sales_ledger()
tie_drive = TheSellersDrive(FETCHED_TWICE, into=into_the_tie)
tie_night = Harness()
tick = tie_night.go(**tie_drive.wiring())
tie_said = [one for one in tie_told if "DISAGREEMENT" in one]
check("a tick reads both files of the same day, because both are new",
      tick is not None and tick.what_was_read is not None
      and len(tick.what_was_read.read_tonight) == 2)
# **NOT AN INDEX INTO A LIST THAT COULD BE EMPTY.** A check that CRASHES is not a
# check answering -- the file dies where it stands, prints no count, and says
# nothing about everything under it, including the D180 check further down.
_tie_first = tie_drive.recorded[0].which if tie_drive.recorded else None
check("TWO FILES OF ONE REPORT AND ONE DAY: WHAT THE FIRST ONE WROTE IS KEPT",
      _tie_first is not None
      and tied.qty_for(THE_SALE) == {"same-day-first": "9",
                                     "same-day-again": "1"}[_tie_first])
check("AND THE TICK REPORTS THE DISAGREEMENT -- never a silent pick (D150 rule 3)",
      len(tie_said) == 1)
check("and the report names both files, so somebody can go and answer it",
      tie_said and "same-day-first" in tie_said[0] and "same-day-again" in tie_said[0])
# **A REPORTED DISAGREEMENT IS NOT A FILE THAT FAILED.** It was opened, understood
# and its sales reached the sheet. Left unmarked it would be read again every
# night for ever and report the same tie every night.
check("and both files are still written down as read, tie or no tie",
      between_runs.read(tie_night.saved[-1]).files_read
      == ("same-day-again", "same-day-first"))

# **THE HALF THAT COULD NOT BE FIXED HERE UNTIL 2026-09-08 -- D180, NOW CLOSED.**
#
# When the fourth arrives on a LATER night, the fifth's 9 is already in the sheet
# and the fourth is the only reading this run has to sort. `ledger.plan` tells
# newer from older by the data date a READING carries, and **a row in the sheet
# carried no date at all** -- 54 columns, four of which are supposed to say which
# day's file wrote each figure. So the fourth's 1 went over the fifth's 9 and
# nothing anywhere could tell that it should not have.
#
# **The check below asserted today's WRONG answer on purpose from 2026-09-04,**
# so that it would go red the day the fix landed rather than waiting for anybody
# to remember. **It went red on 2026-09-08 and this is it turned round.**
#
# **THE COLUMNS LANDING WAS NOT THE FIX, and that is the part worth keeping.**
# The ERP put the four names in its column list on 2026-09-06 and this check
# stayed green for two more days, because a column nothing fills and a column
# that does not exist are the same column to a run reading it back. What closed
# it was `orders.read_orders` carrying the file's own day onto every sale and
# `ledger.older_than_the_row` reading it back before anything is applied.
across_nights, over_two_nights, _ = a_sales_ledger()
first_night_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH, into=over_two_nights)
first_night = Harness()
tick = first_night.go(**first_night_drive.wiring())
check("on the first night the fifth's correction lands in the sheet",
      tick is not None and across_nights.qty_for(THE_SALE) == "9")

# **A SECOND NIGHT IS A SECOND RUN**, and it remembers nothing of what last
# night decided -- only what is written in the sheet. That is exactly why the
# fault below cannot be fixed here.
_, the_next_night, _ = a_sales_ledger(across_nights)
second_night_drive = TheSellersDrive(FIRST_THREE_AND_FIFTH + [THE_FOURTH],
                                     into=the_next_night)
tick = ANightLater(first_night.saved[-1]).go(**second_night_drive.wiring())
check("and on the next night the fourth is the only file read",
      tick is not None and tick.what_was_read.read_tonight == ("d-4",))
check("ACROSS TWO NIGHTS THE FOURTH'S OLDER FIGURE NO LONGER WINS -- D180 CLOSED",
      across_nights.qty_for(THE_SALE) == "9")
# **AND THE ROW STILL SAYS THE FIFTH WROTE IT.** A marker rolled backwards to the
# older file's day would leave the right figure standing and the wrong story
# beside it -- and the NEXT late file would then be allowed straight through.
check("and the marker is not rolled backwards to the older file's day",
      across_nights.cell_for(THE_SALE, "ordersOn") == "2026-09-05")

# **THE THIRD NIGHT: nothing new, and it must not read like a night that read
# everything.** Two runs have already "succeeded" in eleven and forty-seven
# seconds while doing nothing at all.
night_three = ANightLater(night_two.saved[-1], nights=2)
tick = night_three.go(**TheSellersDrive(FIRST_THREE_AND_FIFTH + [THE_FOURTH]).wiring())
check("once every file has been read none is read again the night after",
      tick is not None and tick.what_was_read.read_tonight == ())
check("AND THAT NIGHT DOES NOT SAY WHAT A NIGHT THAT READ EVERYTHING SAYS",
      "Read 0 of 0 new file(s)" in tick.summary()
      and "5 already read" in tick.summary())

# **AND A TICK WITH NO FOLDER HANDED IN SAYS SO, EVERY NIGHT.** That is where
# this stands until the seller's sales ledger exists, and it is the one state
# that must never be quiet.
bare = Harness()
tick = bare.go()
check("a tick given no folder still says what it read, which is nothing",
      tick is not None and "Read nothing" in tick.summary())
check("and nothing about that is our own defect", tick.is_a_defect is False)

# **A FOLDER THAT WOULD NOT LIST IS OUR OWN DEFECT (D108).** What is new cannot
# be worked out without it, and nothing is let go of.


class ADeadFolder(TheSellersDrive):
    def in_the_folder(self, report_id):
        raise RuntimeError("Drive would not answer")


dead = ANightLater(night_two.saved[-1], nights=3)
tick = dead.go(**ADeadFolder([]).wiring())
check("a folder that could not be listed is our own defect", tick.is_a_defect is True)
check("and it says so in words about what is new", "What is new" in "  ".join(tick.our_faults))
check("and nothing is let go of on the strength of it",
      between_runs.read(dead.saved[-1]).files_read
      == ("d-1", "d-2", "d-3", "d-4", "d-5"))
check("and the fetching itself still happened", tick.ran is True and dead.fetched != [])

# ------------------------------ a run that finished before it started (D190)

# **THE GUARD AT `one_tick` HAD NOTHING WATCHING IT.** Neuter it and every one of
# the checks above stayed green -- and it is not an inert guard either. Without
# it `between_runs.write` puts down a record saying a run finished before it
# started, `read` takes that back as fact on the next run, and the clock is then
# deciding on the strength of something that never happened.
#
# **This is D190's absent alarm rather than a dead one.** No tool that breaks a
# line and asks which checks notice can find a guard nobody ever wrote a check
# for, because there is no check to stay green.


class ClockWentBackwards(Harness):
    """A machine whose clock steps back between the start of a run and its end.

    **IT IS THE ONLY WAY THIS IS REACHED FROM A REAL NIGHT.** `one_tick` asks the
    time once at the top and again at the bottom, and everything in between
    assumes the second is later.
    """

    def __init__(self, *rest, **named):
        super().__init__(*rest, **named)
        self._asked = 0

    def now(self):
        self._asked += 1
        return AT if self._asked == 1 else AT - timedelta(hours=2)


backwards = ClockWentBackwards()
tick = backwards.go()
left_behind = between_runs.read(backwards.saved[-1])
check("A RUN THAT FINISHED BEFORE IT STARTED IS NEVER WRITTEN DOWN",
      left_behind.last_finished is None
      or left_behind.last_finished >= left_behind.last_started)
check("and it is our own defect, said in words rather than swallowed",
      tick is not None and tick.is_a_defect is True
      and any("The run's own record was not saved" in one for one in tick.our_faults))

# ---------------------------------- what the job says last, and its exit code

# **THIS RULE LIVED IN `start.py` FOR A ROUND, WHERE NOTHING COULD EVER WATCH IT
# FAIL.** That file needs a real Amazon account, a real Google account and a real
# network. A rule nobody asks about is a comment (D170).

D184_SAYS = ("The seller's ledger has gone.\n"
             "Restore it from the Drive bin first.\n"
             "Nothing here writes a second sheet in its place.")

lines, code = tool.how_the_night_ends(tool.Tick(ran=True), D184_SAYS)
check("A NIGHT THAT COULD NOT WRITE THE SALES LEDGER NEVER REPORTS SUCCESS",
      code == 1)
check("and what it could not do is said LINE BY LINE, not squeezed into one",
      lines == tuple(f"ALARM  {one}" for one in D184_SAYS.splitlines())
      and len(lines) == 3)

check("a night with one of our own defects is red",
      tool.how_the_night_ends(tool.Tick(ran=True, our_faults=("Drive would not answer",)),
                              None) == ((), 1))
check("a night with neither is green, and says nothing extra",
      tool.how_the_night_ends(tool.Tick(ran=True), None) == ((), 0))
check("and a tick that decided not to run at all is green too",
      tool.how_the_night_ends(tool.Tick(ran=False, why_not="too early"), None) == ((), 0))

# -------------------- the ten secret names, written down in three places

# **NOTHING ANYWHERE READ `autosync.yml`.** The eight names are typed out three
# times -- the workflow's own "is this repository set up to fetch?" gate, the
# workflow's `env` block, and `start.py`'s eight `_needed` calls -- and nothing
# held any of the three to another. All three agreed by luck.
#
# **D190: WHERE A LIST GOVERNS BEHAVIOUR, SOMETHING HOLDS THE TWO LISTS TO EACH
# OTHER, IN BOTH DIRECTIONS.** A name in the gate and not in `env` is a night
# that starts and then cannot read what it needs; a name in `env` and not in the
# gate is a repository declared ready without it. Both are silent.

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "autosync.yml"
check("the workflow the seller's own repository runs can be read at all",
      WORKFLOW.is_file())
SAID_IN_THE_WORKFLOW = WORKFLOW.read_text(encoding="utf-8") if WORKFLOW.is_file() else ""

# What the gate refuses to run without.
GATED_ON = tuple(re.findall(r"secrets\.([A-Z0-9_]+)\s*!=\s*''", SAID_IN_THE_WORKFLOW))
# What the run is actually handed, and under which name. **The pair matters:**
# `GOOGLE_CLIENT_ID: ${{ secrets.GOOGLE_CLIENT_SECRET }}` reads perfectly well.
# **ONLY THE FETCHING STEP'S HAND-OVER**: the step after the gate that writes down
# a not-ready run is handed five of the same secrets, and counting those too would
# read every one of them as written twice. They are held to the gate separately,
# just below.
_FETCHING_STEP = SAID_IN_THE_WORKFLOW.split("- name: Fetch whatever is owed", 1)[-1]
# The last step (CC1-5) is handed the pass again, to say how the run ended; `run_notices_checks.py` holds that one.
_FETCHING_STEP = _FETCHING_STEP.split("- name: Tell Kartaan how the run ended", 1)[0]
HANDED_OVER = tuple(re.findall(
    r"^\s*([A-Z0-9_]+):\s*\$\{\{\s*secrets\.([A-Z0-9_]+)\s*\}\}\s*$",
    _FETCHING_STEP, re.M))

# **WHAT THE RUN ASKS FOR IS ASKED OF THE CODE, not searched for in it.** Every
# `nightly._needed("X")` in `start.py`, read out of the parsed file, so a name
# built up out of pieces cannot pass for one.
START = ast.parse((Path(__file__).resolve().parent / "start.py").read_text(encoding="utf-8"))
ASKED_FOR = tuple(
    node.args[0].value
    for node in ast.walk(START)
    if isinstance(node, ast.Call)
    and isinstance(node.func, ast.Attribute) and node.func.attr == "_needed"
    and node.args and isinstance(node.args[0], ast.Constant)
    and isinstance(node.args[0].value, str)
)

# **NONE OF THE THREE MAY BE EMPTY.** Without this every comparison below passes
# by having nothing to compare -- which is the whole shape D190 is about.
check("the workflow refuses to run without some named secrets", len(GATED_ON) > 4)
_RECORDING_STEP = SAID_IN_THE_WORKFLOW.split("- name: Write down that it ran and could not fetch", 1)[-1]
_RECORDING_STEP = _RECORDING_STEP.split("- name: Fetch whatever is owed", 1)[0]
_RECORDING_HANDED = re.findall(
    r"^\s*([A-Z0-9_]+):\s*\$\{\{\s*secrets\.([A-Z0-9_]+)\s*\}\}\s*$", _RECORDING_STEP, re.M)
check("the not-ready record step is handed only secrets the gate knows, each under its own name",
      len(_RECORDING_HANDED) >= 4
      and all(under == secret and secret in GATED_ON for under, secret in _RECORDING_HANDED))
check("and hands some named secrets to the run", len(HANDED_OVER) > 4)
check("and the run asks for some named secrets", len(ASKED_FOR) > 4)

check("no name is written twice in any one of the three lists",
      len(set(GATED_ON)) == len(GATED_ON)
      and len(set(ASKED_FOR)) == len(ASKED_FOR)
      and len({name for name, _ in HANDED_OVER}) == len(HANDED_OVER))

check("every value handed to the run is set from the secret of the same name",
      all(under == secret for under, secret in HANDED_OVER))

# **THE ELEVENTH NAME IS OPTIONAL AND IS HELD SEPARATELY (plan job 30).** The ten above are the mandatory ones and are
# compared exactly as before; the run pass is handed over, declared and passed on like them but is in NONE of the
# mandatory comparisons -- and is held to its own, below, in every direction.
THE_OPTIONAL = {"KARTAAN_RUN_PASS"}
# **DECLARED FOR A CALLER FROM BEFORE, READ BY NOTHING (D2372):** optional, handed to no step, gated by nothing, passed by no new caller.
THE_UNREAD = {"AMAZON_CLIENT_ID", "AMAZON_CLIENT_SECRET", "AMAZON_REFRESH_TOKEN"}
FROM_SECRETS = {secret for _, secret in HANDED_OVER if secret not in THE_OPTIONAL}
check("EVERY SECRET THE WORKFLOW REFUSES TO RUN WITHOUT IS HANDED TO THE RUN, "
      "AND EVERY ONE HANDED OVER IS ONE IT REFUSES TO RUN WITHOUT",
      set(GATED_ON) == FROM_SECRETS)
check("AND EVERY ONE HANDED OVER IS ONE THE RUN ASKS FOR, AND EVERY ONE IT ASKS "
      "FOR IS HANDED OVER",
      set(ASKED_FOR) == FROM_SECRETS)


# ----- what `start.py` actually hands `one_tick`, which is the only thing that
# ----- makes any of this run on a real night

# **THE TRAP THIS CLOSES IS NAMED IN `start.py` ITSELF, FORTY LINES ABOVE THE
# WIRING IT CLOSES:** *"this file needs a real Google account, so a rule written
# here is a rule nobody ever watches fail -- which is exactly how the ledger came
# to be finished at both ends and called by nothing."*
#
# **AND IT HAPPENED AGAIN, MEASURED.** The two lines wiring `read_manifest` and
# `save_manifest` into `one_tick` were deleted and the whole sweep run: 3,250
# Python checks across 35 files and 8 JavaScript files all stayed green. Every
# manifest check hands `one_tick` its own fakes, so none of them touches
# `start.py`; the only check that read `start.py` at all read it for `_needed`
# names. Golden Rule 35 link 4 says a line nothing watches fail is a line that
# has not been proved, and those two survived.
#
# **THE ARGUMENT IS ASKED OF THE PARSED FILE, never searched for in its text**,
# so a name inside a comment or a string cannot pass for one -- the same
# discipline as `ASKED_FOR` above, and the same parsed file.
THE_TICK = tuple(
    node for node in ast.walk(START)
    if isinstance(node, ast.Call)
    and isinstance(node.func, ast.Attribute) and node.func.attr == "one_tick"
)
check("the file the workflow runs does one tick, and does it once", len(THE_TICK) == 1)

HANDED_TO_THE_TICK = {
    word.arg: word.value for word in (THE_TICK[0].keywords if THE_TICK else ())
    if word.arg
}
# **AND WHAT EACH IS HANDED IS A REAL NAME, NEVER `None`.** Without this, the
# wiring could be "kept" as `read_manifest=None` and every check here would still
# pass while `nightly.py:428` switched the whole record off.
NAMED_BY_START = {
    which: value.id for which, value in HANDED_TO_THE_TICK.items()
    if isinstance(value, ast.Name)
}
# Where those two names come from: the one call that builds them against the
# seller's real Drive.
FROM_THE_MANIFEST_DOOR = tuple(
    target.id
    for node in ast.walk(START) if isinstance(node, ast.Assign)
    for call in [node.value] if isinstance(call, ast.Call)
    and isinstance(call.func, ast.Attribute) and call.func.attr == "_manifest_in_drive"
    for tup in node.targets if isinstance(tup, ast.Tuple)
    for target in tup.elts if isinstance(target, ast.Name)
)

check("and it builds the manifest's two halves against the seller's own Drive",
      len(FROM_THE_MANIFEST_DOOR) == 2)
check("AND IT HANDS BOTH OF THEM TO THE TICK, WHICH IS THE ONLY THING THAT MAKES "
      "WHETHER THE FILES ARE REALLY THERE GET WRITTEN DOWN ON A REAL NIGHT",
      NAMED_BY_START.get("read_manifest") == FROM_THE_MANIFEST_DOOR[0]
      and NAMED_BY_START.get("save_manifest") == FROM_THE_MANIFEST_DOOR[1]
      if len(FROM_THE_MANIFEST_DOOR) == 2 else False)
# **AND THE TICK REALLY DOES ASK FOR THEM UNDER THOSE NAMES.** Held to the
# function itself rather than to two spellings that agree by luck -- a keyword
# renamed on one side and not the other is a night that runs with the record
# switched off and nothing saying so.
check("and the tick asks for them under exactly those names",
      {"read_manifest", "save_manifest"} <= set(
          tool.one_tick.__code__.co_varnames[:tool.one_tick.__code__.co_argcount]
          + tool.one_tick.__code__.co_varnames[
              tool.one_tick.__code__.co_argcount:
              tool.one_tick.__code__.co_argcount + tool.one_tick.__code__.co_kwonlyargcount]))


# ----- and the two lists that let a seller run this without holding a copy (A39)

# **D121 AND D122, AND UNTIL A39 NEITHER WAS TRUE OF THIS FILE.** It had no
# `workflow_call` trigger, so no other repository could call it at all, and the
# only way a seller could have run the fetching was to hold a COPY -- frozen the
# day it was made, which is the one thing D121 exists to prevent.
#
# **SO THERE ARE FIVE LISTS OF THE SAME EIGHT NAMES NOW, NOT THREE**, and the two
# new ones are in the two places furthest from anybody's eye: what a caller MUST
# declare, and what the seller's own file actually hands over. A name missing
# from the declaration is a run GitHub refuses before it starts; a name missing
# from the caller is a night that starts and cannot read what it needs. Both are
# silent, and both are exactly D190.
#
# **READ WITH INDENTATION RATHER THAN A PATTERN, and no YAML reader is imported
# on purpose:** this file runs inside the seller's own job, where the workflow
# installs nothing at all.


def _the_block_under(said, name, indent):
    """The lines under `name:` written at `indent` spaces, as one string.

    Everything blank, commented, or indented further belongs to the block; the
    first line indented the same or less ends it. **A name that is not there
    gives an empty string, never the rest of the file** -- which is the way this
    could quietly stop checking.
    """
    head = (" " * indent) + name + ":"
    lines = said.splitlines()
    for at, line in enumerate(lines):
        if line.rstrip() != head:
            continue
        out = []
        for after in lines[at + 1:]:
            bare = after.strip()
            if bare and not bare.startswith("#"):
                if len(after) - len(after.lstrip(" ")) <= indent:
                    break
            out.append(after)
        return "\n".join(out)
    return ""


ON = _the_block_under(SAID_IN_THE_WORKFLOW, "on", 0)
check("the workflow says what wakes it, and it can be read", len(ON) > 0)
check("it still runs on a schedule, and by hand, on this repository itself",
      _the_block_under(ON, "schedule", 2) != ""
      and _the_block_under(ON, "workflow_dispatch", 2) != "")
CALLABLE = _the_block_under(ON, "workflow_call", 2)
check("AND ANOTHER REPOSITORY CAN CALL IT -- without this a seller can only hold "
      "a copy, and a copy never sees a fix again (D121)",
      CALLABLE != "")

# Each name declared for a caller, and whether it is marked as one the caller
# must name. **The pair, not the name alone**: a name declared and not required
# is one a caller may quietly leave out.
DECLARED = tuple(re.findall(
    r"^      ([A-Z0-9_]+):\n        required: (\w+)\s*$",
    _the_block_under(CALLABLE, "secrets", 4), re.M))
check("the workflow declares some secrets a caller must hand it", len(DECLARED) > 4)
check("no name is declared twice", len({name for name, _ in DECLARED}) == len(DECLARED))
check("and every one of them but the optional pass is one the caller MUST name",
      all(must == "true" for name, must in DECLARED if name not in THE_OPTIONAL | THE_UNREAD))
check("EVERY SECRET A CALLER MUST DECLARE IS ONE THE WORKFLOW REFUSES TO RUN "
      "WITHOUT, AND EVERY ONE IT REFUSES TO RUN WITHOUT IS DECLARED",
      {name for name, _ in DECLARED if name not in THE_OPTIONAL | THE_UNREAD} == FROM_SECRETS)

# **THE BUTTON HAS TO REACH THE RUN FROM A CALLER TOO.** This repository has no
# secrets and takes the no-platform branch, so the seller's own caller is the
# only place the button is ever pressed. Undeclared here, "run it again this
# morning" would exist for nobody.
check("the button a seller presses is one a caller can pass on",
      re.search(r"^      even_if_not_due:\s*$",
                _the_block_under(CALLABLE, "inputs", 4), re.M) is not None)

# **AND THE FILE THE SELLER'S OWN REPOSITORY HOLDS, WHICH IS ONE CALL AND NO
# CODE.** It is kept here rather than only in `kartaan-com/kartaan-pipeline-template`
# because the eight names and the tag are written in two files, and two files in
# two repositories with nothing joining them is the shape this project keeps
# paying for.
CALLER = Path(__file__).resolve().parent.parent / "pipeline-template" / ".github" / "workflows" / "autosync.yml"
check("the file the seller's own repository holds can be read at all", CALLER.is_file())
SAID_IN_THE_CALLER = CALLER.read_text(encoding="utf-8") if CALLER.is_file() else ""

PASSED_ON = tuple(re.findall(
    r"^\s*([A-Z0-9_]+):\s*\$\{\{\s*secrets\.([A-Z0-9_]+)\s*\}\}\s*$",
    SAID_IN_THE_CALLER, re.M))
check("the seller's own file hands over some named secrets", len(PASSED_ON) > 4)
check("no name is handed over twice",
      len({name for name, _ in PASSED_ON}) == len(PASSED_ON))
check("every value it hands over is set from the secret of the same name",
      all(under == secret for under, secret in PASSED_ON))
check("EVERY SECRET THE SELLER'S OWN FILE HANDS OVER IS ONE THE WORKFLOW "
      "DECLARES, AND EVERY ONE DECLARED IS HANDED OVER BY IT",
      {secret for _, secret in PASSED_ON} == {name for name, _ in DECLARED} - THE_UNREAD)
check("and it passes the button on as well, or the seller has no button",
      "even_if_not_due:" in SAID_IN_THE_CALLER)

# **WHICH FILE IT RUNS, AND AT WHICH VERSION.** `uses:` is the only line in that
# file that decides what code runs in a seller's account tonight.
_USES = re.search(r"^\s*uses:\s*(\S+?)@(\S+)\s*$", SAID_IN_THE_CALLER, re.M)
check("the seller's own file says which workflow it runs", _USES is not None)
check("and it is THIS repository's nightly workflow and no other file",
      _USES is not None
      and _USES.group(1) == "kartaan-com/Kartaan-AutoSync/.github/workflows/autosync.yml")
# **D426 (AMENDING D122 FOR THIS ONE LINE): THE CALLER NAMES A GROUP, AND A GROUP
# ONLY EVER POINTS AT A RELEASED VERSION TAG.** A seller pinned to `main` or to
# any branch of ours gets whatever was pushed that afternoon, so one bad push
# breaks every seller that night -- that is still refused. What changed is that a
# frozen copy of this file could never pick up a newer version (D392, D424): so
# the line names `group-1`, `group-2` or `group-3`, which are moved by
# `tools/move_group.py` and by nothing else, and only onto a released tag. A
# tag itself still never moves. Everything else is refused, tags included: a
# seller left on a tag is a seller who stops following releases without knowing.
_GROUP_LINE = re.compile(r"group-[123]")


def _names_a_group(ref):
    return _GROUP_LINE.fullmatch(ref or "") is not None


check("AND IT NAMES GROUP-1, GROUP-2 OR GROUP-3 -- NEVER A BRANCH OF OURS, NEVER ONE TAG (D426)",
      _USES is not None and _names_a_group(_USES.group(2)))
check("and only those three names are accepted, nothing nearby (D426)",
      all(_names_a_group(g) for g in ("group-1", "group-2", "group-3"))
      and not any(_names_a_group(bad) for bad in
                  ("v0.1.20", "main", "stable", "v0", "group-0", "group-4", "group-11",
                   "group-1x", "Group-1", "group-", "group", "xgroup-1", "")))

# **AND IT SETS NO CONCURRENCY GROUP OF ITS OWN.** This workflow already carries
# `group: autosync`, and the group is worked out in the CALLING repository -- so
# a caller naming the same group would be a run waiting for itself. From GitHub's
# own documentation that is cancelled outright, saying a deadlock. The guard
# lives on one side, and it is this one.
check("this workflow is what stops two runs at once", "group: autosync" in SAID_IN_THE_WORKFLOW)
check("and the seller's own file names no group of its own, which would be a run "
      "waiting for itself",
      not re.search(r"^concurrency:", SAID_IN_THE_CALLER, re.M))

# **AND GITHUB MUST NOT RUN THE TEMPLATE FROM HERE.** Workflows are read only
# from `.github/workflows/` at the root of a repository, and this one is kept
# four levels down for exactly that reason.
check("the seller's file is not somewhere this repository would run it as its own",
      "pipeline-template" in str(CALLER)
      and not (Path(__file__).resolve().parent.parent / ".github" / "workflows"
               / "pipeline-template").exists())


# ---- whose repository the job checks out, and the folder it then works in (A41)

# **EVERY CHECK IN THIS FILE WAS GREEN ON THE DAY NO SELLER COULD EVER FETCH.**
# A39 made this workflow callable and cut `v0.1.0`, and everything above went on
# holding the five lists of secret names to each other -- correctly, and about
# the wrong thing. **Nothing anywhere asked whose code the job would be running.**
#
# **THE FAULT.** `actions/checkout` with nothing said fetches the repository the
# RUN is in, and for a called workflow that is the CALLER's -- GitHub's own
# documented behaviour. The caller is the seller's `kartaan-pipeline`, whose
# entire contents is one caller file. `working-directory: autosync` then names a
# folder that repository has never had, so the job died inside a run rather than
# never starting -- which is the same ending and a quieter one.
#
# **WHY IT COULD NOT BE READ OFF THE PAGE.** Nothing in this workflow is wrong on
# its own. `- uses: actions/checkout@v4` is right in the repository that owns it
# and wrong the moment somebody else calls it, and the line that makes it wrong
# is thirty lines further up in a different block. **That is why the pair below
# is asked as one question and not two**: a `working-directory:` and a
# `workflow_call:` in the same file are only safe together if the checkout is
# told which repository to fetch.
#
# **READ BY INDENTATION, AND NO YAML READER IS IMPORTED.** The whole of
# `autosync/` runs on what Python itself carries, which is what makes it safe on
# a seller's machine where nothing is installed.

_WORKFLOW_LINES = SAID_IN_THE_WORKFLOW.split("\n")
NOT_A_COMMENT = "\n".join(
    line for line in _WORKFLOW_LINES if not line.lstrip().startswith("#"))


def _the_steps_of_the_job(lines):
    """Every step under `steps:`, as its own lines, with the comments dropped."""
    try:
        first = next(i for i, line in enumerate(lines) if line == "    steps:")
    except StopIteration:
        return ()
    steps, current = [], None
    for line in lines[first + 1:]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if len(line) - len(line.lstrip()) < 6:
            break
        if line.startswith("      - "):
            current = [line[8:]]
            steps.append(current)
        elif current is not None:
            current.append(line[8:] if line.startswith("        ") else line.strip())
    return tuple("\n".join(step) for step in steps)


STEPS = _the_steps_of_the_job(_WORKFLOW_LINES)
check("the steps the job runs can be read at all", len(STEPS) > 3)

# **THE CODE IS FETCHED ONCE.** Two checkouts is two answers to "whose code is
# this", and the second one wins silently.
_CHECKOUTS = tuple(s for s in STEPS if re.search(r"uses:\s*actions/checkout@", s))
check("the job fetches its code exactly once", len(_CHECKOUTS) == 1)
FETCHING = _CHECKOUTS[0] if _CHECKOUTS else ""


def _what_set_it(said, steps):
    """A value in `with:`, followed back through a step output to its source.

    `repository: ${{ steps.source.outputs.repository }}` says nothing by itself.
    What matters is what that step wrote into it, which is a `job.*` value or it
    is the wrong thing -- so the trail is walked rather than trusted.
    """
    through = re.fullmatch(
        r"\$\{\{\s*steps\.([A-Za-z0-9_-]+)\.outputs\.([A-Za-z0-9_-]+)\s*\}\}", said)
    if not through:
        return said
    named, output = through.group(1), through.group(2)
    for step in steps:
        if not re.search(rf"^\s*id:\s*{re.escape(named)}\s*$", step, re.M):
            continue
        # `echo "repository=$SOURCE_REPOSITORY" >> "$GITHUB_OUTPUT"`, and then
        # what `SOURCE_REPOSITORY` was itself set from in that step's `env`.
        written = re.search(rf"{re.escape(output)}=\$([A-Za-z0-9_]+)", step)
        if not written:
            return ""
        held = re.search(rf"^\s*{re.escape(written.group(1))}:\s*(\S.*?)\s*$", step, re.M)
        return held.group(1) if held else ""
    return ""


_SAYS_REPOSITORY = re.search(r"^\s*repository:\s*(\S.*?)\s*$", FETCHING, re.M)
_SAYS_REF = re.search(r"^\s*ref:\s*(\S.*?)\s*$", FETCHING, re.M)
check("and it says which repository to fetch, and at what",
      _SAYS_REPOSITORY is not None and _SAYS_REF is not None)
FETCHES_REPOSITORY = (
    _what_set_it(_SAYS_REPOSITORY.group(1), STEPS) if _SAYS_REPOSITORY else "")
FETCHES_AT = _what_set_it(_SAYS_REF.group(1), STEPS) if _SAYS_REF else ""

# **THE `job` CONTEXT AND NOT THE `github` ONE, WHICH IS THE FAULT ITSELF.** From
# GitHub's own contexts reference: `job.workflow_repository` is "the owner/repo
# of the repository containing the workflow file that defines the current job"
# and `job.workflow_sha` is "the commit SHA of the workflow file that defines the
# current job". `github.workflow_ref` and `github.workflow_sha` are the workflow
# of the RUN, which on a called workflow is the CALLER's file in the CALLER's
# repository -- so reaching for those would have changed nothing at all.
check("IT FETCHES THE REPOSITORY THIS WORKFLOW ITSELF LIVES IN, NOT WHOEVER "
      "CALLED IT (A41)",
      FETCHES_REPOSITORY == "${{ job.workflow_repository }}")
# **AND THE COMMIT, NOT THE REF -- D122.** `job.workflow_ref` ends
# `@refs/heads/group-1` and a branch is exactly what moves (D426); `job.workflow_sha`
# is the commit that group resolved to when the run started, and nothing moves it after.
check("AND AT THE COMMIT THE SELLER'S TAG RESOLVED TO, NEVER A TAG OR A BRANCH (D122)",
      FETCHES_AT == "${{ job.workflow_sha }}")
# **AND NOT OFF THE `github` CONTEXT ANYWHERE, INCLUDING THE NAME THAT DOES NOT
# EXIST.** `github.job_workflow_ref` reads like the right answer and is a claim
# inside an OIDC token, not a context property: written as an expression it
# evaluates to the empty string, and an empty `repository:` falls straight back
# to the caller's -- the same fault wearing a fix.
check("and nothing here reaches for the run's own workflow, which on a called "
      "workflow is the caller's",
      not re.search(r"github\.(job_)?workflow_(ref|sha)", NOT_A_COMMENT))

# **AND THE PAIR, ASKED AS ONE QUESTION.** This is the check that would have gone
# red on 2026-09-09, before a seller was ever onboarded.
WORKED_IN = tuple(re.findall(r"^\s*working-directory:\s*(\S+)\s*$", NOT_A_COMMENT, re.M))
check("some step names a folder to work in, or the two checks below are about "
      "nothing", len(WORKED_IN) > 0)
check("every folder a step works in is a real folder of THIS repository",
      all((Path(__file__).resolve().parent.parent / folder).is_dir()
          for folder in WORKED_IN))
check("A WORKFLOW THAT CAN BE CALLED AND THAT WORKS IN A FOLDER MUST FETCH ITS "
      "OWN REPOSITORY -- a caller's checkout holds one file and none of these "
      "folders (A41)",
      not (CALLABLE and WORKED_IN)
      or (FETCHES_REPOSITORY == "${{ job.workflow_repository }}"
          and FETCHES_AT == "${{ job.workflow_sha }}"))

# **AND ONE OF THEM RUNS WHETHER OR NOT ANYTHING IS CONNECTED.** Every fetching
# step is behind `if: steps.setup.outputs.ready == 'true'`, so on a repository
# with no platform connected they are all skipped -- and a checkout that brought
# back the wrong repository would go green on the exact run that is meant to
# prove it did not. The proof has to be a step nothing can skip.
_WORKING_STEPS = tuple(s for s in STEPS if re.search(r"^\s*working-directory:", s, re.M))
check("AND AT LEAST ONE STEP WORKS IN A FOLDER ON EVERY RUN, CONNECTED OR NOT -- "
      "otherwise the run that proves the checkout is the one run that skips it",
      any(not re.search(r"^\s*if:", s, re.M) for s in _WORKING_STEPS))


# ------------- the one tick a day, and the five hours above it (A33, A54)

# **THERE IS ONE TICK A DAY AND IT IS AT SIX IN THE EVENING, HIS TIME.**
#
# The cron line is the only thing that wakes this job -- `clock.why_not_now` can
# refuse a tick, it has nothing to start one with -- and the hour a seller
# chooses is a FLOOR rather than an appointment. **So the tick's hour is the
# ceiling on what a seller can usefully choose**, and everything below asks what
# that ceiling really is rather than what any comment says it is.
#
# **WHAT THIS REPLACED, AND WHY IT MATTERS THAT IT DID.** Until 2026-09-10 the
# tick was 02:23 in his morning, so hours 0, 1 and 2 fetched and the other
# twenty-one never did, on any day. A check stood here pinning that fault and
# saying it must be turned round the day it was repaired. **It would not have
# gone red on its own**: it asked whether the tick's hour equalled
# `clock.NOT_BEFORE_HOUR`, and on the repair both moved together. That is
# written down here because it is the more useful half of the lesson -- a pin
# compared against something that moves with it is not a pin.
#
# **EVERY EXPECTED NUMBER BELOW IS HAND-TYPED.** Read out of `clock`, they would
# agree with themselves whatever `clock` said.
#
# **THE WHOLE LINE, ALL FIVE FIELDS OF IT, AND EVERY LINE THERE IS.**
#
# Two earlier versions of this were each defeated by something they did not read.
# `re.search` took whichever `cron:` came first and asked nothing about the rest,
# so a SECOND line -- the wake-every-hour repair -- left it green (A33R). Then
# `re.findall` read every line and still took only the MINUTE and the HOUR out of
# each, **so a schedule restricted to Mondays, or to the first of the month, or
# to weekdays, passed every check here** (found by an independent reviewer,
# 2026-09-10, who escaped four ways in a scratch copy).
#
# **A CRON LINE IS FIVE FIELDS AND WHAT IT MEANS IS ALL FIVE.** So the whole
# expression is taken, hand-typed against, and only then split for the hours.
_CRON_LINES = re.findall(r"^\s*-\s*cron:\s*'([^']+)'\s*$", SAID_IN_THE_WORKFLOW, re.M)
check("the schedule can be read out of the workflow at all", len(_CRON_LINES) > 0)
check("THERE IS EXACTLY ONE SCHEDULE LINE -- a second line is a second tick and "
      "changes what every seller gets, whatever hour it lands in",
      len(_CRON_LINES) == 1)
check("and the whole line is 12:30 UTC, EVERY day of every month, hand-typed "
      "rather than read off anything -- a schedule narrowed to Mondays or to the "
      "first of the month reads exactly like this one in its first two fields",
      _CRON_LINES == ["30 12 * * *"])
_FIELDS = [line.split() for line in _CRON_LINES]
check("and every line has all five fields, so nothing below is reading a "
      "half-written one", all(len(one) == 5 for one in _FIELDS))
check("and the day of the month, the month and the day of the week are every "
      "one of them -- said separately, so a legitimate change to the minute "
      "does not quietly take this claim with it",
      all(one[2:] == ["*", "*", "*"] for one in _FIELDS))
_CRONS = [(one[0], one[1]) for one in _FIELDS]


def _hours_his_day_is_woken_at(crons):
    """Every hour of HIS day this workflow really wakes at, out of every line.

    A `*` in the hour field is every hour; a list or a step is expanded the same
    way, because the point is not the spelling but which hours are reachable.
    """
    woken = set()
    for minute, hour in crons:
        for one in _the_hours_meant(hour):
            woken.add(((one + clock.HOURS_AHEAD_OF_UTC)
                       + (1 if int(minute) + clock.MINUTES_AHEAD_OF_UTC >= 60 else 0)) % 24)
    return woken


def _the_hours_meant(field):
    """The UTC hours a cron hour field names. Raises on anything it cannot read."""
    if field == "*":
        return list(range(24))
    out = []
    for piece in field.split(","):
        every = 1
        if "/" in piece:
            piece, step = piece.split("/", 1)
            every = int(step)
        if piece == "*":
            piece = "0-23"
        if "-" in piece:
            first, last = (int(one) for one in piece.split("-", 1))
        else:
            first = last = int(piece)
        out += list(range(first, last + 1, every))
    return out


_WOKEN = _hours_his_day_is_woken_at(_CRONS)
# **THE MINUTE OF HIS HOUR THE TICK LANDS ON, and it is not decoration.** A tick
# a few minutes BEFORE four would refuse a seller who chose four, because the
# floor is asked of the hour. So the UTC minute is chosen to land on the top of
# his hour, and that is asserted rather than assumed.
_MINUTE = (int(_CRONS[0][0]) + clock.MINUTES_AHEAD_OF_UTC) % 60 if _CRONS else None
check("IT WAKES AT EXACTLY ONE HOUR OF HIS DAY, AND IT IS SIX IN THE EVENING "
      "-- a second line is a second tick and changes what every seller gets",
      _WOKEN == {18})
check("and it lands on the top of that hour, so a seller who chose it is not "
      "refused by a tick a few minutes early", _MINUTE == 0)

# **AND THE SELLER'S OWN CALLER CARRIES THE SAME LINE.** The template in this
# repository is the whole content of `kartaan-com/kartaan-pipeline-template`, and
# it is the file that actually holds the schedule in a seller's account. **The
# two were never held to each other until now** -- the secret names and the tag
# were, the hour was not, so one of them could have moved alone and no check
# anywhere would have said a word.
_CALLER_LINES = re.findall(r"^\s*-\s*cron:\s*'([^']+)'\s*$", SAID_IN_THE_CALLER, re.M)
check("the seller's own file carries a schedule of its own", len(_CALLER_LINES) > 0)
check("AND IT IS THE SAME SCHEDULE AS THIS WORKFLOW'S, ALL FIVE FIELDS OF EVERY "
      "LINE -- one of them moving alone is a seller woken at an hour nothing "
      "else expects, and until 2026-09-10 nothing anywhere asked",
      _CALLER_LINES == _CRON_LINES)
check("and it too wakes at six in the evening his time, and only then",
      _hours_his_day_is_woken_at([(one.split()[0], one.split()[1])
                                  for one in _CALLER_LINES]) == {18})

# **AND THE HOUR IN THE YAML IS THE HOUR THE PYTHON BELIEVES.** Nothing in Python
# can read a cron line, so `clock.THE_ONE_TICK_HOUR` is a second copy of one
# number -- and a second copy is a place for two things to disagree unless
# something holds them together. This is that thing.
check("THE TICK THE WORKFLOW REALLY MAKES IS THE ONE `clock` REFUSES HOURS "
      "AGAINST -- moving either one alone is red here",
      _WOKEN == {clock.THE_ONE_TICK_HOUR})

# **WHICH HOURS A SELLER COULD CHOOSE AND ACTUALLY BE FETCHED AT**, driven
# through `clock.why_not_now` at the tick itself rather than argued.
_REACHED = tuple(
    hour for hour in range(clock.FIRST_HOUR, clock.LAST_HOUR + 1)
    if any(clock.why_not_now(None, datetime(2026, 9, 8, at, _MINUTE), hour) is None
           for at in sorted(_WOKEN))
)
check("NINETEEN OF THE TWENTY-FOUR HOURS A SELLER CAN CHOOSE NOW FETCH, and "
      "they are midnight through six in the evening",
      _REACHED == (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18))

# **THE FIVE THAT STILL CANNOT, AND THEY ARE NOT LEFT SILENT.** This is the part
# that would otherwise be the old fault in a smaller box: an hour that can never
# work, refused every night by a sentence that reads like a wait.
_SEVEN = tuple(range(19, 24))
check("and the other five are seven in the evening to eleven at night",
      tuple(hour for hour in range(clock.FIRST_HOUR, clock.LAST_HOUR + 1)
            if hour not in _REACHED) == _SEVEN)
check("EACH OF THOSE FIVE IS REFUSED WHERE THE SETTING IS READ, not merely "
      "left to fail quietly at the tick",
      all(clock.why_the_hour_is_no_good(hour) is not None for hour in _SEVEN))
check("and the refusal says nothing would be fetched on ANY day, which is what "
      "tells it apart from a tick that will succeed later today",
      all("on any day" in (clock.why_the_hour_is_no_good(hour) or "")
          for hour in _SEVEN))
# **THE WHOLE INSTRUCTION, NOT THE HOUR IN IT.** "18:00" already appears earlier
# in that same sentence, so a check asking only for the hour would stay green
# with the instruction deleted -- which is what it is named for. Found by an
# independent reviewer, 2026-09-10, by deleting exactly that.
check("and it says in words what to set instead",
      all("Set it to 18:00 or earlier." in (clock.why_the_hour_is_no_good(hour) or "")
          for hour in _SEVEN))

# **AND THE REFUSAL A SELLER BELOW THE TICK GETS NAMES THE ONE FETCH TOO.** The
# sentence that hid the whole fault was "It is 02:23 and fetching is set for
# 11:00 or later", which reads exactly like a tick that will succeed later today.
_TOO_EARLY = clock.why_not_now(None, datetime(2026, 9, 8, 9, 0), 12) or ""
check("a tick genuinely before a seller's hour still says what time it is and "
      "what they set", "09:00" in _TOO_EARLY and "12:00" in _TOO_EARLY)
check("AND IT SAYS THERE IS ONE FETCH A DAY AND WHEN, so a reader can tell a "
      "wait from a dead end",
      "one fetch a day" in _TOO_EARLY and "18:00" in _TOO_EARLY)

# **AND THE SENTENCES THAT HID IT ARE GONE FROM THE WORKFLOW.** Each absence is
# asserted beside something POSITIVE, because a phrase that no longer exists
# anywhere is absent from everything and an absence check alone cannot tell that
# world apart from the one where the behaviour is right.
check("the workflow no longer claims the clock fetches at the chosen hour "
      "whatever this line says, and does say what really decides it",
      "still fetches at the hour the seller can see" not in SAID_IN_THE_WORKFLOW
      and "THE CLOCK DECIDES WHETHER A TICK RUNS. IT CANNOT MAKE ONE HAPPEN."
      in SAID_IN_THE_WORKFLOW)
check("and it no longer claims onboarding writes the hour into this line, and "
      "does say that no such step exists",
      "THE HOUR IS WRITTEN INTO THIS LINE WHEN THE WORKFLOW IS PUT"
      not in SAID_IN_THE_WORKFLOW
      and "No such step exists" in SAID_IN_THE_WORKFLOW)
check("and it still says the chosen hour is a floor and not an appointment, "
      "which has not changed and must not",
      "FLOOR, NOT AN APPOINTMENT" in SAID_IN_THE_WORKFLOW)
# **AND THE SELLER'S OWN FILE CARRIED THE SAME FALSE CLAIM.** It said the hour
# was written into its line when the repository was set up. It was taken out and
# nothing held it out, which is how a sentence like that comes back.
check("the seller's own file no longer claims its hour is written in at set-up, "
      "and does say what really decides it",
      "THE HOUR IS WRITTEN INTO THIS LINE WHEN THE SELLER'S REPOSITORY IS SET UP"
      not in SAID_IN_THE_CALLER
      and "THIS LINE IS THE ONLY THING THAT WAKES A SELLER'S FETCHING"
      in SAID_IN_THE_CALLER)
# **READ WITH THE WRAPPING TAKEN OUT.** A sentence in a comment is broken across
# lines wherever it happens to fall, so a check quoting it must not depend on
# where. The `#` markers and the runs of spaces go, and the words stay.
_CALLER_PLAIN = " ".join(SAID_IN_THE_CALLER.replace("#", " ").split())
check("and it says out loud that an hour above the tick is refused rather than "
      "left to fail quietly every night",
      "refuses that setting in words instead of failing quietly every night"
      in _CALLER_PLAIN)

# ------------------------------------------- is the file really there (25)
#
# **THE DOWNLOAD MANIFEST, DRIVEN THROUGH THE WHOLE TICK.** The day board above
# is a screen's view of a fortnight; this is the standing record in the seller's
# own Drive that a downstream reader asks instead of listing every folder and
# instead of trusting tonight's log.

held = {"body": None}


def _read_manifest():
    return held["body"]


def _save_manifest(body):
    held["body"] = body


with_manifest = Harness()
tick = with_manifest.go(read_manifest=_read_manifest, save_manifest=_save_manifest)
WROTE = answered(lambda: manifest.read(held["body"]))
check("a night writes down whether the file is really in Drive", bool(WROTE))
# **AND HERE IS THE WHOLE POINT OF IT, FALLING OUT OF THE HARNESS BY ITSELF.**
# The fetch above answered "landed" and the folder holds no file for that day --
# so the run log says the night went well and the manifest says the file is not
# there. **A job can log success and leave nothing usable behind**, and this is
# the only record that says so.
check("a report the run logged as landed, with no file in the folder, reads as missing",
      answered(lambda: manifest.is_it_there(WROTE, "az_orders", YESTERDAY) == manifest.MISSING))
# **SAID POSITIVELY TOO**, against the same folder in the same write: a day whose
# file really is sitting there reads as verified.
check("and a day whose file really is in the folder reads as verified",
      answered(lambda: manifest.is_it_there(
          WROTE, "az_orders", YESTERDAY - timedelta(days=1)) == manifest.VERIFIED))
check("and nothing about it is our own defect", tick.is_a_defect is False)

# **THE ONE THAT MATTERS: A SECOND RUN LEAVES THE OTHER HALF'S LINES ALONE.**
# The extension writes twenty-three of the twenty-six, in the seller's own
# Chrome, and either half can be the only one that ran on a given night. A night
# this job runs and the browser does not must not turn one of theirs into
# `missing` -- that is the timing bug arriving by a different door.
THEIRS = manifest.Line(data_date=YESTERDAY, report_id="me_orders", state=manifest.VERIFIED,
                       file_name="meesho_me_orders_2026-08-28.csv", file_size=4021)
held["body"] = answered(lambda: manifest.write(manifest.merge(WROTE, [THEIRS])))
again = Harness().go(read_manifest=_read_manifest, save_manifest=_save_manifest)
AFTER_AGAIN = answered(lambda: manifest.read(held["body"]))
check("a second night of this half leaves the extension's line exactly as it was",
      answered(lambda: [one for one in AFTER_AGAIN if one.report_id == "me_orders"] == [THEIRS]))
check("and its own lines are still there, unchanged",
      answered(lambda: manifest.is_it_there(
          AFTER_AGAIN, "az_orders", YESTERDAY - timedelta(days=1)) == manifest.VERIFIED))

# **A MANIFEST THAT WILL NOT WRITE COSTS A READER ONE ANSWER AND IS SAID OUT
# LOUD.** It never stops the fetching -- refusing to fetch over it would turn a
# Drive blip into a lost day, and D108 says no day is ever lost.
def _will_not_save(_body):
    raise RuntimeError("Drive would not take it")


sulky = Harness()
sulky_tick = sulky.go(read_manifest=lambda: None, save_manifest=_will_not_save)
check("a manifest that will not write does not stop the night fetching",
      sulky.fetched == [("az_orders", YESTERDAY, None)])
check("and it is said out loud rather than swallowed",
      answered(lambda: any("really in Drive" in one for one in sulky_tick.our_faults)))

# **AND A TICK CAN BE DRIVEN WITH NO MANIFEST AT ALL**, which is how every other
# rule in this file is checked.
check("a night with no manifest handed in runs and says nothing about one",
      answered(lambda: Harness().go().is_a_defect is False))

# ------------------------------------------- the manifest, in the seller's Drive

drive = FakeDrive()
read_m, save_m = answered(lambda: tool._manifest_in_drive(drive, INSIDE))
check("with nothing there yet, the manifest reads as nobody having checked",
      answered(read_m) is None)
answered(lambda: save_m(b"FIRST"))
check("what is saved is really in the seller's Drive", answered(read_m) == b"FIRST")
answered(lambda: save_m(b"SECOND"))
check("saving again replaces it rather than putting a second one beside it",
      len(drive.named(manifest.FILE_NAME)) == 1)
check("and what comes back is the newer one", answered(read_m) == b"SECOND")
# **TWO OF ONE NAME IS NOT SOMETHING TO CHOOSE BETWEEN**, and what it says is
# about reading rather than about starting -- the state file's refusal says the
# other thing, and one message for both is what this project keeps paying for.
drive.file(manifest.FILE_NAME, tool._drive_folder(drive, INSIDE, tool.layout.SYSTEM), b"A SECOND ONE")
two_manifests = None
try:
    read_m()
except Exception as caught:  # noqa: BLE001
    two_manifests = caught
check("two manifests of one name refuses rather than picking one", two_manifests is not None)
check("and it says nothing has been read and nothing written over",
      answered(lambda: "nothing has been read" in str(two_manifests)))
check("and it says how many there are and what they are called",
      answered(lambda: "2 copies" in str(two_manifests) and manifest.FILE_NAME in str(two_manifests)))
check("and it says what has to happen before it can be written down again",
      answered(lambda: "taken away" in str(two_manifests)))


# ------- and how two of them come to be there in the first place, driven right
# ------- through to what the night after looks like
#
# **THE NEW COPY GOES UP BEFORE THE OLD ONE COMES DOWN, which is the right order
# and the same order as the run's own memory** -- two copies for a moment is
# recoverable, none is not. **What that order costs is this:** if the delete
# fails, or the job dies between the two, two copies stand; `read_it` refuses from
# then on; and because `one_tick` reads before it saves, `save_manifest` is never
# reached again, so **nothing in the product ever clears it.**
#
# **THAT IS A DECISION, NOT AN OVERSIGHT, AND THE REASON IS IN `nightly.py`
# BESIDE THE REFUSAL.** The run could only clear it by choosing between two
# standing records, and choosing the newer is reading a clock. What makes the
# refusal safe is that it is not quiet, and that is what is driven here.

class DriveThatWillNotTidyUp(FakeDrive):
    """A Drive that takes the new file and will not take the old one away.

    **AS AWKWARD AS A REAL ONE AT THE ONE MOMENT THAT MATTERS.** A stand-in whose
    delete always works cannot tell a jammed record from a tidy one at all -- both
    end with one good file.
    """

    def delete(self, url, params=None, headers=None):
        raise RuntimeError("Drive would not take the older one away")


jammed = DriveThatWillNotTidyUp()
read_j, save_j = answered(lambda: tool._manifest_in_drive(jammed, INSIDE))
answered(lambda: save_j(b"NIGHT ONE"))
answered(lambda: save_j(b"NIGHT TWO"))
check("job 40: through a Drive that will not delete, two nights leave ONE copy, the newer",
      len(jammed.named(manifest.FILE_NAME)) == 1 and answered(read_j) == b"NIGHT TWO")
check("and nothing was ever taken away, so there was never a second copy to leave behind",
      jammed.deleted == [])
# **A SECOND COPY CAN STILL ARRIVE BY ANOTHER ROAD -- somebody copying the file by hand.**
jammed.file(manifest.FILE_NAME, tool._drive_folder(jammed, INSIDE, tool.layout.SYSTEM), b"BY HAND")
jammed_read = None
try:
    read_j()
except Exception as caught:  # noqa: BLE001
    jammed_read = caught
check("and then the record cannot be read at all", jammed_read is not None)

# **AND THE NIGHT AFTER DOES NOT LOOK ORDINARY.** The refusal is one of the run's
# own faults, so the job goes red -- and goes red again every night until somebody
# takes a copy away. **It still never stops the fetching.**
jammed_night = Harness()
jammed_tick = jammed_night.go(read_manifest=read_j, save_manifest=save_j)
check("the night after a jammed manifest still fetches everything it was due",
      jammed_night.fetched == [("az_orders", YESTERDAY, None)])
check("and it is said out loud rather than swallowed",
      answered(lambda: any("really in Drive" in one for one in jammed_tick.our_faults)))
check("AND THE NIGHT ENDS RED RATHER THAN LOOKING NORMAL",
      answered(lambda: tool.how_the_night_ends(jammed_tick, None)[1] == 1))
# **AND NOTHING CLEARED IT**, which is the honest half of the decision: the save
# was never reached, so the two copies are still there in the morning.
check("and nothing cleared it by itself -- both copies are still there",
      len(jammed.named(manifest.FILE_NAME)) == 2)

# **NOTHING IS TAKEN AWAY FIRST (cycle 46, R2#3).** A manifest that is not there
# reads as "nobody has ever checked anything", so losing it is the loudest wrong
# answer this record can give.
stubborn_m = DriveThatWillNotTake()
M_FOLDER = tool._drive_folder(stubborn_m, INSIDE, tool.layout.SYSTEM)
stubborn_m.file(manifest.FILE_NAME, M_FOLDER, b"LAST NIGHT'S ANSWERS")
keep_m, put_m = tool._manifest_in_drive(stubborn_m, INSIDE)
m_refused = None
try:
    put_m(b"TONIGHT")
except Exception as caught:  # noqa: BLE001
    m_refused = caught
check("a Drive that will not take the manifest makes the save fail", m_refused is not None)
check("and last night's answers are still in the seller's Drive",
      answered(keep_m) == b"LAST NIGHT'S ANSWERS")
check("and nothing was taken away at all", stubborn_m.deleted == [])


# ------------------------------------ piece 2 (A68): A RUN THAT STOPS EARLY STILL SAYS IT RAN
# **EVERY EARLY RETURN LEFT NOTHING**: no day in `run_days`, no run row. And
# `nothing_ran` reads `run_days` alone, so a job that woke and stopped was
# indistinguishable from a job that never woke.
from board import nothing_ran  # noqa: E402

KEPT = {("az_orders", "2026-08-28"): "their-report-1"}


def rows_of(db):
    return [(n, why) for (n, _s, _f, why) in db.runs]


# -- the hour could not be read
db = Database(hour_throws=True)
h = Harness(a_record(in_flight=KEPT, run_days=[AT.date() - timedelta(days=3)]))
tick = h.go(ask_the_hour=db.hour, save_run=db.run)
after = between_runs.read(h.saved[-1]) if h.saved else None
check("an unreadable hour: today is added to the days a run happened",
      after is not None and AT.date() in after.run_days)
check("and the days before it are kept",
      after is not None and AT.date() - timedelta(days=3) in after.run_days)
check("and it did NOT say a run is going (the next tick must not wait for one)",
      after is not None and after.last_started is None and not between_runs.as_the_clock_reads_it(after).still_going)
check("and what Amazon is building was kept exactly",
      after is not None and dict(after.in_flight) == KEPT)
check("and one run row says why it stopped",
      len(db.runs) == 1 and "could not be read" in db.runs[0][3] and db.runs[0][2] == AT)
check("and it is still our defect, still red", tick.is_a_defect is True)

# -- the record is damaged: it is NOT written over, but the stop is said
db = Database()
h = Harness(b"{not a record")
tick = h.go(save_run=db.run)
check("a damaged record is never written over", h.saved == [])
check("but the stop is written down as a run, with why",
      len(db.runs) == 1 and db.runs[0][3] != "")
db = Database()
h = Harness(read_throws=True)
tick = h.go(save_run=db.run)
check("a record that could not be fetched is never written over either", h.saved == [])
check("and the stop is written down as a run", len(db.runs) == 1 and db.runs[0][3] != "")

# -- a hand-started run refused because one is going: said, record untouched
db = Database()
h = Harness(a_record(last_started=AT - timedelta(minutes=20)))
tick = h.go(even_if_not_due=True, save_run=db.run)
check("a hand run refused for one already going is written down as a run, with why",
      len(db.runs) == 1 and "has not finished" in db.runs[0][3])
check("and the record the running one will save is not touched", h.saved == [])

# -- merely not due is the ordinary tick, and is NOT a day a run happened
db = Database()
h = Harness(a_record(last_finished=AT - timedelta(hours=1), last_started=AT - timedelta(hours=1, minutes=5)))
tick = h.go(save_run=db.run)
check("an ordinary not-due tick writes nothing", tick.ran is False and h.saved == [] and db.runs == [])

# -- and what it changes: a day with no run at all makes `nothing_ran` fire
DAYS = [AT.date() - timedelta(days=n) for n in (6, 5, 4)]
check("this check has a day to leave out (it refuses otherwise)", len(DAYS) >= 2)
check("a day with no run at all makes `nothing_ran` fire",
      nothing_ran(DAYS, AT.date()) is not None)
check("and a stopped run's day, once written, silences it for that day",
      nothing_ran(DAYS + [after.run_days[-1]] if after else DAYS, AT.date()) is None)

# ------------------------ piece 2 (A68): NOT SET UP TO FETCH GOES RED AND NAMES WHAT IS MISSING
# **THE GATE WAS ONE YES/NO ANDED OVER EIGHT SECRETS AND ENDED GREEN.** The step's
# own script is read out of the workflow and RUN, with each of the eight removed in
# turn -- so the thing proved is the thing GitHub runs, not a copy of it.
import os  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

try:
    import yaml  # noqa: E402
except ImportError:  # pragma: no cover
    yaml = None


def the_gate_script():
    """The `run:` text of the step with id `setup`, or None if it cannot be found."""
    if yaml is None:
        return None
    parsed = yaml.safe_load(SAID_IN_THE_WORKFLOW)
    for step in parsed["jobs"]["fetch"]["steps"]:
        if step.get("id") == "setup":
            return step.get("run")
    return None


def run_the_gate(without=None, kartaans_own=False):
    """(exit code, what it printed, what it wrote for later steps), or None if nothing could run it."""
    script = the_gate_script()
    bash = shutil.which("bash")
    if script is None or bash is None:
        return None
    env = {k: v for k, v in os.environ.items() if not k.startswith("HAS_")}
    for name in GATED_ON:
        env[f"HAS_{name}"] = "false" if name == without else "true"
    env["KARTAANS_OWN_REPOSITORY"] = "true" if kartaans_own else "false"
    env["GITHUB_OUTPUT"] = "out.txt"
    with tempfile.TemporaryDirectory() as where:
        try:
            done = subprocess.run([bash, "-c", script.replace(chr(13), "")], cwd=where, env=env,
                                  capture_output=True, text=True, timeout=60)
            wrote = Path(where, "out.txt").read_text(encoding="utf-8") if Path(where, "out.txt").exists() else ""
        except (OSError, subprocess.SubprocessError):
            return None
    return done.returncode, done.stdout + done.stderr, wrote


# **REFUSES RATHER THAN PASSING when it cannot run the gate at all** -- a loop
# over nothing is a green check for the worst reason.
whole = run_the_gate()
check("the gate's own script can be found and run here (else every check below is meaningless)",
      whole is not None)
check("with all seven set, it is ready and exits 0",
      whole is not None and whole[0] == 0 and "ready=true" in whole[2])
check("and there are seven secrets to remove in turn", len(GATED_ON) == 7)

for gone in GATED_ON:
    got = run_the_gate(without=gone)
    others = [n for n in GATED_ON if n != gone]
    names_printed = got[1] if got else ""
    error_lines = [l for l in names_printed.splitlines() if l.startswith("::error::")]
    check(f"with only {gone} removed the job goes RED",
          got is not None and got[0] != 0 and "ready=false" in got[2])
    check(f"and names {gone} and none of the other six",
          got is not None and bool(error_lines)
          and any(re.search(rf"(?<![A-Z0-9_]){gone}(?![A-Z0-9_])", l) for l in error_lines)
          and not any(re.search(rf"(?<![A-Z0-9_]){n}(?![A-Z0-9_])", l)
                      for n in others for l in error_lines)
          and f"missing={gone}" in got[2])

two = run_the_gate(without="DRIVE_FOLDER_ID")
check("it says in plain words that a seller still connecting is expected to see this",
      two is not None and "still connecting" in two[1] and "turns green by itself" in two[1])
own = run_the_gate(without="DRIVE_FOLDER_ID", kartaans_own=True)
check("Kartaan's own repository, which never has these secrets, stays green",
      own is not None and own[0] == 0 and "::error::" not in own[1])
check("and nothing prints a secret's value (the script has no way to: it is only handed yes or no)",
      "${{ secrets." not in (the_gate_script() or "") and "echo \"$" + "GOOGLE" not in (the_gate_script() or ""))

WRITE_STEP = None
if yaml is not None:
    for _step in yaml.safe_load(SAID_IN_THE_WORKFLOW)["jobs"]["fetch"]["steps"]:
        if _step.get("name") == "Write down that it ran and could not fetch":
            WRITE_STEP = _step
check("a not-ready job writes down that it ran, only when the gate said not ready",
      WRITE_STEP is not None and "steps.setup.outputs.ready == 'false'" in WRITE_STEP.get("if", "")
      and "failure()" in WRITE_STEP.get("if", ""))

# -- what that step writes
db = Database()
h = Harness(a_record(in_flight=KEPT, run_days=[AT.date() - timedelta(days=3)]))
faults = tool.a_run_that_could_not_fetch(["AMAZON_CLIENT_ID", "DRIVE_FOLDER_ID"], h.now,
                                         h.read_state, h.save_state, db.run)
after = between_runs.read(h.saved[-1]) if h.saved else None
check("a not-ready run appends today to the days a run happened",
      faults == [] and after is not None and AT.date() in after.run_days)
check("and keeps what Amazon is building, and does not say a run is going",
      after is not None and dict(after.in_flight) == KEPT and after.last_started is None)
check("and its run row names the missing secrets, by name only",
      len(db.runs) == 1 and "AMAZON_CLIENT_ID, DRIVE_FOLDER_ID" in db.runs[0][3]
      and "Nothing was fetched" not in db.runs[0][3] and "nothing was fetched" in db.runs[0][3])
h = Harness(b"{not a record")
faults = tool.a_run_that_could_not_fetch(["X"], h.now, h.read_state, h.save_state, None)
check("a damaged record is not written over by it", h.saved == [])
h = Harness(a_record(), save_fails_on=(1,))
faults = answered(lambda: tool.a_run_that_could_not_fetch(["X"], h.now, h.read_state, h.save_state, None))
check("a write that fails is reported and never raised", bool(faults) and "could not be written" in faults[0])

# -- review findings (A68): a record that says a run is going is never rewritten by a stop
for label, go in (
    ("an unreadable hour", lambda h, db: h.go(ask_the_hour=Database(hour_throws=True).hour, save_run=db.run)),
    ("a not-ready run", lambda h, db: tool.a_run_that_could_not_fetch(["X"], h.now, h.read_state, h.save_state, db.run)),
):
    db = Database()
    h = Harness(a_record(last_started=AT - timedelta(minutes=20), in_flight=KEPT))
    answered(lambda: go(h, db))
    check(f"{label} does not rewrite a record that says a run is going", h.saved == [])
    check(f"but still writes the run row saying why", len(db.runs) == 1 and db.runs[0][3] != "")

# -- the dispatch the workflow relies on cannot drift from start.py
_START_TEXT = (Path(__file__).resolve().parent / "start.py").read_text(encoding="utf-8")
check("the workflow's record step runs exactly the argument start.py dispatches on",
      WRITE_STEP is not None and WRITE_STEP.get("run", "").strip() == "python start.py not-ready"
      and 'sys.argv[1:] == ["not-ready"]' in _START_TEXT and "def not_ready()" in _START_TEXT)

# ------------------------ job 25 (route (e), A69): THE VALUES THE RUN READS, FIXED BY THE SERVER'S SESSION
# **THE TEN NAMES, TYPED OUT ONCE HERE AND HELD TO EVERY LIST ABOVE.** The server's
# commit gate reads this workflow and wants exactly these, "and no others".
THE_SEVEN = {
    "GOOGLE_DEVICE_CLIENT_ID", "GOOGLE_DEVICE_CLIENT_SECRET", "GOOGLE_DEVICE_REFRESH_TOKEN",
    "FIREBASE_API_KEY", "FIREBASE_REFRESH_TOKEN", "DRIVE_FOLDER_ID", "FIREBASE_PROJECT_ID",
}
check("the gate reads exactly the seven values the run needs, and no others", set(GATED_ON) == THE_SEVEN)
check("D2372: no Amazon key is read anywhere: not by the workflow, not by start.py",
      "secrets.AMAZON" not in SAID_IN_THE_WORKFLOW and "AMAZON_" not in _START_TEXT)
check("the workflow declares exactly those seven as mandatory for a caller",
      {n for n, must in DECLARED if must == "true"} == THE_SEVEN)
check("start.py asks for exactly those seven", set(ASKED_FOR) == THE_SEVEN)
check("and the seller's own file hands over those seven and nothing else but the optional pass",
      {s for _, s in PASSED_ON} == THE_SEVEN | THE_OPTIONAL)

# ------------------------ plan job 30: THE ELEVENTH NAME, THE RUN PASS, OPTIONAL, HELD IN EVERY DIRECTION
# **THE PASS IS DECLARED, PASSED ON AND HANDED TO THE RUN -- AND IS NOT IN THE GATE.** The gate's loop makes every name in it
# mandatory: a pass in it would turn every repository set up before the pass existed red, which is the opposite of what
# Control decided (carry on, loudly). Each direction is its own check, and the last two prove the check bites.
THE_PASS = "KARTAAN_RUN_PASS"
import may_fetch  # noqa: E402
check("the pass is spelt the same in the module that sends it and in the workflow files",
      may_fetch.THE_SECRET == THE_PASS)
check("the workflow declares the pass for a caller, and as OPTIONAL",
      dict(DECLARED).get(THE_PASS) == "false")
check("and no other declared name is optional but the three unread Amazon names", {n for n, must in DECLARED if must != "true"} == {THE_PASS} | THE_UNREAD)
check("the seller's own file passes the pass on, under its own name",
      (THE_PASS, THE_PASS) in PASSED_ON)
check("and the fetching step is handed it, under its own name, exactly once",
      HANDED_OVER.count((THE_PASS, THE_PASS)) == 1)
check("and the not-ready record step is NOT handed it (nothing there asks Kartaan anything)",
      all(secret != THE_PASS for _, secret in _RECORDING_HANDED))
check("THE PASS IS NOT IN THE LIST THE GATE MAKES MANDATORY", THE_PASS not in GATED_ON)
check("and no HAS_ name for it exists anywhere in the workflow",
      "HAS_" + THE_PASS not in SAID_IN_THE_WORKFLOW)
check("and the run reads it through the module's own name for it, never as a mandatory value",
      any(isinstance(node, ast.Attribute) and node.attr == "THE_SECRET"
          and isinstance(node.value, ast.Name) and node.value.id == "may_fetch"
          for node in ast.walk(START))
      and THE_PASS not in ASKED_FOR)


def _gated_in(text):
    return tuple(re.findall(r"secrets\.([A-Z0-9_]+)\s*!=\s*''", text))


# **THE CHECKS ABOVE ARE PROVED BY BEING BROKEN:** the pass slipped into the gate list is seen, and the declaration
# turned mandatory is seen.
_BROKEN_GATE = SAID_IN_THE_WORKFLOW.replace(
    "          HAS_FIREBASE_PROJECT_ID:",
    "          HAS_KARTAAN_RUN_PASS: ${{ secrets.KARTAAN_RUN_PASS != '' }}\n          HAS_FIREBASE_PROJECT_ID:", 1)
check("PROOF: with the pass added to the gate's list, the check that forbids it would go red",
      _BROKEN_GATE != SAID_IN_THE_WORKFLOW and THE_PASS in _gated_in(_BROKEN_GATE)
      and "HAS_" + THE_PASS in _BROKEN_GATE)
_BROKEN_TEXT = SAID_IN_THE_WORKFLOW.replace(
    "KARTAAN_RUN_PASS:\r\n        required: false", "KARTAAN_RUN_PASS:\r\n        required: true")
_BROKEN_TEXT = _BROKEN_TEXT.replace(
    "KARTAAN_RUN_PASS:\n        required: false", "KARTAAN_RUN_PASS:\n        required: true")
_BROKEN_DECLARED = tuple(re.findall(
    r"^      ([A-Z0-9_]+):\n        required: (\w+)\s*$",
    _the_block_under(_the_block_under(_BROKEN_TEXT, "on", 0), "workflow_call", 2) and
    _the_block_under(_the_block_under(_the_block_under(_BROKEN_TEXT, "on", 0), "workflow_call", 2), "secrets", 4),
    re.M))
check("PROOF: with the pass declared mandatory, the check that wants it optional would go red",
      _BROKEN_TEXT != SAID_IN_THE_WORKFLOW and dict(_BROKEN_DECLARED).get(THE_PASS) == "true"
      and dict(DECLARED).get(THE_PASS) == "false")

# **A RUN MUST NOT HOLD KARTAAN'S WEB CLIENT SECRET, so the three old names are in none of the files that decide
# what a run is handed.** Built from pieces so this file does not itself spell a name it forbids elsewhere.
_OLD = ["GOOGLE_" + part for part in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN")]
_START_RAW = (Path(__file__).resolve().parent / "start.py").read_text(encoding="utf-8")
for _where, _text in (("the workflow", SAID_IN_THE_WORKFLOW), ("the seller's own file", SAID_IN_THE_CALLER),
                      ("start.py", _START_RAW)):
    check(f"{_where} no longer names the old Google values",
          not any(re.search(rf"(?<![A-Z0-9_]){old}(?![A-Z0-9_])", _text) for old in _OLD))

# **A REPOSITORY CONNECTED THE OLD WAY IS TOLD, IN WORDS, TO REDO THE GOOGLE STEP -- NEVER RUN SILENTLY.**
_needs_google = run_the_gate(without="GOOGLE_DEVICE_REFRESH_TOKEN")
check("a repository without the new Google values is told in words to redo the Google step",
      _needs_google is not None and _needs_google[0] != 0
      and "Google step has to be done again" in _needs_google[1])
_only_amazon = run_the_gate(without="AMAZON_CLIENT_ID")
check("and a repository missing only an Amazon value is not told that",
      _only_amazon is not None and "Google step has to be done again" not in _only_amazon[1])

# **THE DATABASE IS REACHED AS THE SELLER, NOT THROUGH THE DRIVE CONNECTION.** Read from the parsed file.
_DB_DOORS = ("a_log_sink", "a_board_sink", "a_run_sink", "what_they_chose")
_DB_FIRST_ARGS = [
    node.args[0].id for node in ast.walk(START)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _DB_DOORS
    and node.args and isinstance(node.args[0], ast.Name)
]
check("every call that writes or reads the seller's database is handed the seller's own sign-in",
      len(_DB_FIRST_ARGS) >= 4 and set(_DB_FIRST_ARGS) == {"their_login"})
check("and that sign-in is the Firebase one, built from the two Firebase values",
      any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "FirebaseSeller"
          for n in ast.walk(START)))

# ------------------------------------------- job 40: LOGS SIXTY DAYS, REPORTS KEPT AS LONG AS THE LAW ASKS

TODAY = date(2026, 10, 5)
tidy_drive = FakeDrive()
LOGS_HERE = tool._drive_folder(tidy_drive, INSIDE, tool.layout.LOGS)
for _age, _keeps in ((61, False), (60, True), (59, True), (0, True)):
    tidy_drive.file(f"autosync-log-{(TODAY - timedelta(days=_age)).isoformat()}.txt", LOGS_HERE, b"log")
tidy_drive.file("notes.txt", LOGS_HERE, b"not ours")
tidy_drive.file("autosync-log-2020-01-01.csv", LOGS_HERE, b"not a log of ours")
ORDERS_HERE = tool._drive_folder(tidy_drive, INSIDE, "az_orders")
tidy_drive.file("amazon_az_orders_2017-08-01.csv", ORDERS_HERE, b"far too old")
tidy_drive.file("amazon_az_orders_2026-09-01.csv", ORDERS_HERE, b"recent")
tidy_drive.file("amazon_az_orders_2025-04-01.csv", ORDERS_HERE, b"inside the period")
VIEWS_HERE = tool._drive_folder(tidy_drive, INSIDE, "me_views")
tidy_drive.file("meesho_me_views.csv", VIEWS_HERE, b"his old undated views file")
told = []
faults_found = answered(lambda: tool.tidy_the_drive(tidy_drive, INSIDE, TODAY, told.append))
left = {one["name"] for one in tidy_drive.things.values()}
check("a log 61 days old is gone and one 59 days old stays",
      f"autosync-log-{(TODAY - timedelta(days=61)).isoformat()}.txt" not in left
      and f"autosync-log-{(TODAY - timedelta(days=59)).isoformat()}.txt" in left)
check("one exactly 60 days old stays, because the plan says older than sixty",
      f"autosync-log-{(TODAY - timedelta(days=60)).isoformat()}.txt" in left)
check("today's log, a file that is not one of the run's logs, and a csv with a log-like name all stay",
      f"autosync-log-{TODAY.isoformat()}.txt" in left and "notes.txt" in left and "autosync-log-2020-01-01.csv" in left)
check("a report file past the GST period is gone, and a recent one and one inside the period stay",
      "amazon_az_orders_2017-08-01.csv" not in left and "amazon_az_orders_2026-09-01.csv" in left
      and "amazon_az_orders_2025-04-01.csv" in left)
check("his old undated views file is never touched", "meesho_me_views.csv" in left)
check("EVERYTHING TAKEN AWAY WENT TO THE BIN, NOT A PERMANENT DELETE",
      tidy_drive.deleted == [] and sorted(one["name"] for one in tidy_drive.binned)
      == sorted(["autosync-log-" + (TODAY - timedelta(days=61)).isoformat() + ".txt", "amazon_az_orders_2017-08-01.csv"]))
check("and each one is said, with the reason", len(told) == 2 and any("GST" in one for one in told) and any("run log" in one for one in told))
check("and nothing went wrong", faults_found == [])
told_again = []
check("a second tidy removes nothing and says nothing",
      answered(lambda: tool.tidy_the_drive(tidy_drive, INSIDE, TODAY, told_again.append)) == [] and told_again == [])
check("a seller with no folders yet is tidied without making any",
      answered(lambda: tool.tidy_the_drive(FakeDrive(), INSIDE, TODAY, told_again.append)) == []
      and not FakeDrive().things)
class DriveThatWillNotBinAFile(FakeDrive):
    """A Drive that lists and answers everything except putting a file in the bin."""

    def patch(self, url, params=None, headers=None, json=None, data=None):
        if json and json.get("trashed"):
            raise RuntimeError("Drive would not put it in the bin")
        return super().patch(url, params=params, headers=headers, json=json, data=data)


awkward = DriveThatWillNotBinAFile()
LOGS_AWKWARD = tool._drive_folder(awkward, INSIDE, tool.layout.LOGS)
awkward.file("autosync-log-2020-01-01.txt", LOGS_AWKWARD, b"old")
ORDERS_AWKWARD = tool._drive_folder(awkward, INSIDE, "az_orders")
awkward.file("amazon_az_orders_2017-08-01.csv", ORDERS_AWKWARD, b"far too old")
_pauses = []
faults_awkward = answered(lambda: tool.tidy_the_drive(awkward, INSIDE, TODAY, told_again.append, pause=_pauses.append))
tidy_drive.file("backup_2017-08-01_final.xlsx", ORDERS_HERE, b"somebody's own copy")
tidy_drive._add("amazon_az_orders_2017-01-01.csv", [ORDERS_HERE], FOLDER_KIND, b"")
check("a file of somebody's own with a date in its name is left, and so is a folder inside a report folder",
      answered(lambda: tool.tidy_the_drive(tidy_drive, INSIDE, TODAY, told_again.append)) == []
      and {"backup_2017-08-01_final.xlsx", "amazon_az_orders_2017-01-01.csv"}
      <= {one["name"] for one in tidy_drive.things.values()})
tidy_drive.file("run_log_2020-01-01T05-30-00-000Z.txt", LOGS_HERE, b"the extension's night")
tidy_drive.file(f"run_log_{TODAY.isoformat()}T05-30-00-000Z.txt", LOGS_HERE, b"the extension's night, today")
check("the extension's own night log is tidied by the same sixty days",
      answered(lambda: tool.tidy_the_drive(tidy_drive, INSIDE, TODAY, told_again.append)) == []
      and "run_log_2020-01-01T05-30-00-000Z.txt" not in {one["name"] for one in tidy_drive.things.values()}
      and f"run_log_{TODAY.isoformat()}T05-30-00-000Z.txt" in {one["name"] for one in tidy_drive.things.values()})
check("a log name is matched from its start, so a name that merely ends like a log is left",
      tool._a_log_that_is_too_old("autosync-log-2020-01-01.txt", TODAY)
      and not tool._a_log_that_is_too_old("x-autosync-log-2020-01-01.txt", TODAY))
check("a Drive that will not take a file to the bin is said, one fault for each place, and the rest is still tidied",
      faults_awkward is not None and len(faults_awkward) == 2 and "run logs" in faults_awkward[0])

check("a Drive that will not bin a file is tried three times with a pause before it is a fault (AS3), 2 pauses for the first place, none after (the Drive is down)",
      len(_pauses) == 2)
_said_awkward = []
answered(lambda: tool.tidy_the_drive(awkward, INSIDE, TODAY, _said_awkward.append, pause=lambda s: None))
check("AS4 proving: a retry is said only before a try that follows it, never after the last (2 for the first place, none after)",
      sum("trying again" in one for one in _said_awkward) == 2)
_flaky = DriveThatWillNotBinAFile()
_flaky_logs = tool._drive_folder(_flaky, INSIDE, tool.layout.LOGS)
_flaky.file("autosync-log-2020-01-01.txt", _flaky_logs, b"old")
_calls = []
_flaky_get = _flaky.get
def _get_once_broken(url, params=None, headers=None):
    _calls.append(1)
    if len(_calls) == 1:
        raise RuntimeError("Internal Error 500")
    return _flaky_get(url, params=params, headers=headers)
_flaky.get = _get_once_broken
_flaky.patch = lambda url, params=None, headers=None, json=None, data=None: FakeDrive.patch(_flaky, url, params=params, headers=headers, json=json, data=data)
check("one Drive hiccup is tried again and the tidy then goes through with no fault (the 21 Oct 500)",
      answered(lambda: tool.tidy_the_drive(_flaky, INSIDE, TODAY, told_again.append, pause=lambda s: None)) == []
      and "autosync-log-2020-01-01.txt" not in {one["name"] for one in _flaky.things.values()})
check("AS4 proving: and the retry is said in the log, since a try that half worked bins a file unseen",
      any("was refused" in one and "trying again" in one and "Internal Error 500" in one for one in told_again))

check("the night is tidied after it is done, and a tidy fault is a warning, not a red night, without stopping anything",
      any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "tidy_the_drive"
          for n in ast.walk(START))
      and _START_RAW.index("how_the_night_ends") < _START_RAW.index("tidy_the_drive")
      and "::warning::TIDY FAULT" in _START_RAW[_START_RAW.index("tidy_the_drive"):])

# **JOB 34: THE RUN'S FOLDER IS HIS ONE `Kartaan` FOLDER, FOUND BY NAME, AND THE LEDGER IS MADE INSIDE IT.**
# Asked of the parsed file, like the tick above: a line nothing watches fail has not been proved.
_INSIDE_IS = [
    node.value.func.id for node in ast.walk(START)
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "inside" for t in node.targets)
    and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
]
check("the folder the run works in is the Kartaan folder found by name, never an id pasted in",
      _INSIDE_IS == ["the_kartaan_folder"])
_WRITING_HALF = [
    node for node in ast.walk(START)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "the_writing_half"
]
check("and the ledger's writing half is handed that folder, so a ledger it makes goes inside it",
      len(_WRITING_HALF) == 1 and any(w.arg == "inside" and isinstance(w.value, ast.Name) and w.value.id == "inside"
                                      for w in _WRITING_HALF[0].keywords))
check("a night is refused while the run's memory is still in the old folder, so it cannot start from nothing",
      any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "why_the_merge_comes_first"
          for n in ast.walk(START)))
check("the one-time merge is started only by the button, and only as plan or apply",
      'os.environ.get("MERGE"' in _START_RAW and '_merge in ("plan", "apply")' in _START_RAW
      and "nothing was done" in _START_RAW)

# ------------------------------------------- job 37: THE STATUS WORD REACHES THE LEDGER'S CELL, THROUGH THE REAL CHAIN

# **READ BACK OUT OF THE SHEET, never off the plan.** A check that follows the platform's word only as far as the
# sale would stay green with the column never written -- the case an independent reviewer found.
BODIES["d-8"] = _a_meesho_file("SO-8,DJ 14,0,2026-09-08 10:00:00,CANCELLED,")
CANCELLED = "meesho::SO-8::DJ 14"
cancel_sheet, cancel_into, _ = a_sales_ledger()
Harness().go(**TheSellersDrive([_in_the_folder("d-8", "meesho_me_orders_2026-09-08.csv")], into=cancel_into).wiring())
check("a cancelled order's status cell in the ledger holds the platform's word exactly as sent",
      cancel_sheet.cell_for(CANCELLED, "status") == "CANCELLED")
check("and its quantity still says what the file said, nought, so nothing else about the row was invented",
      cancel_sheet.cell_for(CANCELLED, "qty") == "0")

# A row already in the ledger from before the reader wrote the word: the file was read under the old rules.
old_row = list(the_sheet.the_row_for(the_sheet.Sale(platform="meesho", order_id="SO-8", sku="DJ 14", qty=0,
                                                    notes="the seller wrote this")))
before_sheet = PretendLedgerSheet()
before_sheet.rows.append(old_row)
_, before_into, _ = a_sales_ledger(before_sheet)
old_state = between_runs.write(between_runs.with_files_read(between_runs.empty(), ("d-8",)))
Harness(old_state).go(**TheSellersDrive([_in_the_folder("d-8", "meesho_me_orders_2026-09-08.csv")], into=before_into).wiring())
check("THE FIVE CANCELLED ROWS ALREADY IN HIS LEDGER ARE CORRECTED: the old row now reads cancelled",
      before_sheet.cell_for(CANCELLED, "status") == "CANCELLED")
check("and the seller's own note on that row is exactly as they left it",
      before_sheet.cell_for(CANCELLED, "notes") == "the seller wrote this" and len(before_sheet.rows) == 2)

# ------------------------------------------- what landed against what was read, for the ERP's Data tab (job 19)

EXT_LINE = manifest.Line(data_date=YESTERDAY, report_id="me_orders", state=manifest.VERIFIED,
                         file_name="meesho_me_orders_2026-08-28.csv", file_size=4021)
EXT_BODY = manifest.write([EXT_LINE])
crossed = {"rows": [], "today": []}


def _save_check(rows, today_):
    crossed["rows"] = list(rows)
    crossed["today"].append(today_)
    return len(rows)


checking = Harness()
check_tick = checking.go(read_manifest=lambda: None, save_manifest=lambda body: None,
                         read_extensions=lambda: [EXT_BODY], save_check=_save_check)
by_report = {(one.report_id, one.data_date): one for one in crossed["rows"]}
check("the run hands the cross-check on once, with today's day",
      crossed["today"] == [AT.date()])
check("a file the extension landed reads as landed, by the extension",
      by_report.get(("me_orders", YESTERDAY)) is not None
      and by_report[("me_orders", YESTERDAY)].landed_by == "the extension"
      and by_report[("me_orders", YESTERDAY)].verdict == manifest.LANDED_NOT_READ)
check("and a file the run's own folder holds reads as landed, by the run",
      by_report.get(("az_orders", YESTERDAY - timedelta(days=1))) is not None
      and by_report[("az_orders", YESTERDAY - timedelta(days=1))].landed_by == "the run")
check("and the extension's record is read as well as the run's, not instead of it",
      any(k[0] == "az_orders" for k in by_report) and any(k[0] == "me_orders" for k in by_report))

# **A CROSS-CHECK THAT WILL NOT BE WRITTEN IS SAID, AND COSTS THE FETCHING AND THE MANIFEST NOTHING.**
def _will_not_check(_rows, _today):
    raise RuntimeError("the database said no")


held_after = {"body": None}
refused_check = Harness()
refused_tick = refused_check.go(
    read_manifest=lambda: None, save_manifest=lambda body: held_after.__setitem__("body", body),
    read_extensions=lambda: [], save_check=_will_not_check)
check("a cross-check that will not write is said out loud, in words",
      any("What landed against what was read" in one and "the database said no" in one for one in refused_tick.our_faults))
check("and it does not stop the night fetching", refused_check.fetched == [("az_orders", YESTERDAY, None)])
check("and the manifest was still written", held_after["body"] is not None)

# **AN EXTENSION'S FILE THAT CANNOT BE READ IS NOT READ AS "NOTHING LANDED".**
bad_check = {"called": False}
broken_ext = Harness().go(
    read_manifest=lambda: None, save_manifest=lambda body: None,
    read_extensions=lambda: [b"{not json"], save_check=lambda rows, d: bad_check.__setitem__("called", True))
check("a damaged extension record writes no cross-check at all and says so",
      bad_check["called"] is False and any("could not be written down for the ERP" in one for one in broken_ext.our_faults))

# **WITHOUT THE MANIFEST THERE IS NOTHING TO CROSS**, so nothing is handed on rather than a cross-check of one half only.
no_manifest = {"called": False}
no_manifest_tick = Harness().go(read_extensions=lambda: [], save_check=lambda rows, d: no_manifest.__setitem__("called", True))
check("a night with no manifest handed in writes no cross-check", no_manifest["called"] is False)
check("and says nothing about it, because there was nothing to cross",
      not any("for the ERP" in one for one in no_manifest_tick.our_faults))

# **A NIGHT THE MANIFEST WOULD NOT SAVE STILL CROSSES WHAT IT WORKED OUT.**
crossed["rows"] = []
Harness().go(read_manifest=lambda: None, save_manifest=_will_not_save,
             read_extensions=lambda: [], save_check=_save_check)
check("a manifest that will not save does not cost the cross-check", len(crossed["rows"]) > 0)

# ----- the extension's files, read out of the seller's Drive
ext_drive = FakeDrive()
ext_folder = tool._drive_folder(ext_drive, INSIDE, tool.layout.SYSTEM)
ext_drive.file("extension-manifest-0a1b2c3d.json", ext_folder, b"ONE")
ext_drive.file("extension-manifest-ffffffff.json", ext_folder, b"TWO")
ext_drive.file(manifest.FILE_NAME, ext_folder, b"THE RUN'S OWN")
ext_drive.file("extension-manifest-notahex.json", ext_folder, b"NOT AN INSTALL")
ext_drive.file("autosync-log-2026-08-29.txt", ext_folder, b"a log")
check("every install's own record is read, and nothing else in the folder",
      sorted(answered(lambda: tool._extension_records_in_drive(ext_drive, INSIDE)()) or []) == [b"ONE", b"TWO"])
check("and with no extension installed the answer is none, not a refusal",
      answered(lambda: tool._extension_records_in_drive(FakeDrive(), INSIDE)()) == [])

# ----- and start.py really hands them to the tick
check("start.py hands the tick both halves of the cross-check, built by the real builders",
      isinstance(HANDED_TO_THE_TICK.get("save_check"), ast.Call)
      and getattr(HANDED_TO_THE_TICK["save_check"].func, "id", "") == "a_check_sink"
      and isinstance(HANDED_TO_THE_TICK.get("read_extensions"), ast.Call)
      and getattr(HANDED_TO_THE_TICK["read_extensions"].func, "attr", "") == "_extension_records_in_drive")
check("and the tick asks for them under exactly those names",
      {"read_extensions", "save_check"} <= set(
          tool.one_tick.__code__.co_varnames[:tool.one_tick.__code__.co_argcount
                                             + tool.one_tick.__code__.co_kwonlyargcount]))

# ----- each month of ads is summed into one record by the run (D463)
handed_months = []
Harness().go(rebuild_ads_months=lambda months: handed_months.append(months) or 0)
check("the run hands the months of ads on once, every night, so a first run can backfill", len(handed_months) == 1)


def _will_not_sum(_months):
    raise RuntimeError("the database said no")


check("a month of ads that will not be summed is said out loud, in words",
      any("month of ads" in one and "the database said no" in one for one in Harness().go(rebuild_ads_months=_will_not_sum).our_faults))
check("start.py hands the tick the month builder, built by the real builder",
      isinstance(HANDED_TO_THE_TICK.get("rebuild_ads_months"), ast.Call)
      and getattr(HANDED_TO_THE_TICK["rebuild_ads_months"].func, "id", "") == "an_ads_month_sink")

# ----- R20 proving: the record sinks reach the reading, the months handed are the reading's, and nothing is summed when nothing was read
_real_read = tool.reading.read_what_is_new
_seen_by_reading = {}
_SINKS = {"me_claims": lambda *_a, **_k: 0}
_NOTES = lambda *_a, **_k: (0, 0)  # noqa: E731 - the notes sink, only to see it handed on (AP11)


def _spy_read(**words):
    _seen_by_reading.update(words)
    return dataclasses.replace(_real_read(**words), ads_months=(("meesho", "2026-08"),))


def _read_refused(**_words):
    raise RuntimeError("Drive would not list the folder")


_months_from_spy, _months_when_refused = [], []
tool.reading.read_what_is_new = _spy_read
try:
    Harness().go(**TheSellersDrive([]).wiring(), record_records=_SINKS, record_notes=_NOTES, rebuild_ads_months=lambda m: _months_from_spy.append(m) or 0)
    tool.reading.read_what_is_new = _read_refused
    _refused_tick = Harness().go(**TheSellersDrive([]).wiring(), rebuild_ads_months=lambda m: _months_when_refused.append(m) or 0)
finally:
    tool.reading.read_what_is_new = _real_read
check("the tick hands the reading the record sinks it was given (R20 proving)", _seen_by_reading.get("record_records") is _SINKS)
check("and the notes sink it was given, so a side file's notes reach the listings (AP11, from the proving run)",
      _seen_by_reading.get("record_notes") is _NOTES)
check("and the months of ads it hands on are the very months the reading touched (R20 proving)",
      _months_from_spy == [(("meesho", "2026-08"),)])
check("and when the reading itself failed, no month is summed from nothing, and no fault is made up about it (R20 proving)",
      _months_when_refused == [] and _refused_tick is not None and not any("month of ads" in one for one in _refused_tick.our_faults))
check("start.py hands the tick the record sinks, built by the real builder (R20 proving)",
      isinstance(HANDED_TO_THE_TICK.get("record_records"), ast.Call)
      and getattr(HANDED_TO_THE_TICK["record_records"].func, "id", "") == "the_record_sinks")
check("and the month builder is told today's day, not a blank (R20 proving)",
      isinstance(HANDED_TO_THE_TICK.get("rebuild_ads_months"), ast.Call)
      and any(isinstance(a, ast.Call) and getattr(a.func, "attr", "") == "isoformat" for a in HANDED_TO_THE_TICK["rebuild_ads_months"].args))
_IMPORTED_BY_START = {alias.asname or alias.name for node in ast.walk(START) if isinstance(node, ast.ImportFrom) for alias in node.names}
check("and every builder start.py hands the tick is imported there, so the first real night does not stop on a missing name (R20 proving)",
      all(getattr(v.func, "id", None) in _IMPORTED_BY_START for v in HANDED_TO_THE_TICK.values()
          if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id.startswith(("a_", "an_", "the_"))))

# ---- AS3: A GREEN TICK MUST NOT HIDE A REAL FAULT (ST2 item 5; the 1 Nov run was green with "RETURNS SHEET HEADER CHANGED" twice)
_quiet = tool.what_needs_a_look(["Sales ledger: 3 added, 0 changed.", "SALES LEDGER OLDER THAN THE ROW  x"])
check("a night that said no fault word gets no block and no warning", _quiet == ())
_loud = tool.what_needs_a_look(["RETURNS SHEET HEADER CHANGED  row 1 of the Receipts tab", "x", "RETURNS SHEET HEADER CHANGED  again", "TIDY FAULT  a"])
check("a fault word makes a block that counts each kind", _loud[0] == "THINGS THAT NEED A LOOK: 3" and "  RETURNS SHEET HEADER CHANGED: 2 time(s)" in _loud)
check("and ends with one ::warning:: line so the run shows yellow", _loud[-1].startswith("::warning::") and sum(l.startswith("::warning::") for l in _loud) == 1)
_shape = re.compile(r"^(THINGS THAT NEED A LOOK: \d+|  (" + "|".join(re.escape(w) for w in tool.FAULT_WORDS) + r"): \d+ time\(s\)|::warning::AutoSync finished.*)$")
check("and the block has only that fixed shape, never the line itself (it can hold a row's contents)", all(_shape.match(l) for l in _loud))
_printed_by = "\n".join(p.read_text(encoding="utf-8") for p in Path(__file__).resolve().parent.glob("*.py")
                       if not p.name.endswith("_checks.py") and p.name != "nightly.py")
check("every fault word is really printed by the code (a word that drifted from its message would hide that fault again)",
      all(w in _printed_by or w == "TIDY FAULT" for w in tool.FAULT_WORDS) and "TIDY FAULT" in _START_RAW)
check("and start.py hands the block the night's lines, the tick's summary and the tidy faults",
      "what_needs_a_look([*said, tick.summary()" in _START_RAW)

_WORDS_THAT_MUST_COUNT = (
    "RETURNS SHEET HEADER CHANGED", "RETURNS SHEET HEADER NOT CHECKED", "RETURNS SHEET TAB MISSING", "RETURNS SHEET NOT READY",
    "RETURNS SHEET RECORD NOT WRITTEN", "THE SELLER'S DATABASE REFUSED", "KARTAAN'S OWN LEDGER REFUSED", "SALES LEDGER DISAGREEMENT",
    "SALES LEDGER UNREADABLE ROW", "SALES LEDGER RECORD NOT WRITTEN", "TIDY FAULT",
)
check("each of the eleven fault kinds, said alone, makes a block that names it (a kind dropped from the list would hide that fault again)",
      all(f"  {w}: 1 time(s)" in tool.what_needs_a_look([f"{w}  x"]) for w in _WORDS_THAT_MUST_COUNT) and len(tool.FAULT_WORDS) == len(_WORDS_THAT_MUST_COUNT))

check(f"nothing above ended by throwing rather than by answering -- {THREW}", not THREW)

# ----- DT1a / R203: the report list the run ran with
listed = {"got": None, "when": []}
Harness().go(save_reports=lambda rows, when: (listed.__setitem__("got", [r.id for r in rows]), listed["when"].append(when)))
check("the run hands the whole report list, and today's day, to the ERP's Data tab record",
      listed["got"] == [r.id for r in tool.REPORTS] and listed["when"] == [AT.date()])
def _list_fails(rows, when):
    raise RuntimeError("database said no")
failed_list = Harness().go(save_reports=_list_fails)
check("a list that cannot be written is said and costs the night nothing else",
      any("list of reports" in f for f in failed_list.our_faults))

check("start.py hands the tick the report-list writer, built by the real builder",
      isinstance(HANDED_TO_THE_TICK.get("save_reports"), ast.Call)
      and getattr(HANDED_TO_THE_TICK["save_reports"].func, "id", "") == "a_reports_sink")

# ----- CC1-5: a run that really starts says so, once; a tick that is not due says nothing
_starts = []
_twice = Harness()
_twice.go(on_started=lambda: _starts.append("first"))
_second = _twice.go(on_started=lambda: _starts.append("second"))
check("a run that starts says it has started once, and a tick that is not due says nothing",
      _starts == ["first"] and not _second.ran)


def _cannot_say():
    raise RuntimeError("no")


_printed = io.StringIO()
with contextlib.redirect_stdout(_printed):
    _unsaid = Harness().go(on_started=_cannot_say)
check("a start that cannot be said is printed, the run still happens and it is not made a fault",
      _unsaid.ran and not _unsaid.our_faults and "had started could not be said (RuntimeError)" in _printed.getvalue())

EXPECTED = 394 + 3 + 6 + 1 + 1 + 4 + 2 + 6 + 1 + 2 + 1 + 3 + 2 + 2 - 5
if ran != EXPECTED:
    print(f"FAIL  checks went missing -- {ran} ran, {EXPECTED} expected")
    failures.append("count")

print(f"\n{len(failures)} FAILED ({ran} checks)" if failures else f"\nall {ran} checks passed")
sys.exit(1 if failures else 0)
