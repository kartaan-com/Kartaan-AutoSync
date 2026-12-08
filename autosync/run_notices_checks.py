"""Checks for telling Kartaan that a run started and how it ended (CC1-5).

**NOTHING HERE TOUCHES A NETWORK.** The call is a stand-in handed in. What is checked: a run that is not due says
nothing; a run that starts says so; every ending says the right thing at both doors; no pass, a refusal or a dead
network costs the run nothing; the pass is never printed or put in an address; and the workflow and `start.py` really
call it.

Run: python autosync/run_notices_checks.py
"""

import ast
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_notices as tool  # noqa: E402

ran = 0
failures = []


def check(name, passed):
    global ran
    ran += 1
    print(f"{'PASS' if passed else 'FAIL'}  {name}")
    if not passed:
        failures.append(name)


THE_PASS = "pass-SECRET-7f3a91"
TEMP = Path(tempfile.mkdtemp())


class Server:
    def __init__(self, status=202, body=None, raises=None):
        self.asked, self.status, self.raises = [], status, raises
        self.body = {"queued": True, "said": "Taken."} if body is None else body

    def __call__(self, address, form):
        self.asked.append((address, dict(form)))
        if self.raises:
            raise self.raises
        return self.status, self.body


def an_env(name, **more):
    folder = TEMP / name
    folder.mkdir(exist_ok=True)
    return {"RUNNER_TEMP": str(folder), "KARTAAN_RUN_PASS": THE_PASS, "GITHUB_RUN_ID": "88", "GITHUB_RUN_ATTEMPT": "2",
            **more}


def a_tick(ran_=True, landed=(), failed=(), reads=(), faults=()):
    return SimpleNamespace(ran=ran_, our_faults=tuple(faults),
                           happened=SimpleNamespace(landed=tuple(landed), failed=tuple(failed)) if ran_ else None,
                           what_was_read=SimpleNamespace(reads=tuple(reads)) if ran_ else None)


def facts(form):
    return json.loads(form["facts"])["text"]


def printed_by(doing):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        doing()
    return out.getvalue()


def an_end(name, job, note=None, set_up="true", **more):
    env = an_env(name, JOB_STATUS=job, SET_UP=set_up, **more)
    if note is not None:
        tool.note(env, **note)
    server, said = Server(), []
    tool.ended(env, server, said.append)
    return server, said


def told(server):
    """The `/tell` form, or None."""
    return next((form for address, form in server.asked if address == tool.TELL_ADDRESS), None)


def recorded(server):
    return next((form for address, form in server.asked if address == tool.ENDED_ADDRESS), None)


check("the two doors are the Server's own", tool.TELL_ADDRESS == "https://api.kartaan.com/tell"
      and tool.ENDED_ADDRESS == "https://api.kartaan.com/run-ended")

# ---------------------------------------------------------------- the start
env = an_env("start")
server, said = Server(), []
tool.started(env, server, said.append)
form = told(server)
check("a run that starts tells the centre once", len(server.asked) == 1 and form is not None)
check("as AutoSync, a `run` message, proved by the pass",
      form["source"] == "autosync" and form["kind"] == "run" and form["pass"] == THE_PASS)
check("with an id that is the same run and attempt's start", form["id"] == "run-88-2-started")
check("saying it started", facts(form) == "AutoSync has started fetching.")
check("and it is noted for the end", tool.read_note(env) == {"state": "started"})

# ---------------------------------------------------------------- noting what the tick came to
env = an_env("ran")
tool.note_the_tick(env, a_tick(landed=["az_orders", "az_returns"], failed=["az_settlement"], reads=[1, 2, 3]), False)
check("a run is noted with what it fetched, what it did not and what it read",
      tool.read_note(env) == {"state": "ran", "fetched": 2, "failed": ["az_settlement"], "read": 3})
