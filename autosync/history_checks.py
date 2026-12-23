"""Checks for `history.py`, with a stand-in Amazon and nothing connected. Run: python history_checks.py"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from datetime import date  # noqa: E402

import amazon  # noqa: E402
import history as tool  # noqa: E402
from amazon_door import Throttled  # noqa: E402

ran = 0
failures = []


def check(name, passed):
    global ran
    ran += 1
    print(f"{'PASS' if passed else 'FAIL'}  {name}")
    if not passed:
        failures.append(name)


TODAY = date(2026, 12, 14)


class Door:
    """A stand-in Amazon: every report is ready at once unless told otherwise."""

    def __init__(self, states=None, body=b"order-id\n1\n", ask_fails=(), slow=0, throttled=0):
        self.asked = []
        self.states = states or {}
        self.body = body
        self.ask_fails = ask_fails
        self.slow = slow
        self.throttled = throttled

    def ask_for(self, report_id, start, end):
        if start in self.ask_fails:
            raise RuntimeError("Amazon would not take the request (HTTP 403).")
        self.asked.append((report_id, start, end))
        return f"id-{len(self.asked)}"

    def where_it_got(self, theirs):
        if self.throttled:
            self.throttled -= 1
            raise Throttled("slow down")
        if self.slow:
            self.slow -= 1
            return amazon.WhereItGot(amazon.WAITING, None, "still building")
        state = self.states.get(theirs, amazon.READY)
        return amazon.WhereItGot(state, "doc" if state == amazon.READY else None, f"state {state}")

    def download(self, document_id):
        return self.body


def a_run(door, asked):
    said, put, slept = [], [], []
    code = tool.run(door, lambda *one: put.append(one), said.append, slept.append, asked, TODAY)
    return code, said, put, slept


# The span he owes: 1 Jan to 25 Aug, then 1 and 3 to 18 Sep.
door = Door()
code, said, put, slept = a_run(door, "2026-01-01:2026-08-25, 2026-09-01,2026-09-03:2026-09-18")
orders = [one for one in door.asked if one[0] == "az_orders"]
returns = [one for one in door.asked if one[0] == "az_returns"]
check("every piece landed, so the run is green", code == 0 and len(put) == len(door.asked))
check("orders are asked at most 30 days at a time", orders and all((b - a).days + 1 <= 30 for _, a, b in orders))
check("returns at most 31, the most one file may name", returns and all((b - a).days + 1 <= 31 for _, a, b in returns))
days = {date.fromordinal(n) for _, a, b in orders for n in range(a.toordinal(), b.toordinal() + 1)}
check("every day asked for is covered and no other", len(days) == 237 + 1 + 16 and date(2026, 8, 26) not in days)
check("no day is asked for twice", sum((b - a).days + 1 for _, a, b in orders) == len(days))
check("a stretch is filed under both its days", ("az_orders", "amazon_az_orders_2026-01-01_to_2026-01-30.csv", door.body) in put)
check("one day alone is filed as a day file", any(name == "amazon_az_orders_2026-09-01.csv" for _, name, _ in put))

many = Door()
_, _, _, slept = a_run(many, "2026-01-01:2026-12-13")
check("after Amazon's burst of 15, asks are a minute apart",
      len(many.asked) > 15 and sum(1 for one in slept if one == amazon.seconds_between("createReport")) == len(many.asked) - 15)

door = Door()
code, said, put, _ = a_run(door, "2025-01-01:2026-12-13")
check("more requests than one run can finish are refused before Amazon is asked",
      code == 1 and not door.asked and "Name fewer days" in said[0])

for wrong in ("2026-13-01", "2026-02-01:2026-01-01", "2026-12-14", "yesterday"):
    door = Door()
    code, said, put, _ = a_run(door, f"2026-01-01,{wrong}")
    check(f"{wrong!r} refuses the whole line before Amazon is asked", code == 1 and not door.asked and wrong in said[0])

door = Door(states={"id-1": amazon.NOTHING_TO_FETCH})
code, said, put, _ = a_run(door, "2026-01-01")
check("days Amazon has nothing for are said, and are not a failure", code == 0 and len(put) == 1 and "nothing" in " ".join(said))

door = Door(states={"id-1": amazon.FAILED})
code, said, put, _ = a_run(door, "2026-01-01")
check("a report Amazon failed is said and turns the run red", code == 1 and len(put) == 1 and "FAILED" in " ".join(said))

door = Door(ask_fails=(date(2026, 1, 1),))
code, said, put, _ = a_run(door, "2026-01-01,2026-02-01")
check("one refused ask does not stop the others", code == 1 and len(put) == 2 and "NOT ASKED" in " ".join(said))

code, said, put, _ = a_run(Door(body=b""), "2026-01-01")
check("an empty file is not written", code == 1 and not put)

code, said, put, _ = a_run(Door(slow=2, throttled=1), "2026-01-01")
check("still building, or told to slow down, is looked at again", code == 0 and len(put) == 2)

door = Door(slow=10_000)
code, said, put, _ = a_run(door, "2026-01-01")
check("what never finishes is named, turns the run red and is not asked twice",
      code == 1 and not put and len(door.asked) == 2 and "Run the same days again" in " ".join(said))

code, said, put, slept = a_run(Door(), "2026-01-01")
check("each piece is said as asked and then as landed, with its name and size",
      "az_orders 2026-01-01 to 2026-01-01: asked Amazon for it." in said
      and "az_returns 2026-01-01 to 2026-01-01: asked Amazon for it." in said
      and "az_orders 2026-01-01 to 2026-01-01: landed amazon_az_orders_2026-01-01.csv (11 bytes)." in said)

code, said, put, slept = a_run(Door(slow=1), "2026-01-01")
check("a report still building is looked at again after the waits Amazon's guide gives, in order",
      code == 0 and slept == [amazon.how_long_to_wait(0), amazon.how_long_to_wait(1)])

code, said, put, slept = a_run(Door(slow=10_000), "2026-01-01")
check("every piece left unfinished is named, orders and returns each",
      code == 1 and "az_orders 2026-01-01 to 2026-01-01: Amazon had not finished it. Run the same days again." in said
      and "az_returns 2026-01-01 to 2026-01-01: Amazon had not finished it. Run the same days again." in said)

code, said, put, slept = a_run(Door(states={"id-1": amazon.FAILED}), "2026-01-01")
check("a failed piece is said against its own name",
      any(line.startswith("az_orders 2026-01-01 to 2026-01-01: FAILED.") for line in said))

print(f"\n{ran} checks, {len(failures)} failed.")
sys.exit(1 if failures else 0)
