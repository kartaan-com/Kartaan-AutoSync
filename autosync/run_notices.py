"""Scheduled CI notices for Kartaan; sending never changes the job result."""

import json
from pathlib import Path

TELL_ADDRESS = "https://api.kartaan.com/tell"
ENDED_ADDRESS = "https://api.kartaan.com/run-ended"
NOTE_NAME = "kartaan-run.json"
NO_PASS = "Kartaan was not told about this run: there is no run pass (KARTAAN_RUN_PASS) in this repository."
STARTED_TEXT = "AutoSync has started fetching."

def _secret(env):
    value = env.get("KARTAAN_RUN_PASS")
    return value.strip() if isinstance(value, str) else ""

def read_note(env):
    temp = env.get("RUNNER_TEMP")
    if not temp: return {}
    try:
        value = json.loads((Path(temp) / NOTE_NAME).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except Exception as exc:
        print(f"The run's note could not be read ({type(exc).__name__}).")
        return {}
    return value if isinstance(value, dict) else {}

def note(env, **what):
    temp = env.get("RUNNER_TEMP")
    if not temp: return
    try:
        data = read_note(env)
        data.update(what)
        (Path(temp) / NOTE_NAME).write_text(json.dumps(data), encoding="utf-8")
    except Exception as exc:
        print(f"The run's note could not be written ({type(exc).__name__}).")

def note_the_tick(env, tick, by_hand):
    if tick.ran:
        happened = tick.happened
        landed, failed = ((), ()) if happened is None else (happened.landed, happened.failed)
        what = tick.what_was_read
        reads = () if what is None else what.reads
        note(env, state="ran", fetched=len(set(landed)), failed=list(dict.fromkeys(failed)), read=len(reads))
    elif tick.our_faults or by_hand:
        note(env, state="stopped")
    else:
        note(env, state="not_due")

def _words(report_id):
    prefix, _, rest = report_id.partition("_")
    prefix = {"az": "Amazon", "fk": "Flipkart", "me": "Meesho"}.get(prefix, prefix)
    rest = rest.replace("_", " ")
    return prefix + (" " + rest if rest else "")

def _tell(env, secret, kind, step, text):
    return {"source": "autosync", "kind": kind,
            "id": f"run-{env.get('GITHUB_RUN_ID','')}-{env.get('GITHUB_RUN_ATTEMPT','')}-{step}",
            "facts": json.dumps({"text": text}), "pass": secret}

def _send(secret, post, say, address, form):
    try:
        status, body = post(address, form)
    except Exception as exc:
        say(f"Kartaan was not told ({address}): {type(exc).__name__}.")
        return
    if isinstance(body, dict) and body.get("queued") is True: return
    why = body["said"] if isinstance(body, dict) and isinstance(body.get("said"), str) else f"status {status}"
    say(f"Kartaan was not told ({address}): {why}.".replace(secret, ""))

def started(env, post, say):
    note(env, state="started")
    secret = _secret(env)
    if not secret:
        say(NO_PASS)
        return
    _send(secret, post, say, TELL_ADDRESS, _tell(env, secret, "run", "started", STARTED_TEXT))

def ended(env, post, say):
    n = read_note(env)
    state = n.get("state")
    job = env.get("JOB_STATUS")
    setup = env.get("SET_UP")
    if state == "not_due" and job != "failure": return
    if job == "cancelled":
        outcome, because, kind = "red", "timed_out", "problem"
        text = "AutoSync was stopped before it finished (cancelled, or it ran past its hour)."
    elif job == "failure" and setup == "false":
        outcome, because, kind = "red", "not_ready", "problem"
        text = "AutoSync could not run: it is not set up to fetch yet."
    elif state == "stopped":
        outcome, because, kind = "red", "other", "problem"
        text = "AutoSync stopped before fetching. The reason is in the run log on GitHub."
    elif job == "failure" and n.get("because") == "google_refused":
        outcome, because, kind = "red", "google_refused", "problem"
        text = "AutoSync FAILED. Google permission is gone: press Allow Google in Kartaan."
    elif job == "failure":
        outcome, because, kind = "red", "other", "problem"
        text = "AutoSync FAILED. The reason is in the run log on GitHub."
    elif state == "ran":
        fetched, read = n.get("fetched", 0), n.get("read", 0)
        failed = n.get("failed", []) or []
        outcome, because, kind = "green", "", "run"
        text = f"AutoSync finished: {fetched} fetched, {read} files read."
        if failed:
            names = ", ".join(_words(x) for x in failed[:6])
            if len(failed) > 6: names += f" and {len(failed) - 6} more"
            text += " Not fetched: " + names + "."
    else:
        if state == "started":
            say("How this run ended was not recorded, so Kartaan was not told.")
        return
    secret = _secret(env)
    if not secret:
        say(NO_PASS)
        return
    form = {"pass": secret, "outcome": outcome, "fetched": str(n.get("fetched", 0)),
            "read": str(n.get("read", 0)), "because": because}
    _send(secret, post, say, ENDED_ADDRESS, form)
    _send(secret, post, say, TELL_ADDRESS, _tell(env, secret, kind, "ended", text))

if __name__ == "__main__":  # pragma: no cover
    import os, sys
    from may_fetch import the_real_post
    ended(os.environ, the_real_post, print)
    sys.exit(0)