env = an_env("not-due")
tool.note_the_tick(env, a_tick(ran_=False), False)
check("a tick that is not due is noted as not due", tool.read_note(env) == {"state": "not_due"})
env = an_env("stopped")
tool.note_the_tick(env, a_tick(ran_=False, faults=["the hour could not be read"]), False)
check("a tick stopped by our own fault is noted as stopped, with none of its words",
      tool.read_note(env) == {"state": "stopped"})
env = an_env("by-hand")
tool.note_the_tick(env, a_tick(ran_=False), True)
check("a run asked for by hand that did not start is stopped too", tool.read_note(env) == {"state": "stopped"})
env = an_env("no-read")
tool.note_the_tick(env, SimpleNamespace(ran=True, our_faults=(), happened=None, what_was_read=None), False)
check("a run with nothing to count is noted as nought",
      tool.read_note(env) == {"state": "ran", "fetched": 0, "failed": [], "read": 0})

# ---------------------------------------------------------------- the endings
RAN = {"state": "ran", "fetched": 5, "failed": [], "read": 7}
server, said = an_end("quiet-1", "success", {"state": "not_due"})
check("a tick that was not due says nothing at the end", server.asked == [])
server, said = an_end("quiet-2", "success")
check("a green job with no note says nothing (merge, or Kartaan said no)", server.asked == [])

server, said = an_end("green", "success", RAN)
check("a green run is recorded as green with its counts",
      recorded(server) == {"pass": THE_PASS, "outcome": "green", "fetched": "5", "read": "7", "because": ""})
check("and told as a `run` message with its counts",
      told(server)["kind"] == "run" and facts(told(server)) == "AutoSync finished: 5 fetched, 7 files read.")
check("with an id that is this run and attempt's end", told(server)["id"] == "run-88-2-ended")
check("the record goes first", server.asked[0][0] == tool.ENDED_ADDRESS)

server, said = an_end("green-short", "success",
                      {**RAN, "failed": ["az_settlement", "fk_orders", "me_views", "az_a", "az_b", "az_c", "az_d"]})
check("reports that did not come are named in plain words, six at most",
      facts(told(server)) == "AutoSync finished: 5 fetched, 7 files read. Not fetched: Amazon settlement, "
      "Flipkart orders, Meesho views, Amazon a, Amazon b, Amazon c and 1 more.")

server, said = an_end("red", "failure", RAN)
check("a red run is recorded red, because other", recorded(server)["outcome"] == "red"
      and recorded(server)["because"] == "other" and recorded(server)["fetched"] == "5")
check("and told as a problem", told(server)["kind"] == "problem"
      and facts(told(server)) == "AutoSync FAILED. The reason is in the run log on GitHub.")

server, said = an_end("early", "failure")
check("a failure before Python noted anything is still told",
      recorded(server)["outcome"] == "red" and facts(told(server)).startswith("AutoSync FAILED."))

server, said = an_end("setup", "failure", set_up="false")
check("a repository that is not set up says so", recorded(server)["because"] == "not_ready"
      and facts(told(server)) == "AutoSync could not run: it is not set up to fetch yet.")

server, said = an_end("google", "failure", {"because": "google_refused"})
check("a Google permission that is gone says what to press",
      recorded(server)["because"] == "google_refused"
      and facts(told(server)) == "AutoSync FAILED. Google permission is gone: press Allow Google in Kartaan.")

server, said = an_end("cancel", "cancelled", {"state": "started"})
check("a cancelled or timed-out run says it was stopped before it finished",
      recorded(server)["because"] == "timed_out" and told(server)["kind"] == "problem"
      and facts(told(server)) == "AutoSync was stopped before it finished (cancelled, or it ran past its hour).")
server, said = an_end("cancel-not-due", "cancelled", {"state": "not_due"})
check("a cancel after a tick that was not due says nothing", server.asked == [])

for job in ("failure", "success"):
    server, said = an_end("stop-" + job, job, {"state": "stopped"})
    check(f"a run stopped early ({job}) is told as a problem and recorded red",
          recorded(server)["outcome"] == "red" and told(server)["kind"] == "problem"
          and facts(told(server)) == "AutoSync stopped before fetching. The reason is in the run log on GitHub.")

server, said = an_end("long-name", "success", {**RAN, "failed": ["fk_listing_traffic"]})
check("a long report name is words, with no underscores",
      facts(told(server)).endswith(" Not fetched: Flipkart listing traffic."))
server, said = Server(), []
tool.started(an_env("taken"), server, said.append)
check("a message the Server took is not complained of", said == [] and an_end("taken-end", "success", RAN)[1] == [])

# ---------------------------------------------------------------- nothing here may cost the run anything
env = an_env("no-pass", JOB_STATUS="failure", KARTAAN_RUN_PASS="   ")
server, said = Server(), []
tool.started(env, server, said.append)
check("a start with no pass says so itself", said == [tool.NO_PASS])
tool.ended(env, server, said.append)
check("with no pass nothing is sent", server.asked == [])
check("and the end says so too", said == [tool.NO_PASS, tool.NO_PASS])
# The workflow runs the file itself. With no pass it sends nothing, so nothing here reaches a network.
done = subprocess.run([sys.executable, str(HERE / "run_notices.py")], capture_output=True, text=True, timeout=60,
                      env={**os.environ, "RUNNER_TEMP": str(TEMP), "KARTAAN_RUN_PASS": "", "JOB_STATUS": "failure"})
check("run as the workflow runs it, it says how it ended and exits green",
      done.returncode == 0 and done.stdout.strip() == tool.NO_PASS)

EVERY_LINE, DRIVEN = [], []
for name, server in (("refused", Server(403, {"queued": False, "said": "No " + THE_PASS})),
                     ("dead", Server(raises=OSError("cannot reach " + THE_PASS))),
                     ("nonsense", Server(404, body=[]))):
    env = an_env(name, JOB_STATUS="success")
    tool.note(env, **RAN)
    said = []
    try:
        tool.started(env, server, said.append)
        tool.note(env, **RAN)
        tool.ended(env, server, said.append)
        survived = True
    except Exception:  # noqa: BLE001
        survived = False
    EVERY_LINE += said
    DRIVEN.append(server)
    check(f"a {name} Server never stops the run", survived)
    check(f"a {name} Server: the second door is still tried and each miss is said",
          len(server.asked) == 3 and len(said) == 3 and all("not told" in line for line in said))
check("the pass is never printed", not any(THE_PASS in line for line in EVERY_LINE))
check("and never put in an address", not any(THE_PASS in address for server in DRIVEN for address, _ in server.asked))

check("with no RUNNER_TEMP nothing is written, nothing breaks and there is nothing to complain of",
      printed_by(lambda: tool.note({}, state="ran")) == "" and printed_by(lambda: tool.read_note({})) == ""
      and tool.read_note({}) == {})
env = an_env("damaged")
(Path(env["RUNNER_TEMP"]) / tool.NOTE_NAME).write_text("{not json", encoding="utf-8")
check("a damaged note reads as no note", tool.read_note(env) == {})
(Path(env["RUNNER_TEMP"]) / tool.NOTE_NAME).write_text("[1]", encoding="utf-8")
check("and so does one that is not an object", tool.read_note(env) == {})

# ---------------------------------------------------------------- nothing is lost in silence (review)
server, said = an_end("red-not-due", "failure", {"state": "not_due"})
check("a red job is told even when the tick was not due", told(server) is not None)
server, said = an_end("unrecorded", "success", {"state": "started"})
check("a green run whose ending was never noted is said, and nothing is sent",
      server.asked == [] and said == ["How this run ended was not recorded, so Kartaan was not told."])


check("a note that cannot be written is said",
      "could not be written (" in printed_by(lambda: tool.note({"RUNNER_TEMP": str(TEMP / "no-such" / "folder")}, a=1)))
env = an_env("damaged-said")
(Path(env["RUNNER_TEMP"]) / tool.NOTE_NAME).write_text("{not json", encoding="utf-8")
check("a damaged note is said", "could not be read (" in printed_by(lambda: tool.read_note(env)))
check("a note that is simply not there is not a complaint", printed_by(lambda: tool.read_note(an_env("none"))) == "")
env = an_env("twice")
tool.note_the_tick(env, a_tick(landed=["az_a", "az_a"], failed=["az_b", "az_c", "az_b"]), False)
check("a report fetched or missed for several days is counted and named once",
      tool.read_note(env)["fetched"] == 1 and tool.read_note(env)["failed"] == ["az_b", "az_c"])

# ---------------------------------------------------------------- it is really called
WORKFLOW = (HERE.parent / ".github" / "workflows" / "autosync.yml").read_text(encoding="utf-8")
STEP = WORKFLOW.split("- name: Tell Kartaan how the run ended", 1)[-1]
check("the workflow has the step, last, and it runs whatever happened",
      "- name: Tell Kartaan how the run ended" in WORKFLOW and "if: always() && inputs.merge == ''" in STEP
      and "- name:" not in STEP)
check("it runs this file", re.search(r"working-directory: autosync\b", STEP) and "run: python run_notices.py" in STEP)
for line in ("KARTAAN_RUN_PASS: ${{ secrets.KARTAAN_RUN_PASS }}", "JOB_STATUS: ${{ job.status }}",
             "SET_UP: ${{ steps.setup.outputs.ready }}"):
    check(f"and hands it {line.split(':')[0]}", line in STEP.partition("\n        env:\n")[2])
check("it is handed no other secret", re.findall(r"secrets\.([A-Z0-9_]+)", STEP) == ["KARTAAN_RUN_PASS"])
check("and it can never turn a green job red", "continue-on-error: true" in STEP)

START = ast.parse((HERE / "start.py").read_text(encoding="utf-8"))
MAIN = next(node for node in START.body if isinstance(node, ast.FunctionDef) and node.name == "main")
CALLED = [node.func.attr for node in ast.walk(MAIN) if isinstance(node, ast.Call)
          and isinstance(node.func, ast.Attribute) and getattr(node.func.value, "id", "") == "run_notices"]
check("start.py brings this file in", "run_notices" in [alias.name for node in START.body
                                                      if isinstance(node, ast.Import) for alias in node.names])
check("start.py notes what the tick came to", "note_the_tick" in CALLED)
SOURCE = (HERE / "start.py").read_text(encoding="utf-8")
GONE = [ast.unparse(node) for node in ast.walk(MAIN) if isinstance(node, ast.ExceptHandler)
        and getattr(node.type, "id", "") == "PermissionError"]
check("and notes a Google permission that is gone, where it is found",
      len(GONE) == 1 and "run_notices.note(os.environ, because='google_refused')" in GONE[0])
check("and tells the note whether the run was asked for by hand",
      "run_notices.note_the_tick(os.environ, tick, os.environ.get(\"EVEN_IF_NOT_DUE\", \"\").strip().lower() == \"true\")" in SOURCE)
ON_STARTED = [ast.unparse(kw.value) for node in ast.walk(MAIN) if isinstance(node, ast.Call) for kw in node.keywords
              if kw.arg == "on_started"]
check("and hands the tick the 'it has started' call, with the run's own settings and the real post",
      ON_STARTED == ["lambda: run_notices.started(os.environ, may_fetch.the_real_post, print)"])

EXPECTED = 62
if ran != EXPECTED:
    print(f"FAIL  checks went missing -- {ran} ran, {EXPECTED} expected")
    failures.append("count")
print(f"\n{len(failures)} FAILED ({ran} checks)" if failures else f"\nall {ran} checks passed")
sys.exit(1 if failures else 0)
