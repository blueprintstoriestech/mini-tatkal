"""mini_tatkal.py - why a 10 AM rush breaks a booking site, and how a waiting room fixes it.

Blueprint Stories · "Why IRCTC Crashes at 10 AM (I Built a Mini Tatkal Queue)"
Run:  python3 mini_tatkal.py      (standard library only, no installs)

What it shows:
  0. Two people click berth 23 at the same moment: without a lock both "get" it; with a lock only one does.
  1. Version 1, no queue: 1 lakh users hit the server in one second. Requests time out, people refresh,
     and every refresh adds more load (a retry storm).
  2. Version 2, waiting room: a gate lets in a fixed number per second, in arrival order.
     Same seats, same users, no timeouts, and everyone learns the result quickly.

This is a teaching model, not IRCTC: no real servers, payments or Aadhaar. IRCTC's internals are not public.
"""
import heapq
import random
import threading
import time

SEATS = 100          # Tatkal seats on our pretend train
USERS = 100_000      # everyone who presses Book at 10:00:00
CAPACITY = 2_000     # requests the server can finish per second
TIMEOUT = 5.0        # seconds a user waits before seeing an error
MAX_TRIES = 10       # how many times a user refreshes before giving up
PRIYA = 38_512       # our example user: the 38,512th person to press Book


def clock(seconds):
    """0.3 -> '10:00:00.3', 62.2 -> '10:01:02.2'"""
    m, s = divmod(seconds, 60)
    return f"10:{int(m):02d}:{s:04.1f}"


# ---------- 0 · Two people, one berth ----------
def race(use_lock):
    berth_23 = {"owner": None}
    lock = threading.Lock()
    winners = []

    def book(name):
        if use_lock:
            with lock:
                if berth_23["owner"] is None:
                    berth_23["owner"] = name
                    winners.append(name)
        else:
            if berth_23["owner"] is None:  # both see "free"...
                time.sleep(0.01)            # ...the gap between check and write...
                berth_23["owner"] = name    # ...and both write
                winners.append(name)

    people = [threading.Thread(target=book, args=(n,)) for n in ("Priya", "Pune passenger")]
    for p in people:
        p.start()
    for p in people:
        p.join()
    return winners


# ---------- 1 · No queue: everyone straight in ----------
def run_v1(seed=7):
    rng = random.Random(seed)
    seats = SEATS
    arrivals = []  # heap of (time request is sent, user, try)
    for u, t in enumerate(sorted(rng.random() for _ in range(USERS)), start=1):
        heapq.heappush(arrivals, (t, u, 1))  # user 1 pressed Book first, user 100,000 last
    server_free_at = 0.0
    per_request = 1.0 / CAPACITY
    requests = wasted = timeouts = gave_up = 0
    result, answered_at, priya = {}, {}, []
    while arrivals:
        sent, u, k = heapq.heappop(arrivals)
        if u in result:
            continue
        requests += 1
        start = max(sent, server_free_at)
        server_free_at = start + per_request  # the server spends time on it either way
        if start - sent > TIMEOUT:
            wasted += 1
            timeouts += 1
            if u == PRIYA:
                priya.append(f"{clock(sent)}  try {k:>2}: waited {TIMEOUT:.0f}s, ERROR")
            if k < MAX_TRIES:
                heapq.heappush(arrivals, (sent + TIMEOUT + rng.uniform(0.5, 3), u, k + 1))
            else:
                result[u], answered_at[u] = "GAVE UP", sent + TIMEOUT
                gave_up += 1
            continue
        if seats > 0:
            seats -= 1
            result[u] = "BOOKED"
        else:
            result[u] = "SOLD OUT"
        answered_at[u] = start + per_request
        if u == PRIYA:
            priya.append(f"{clock(sent)}  try {k:>2}: {result[u]}")
    return {
        "name": "Version 1 · no queue",
        "requests": requests,
        "timeouts": timeouts,
        "wasted": wasted,
        "booked": sum(1 for r in result.values() if r == "BOOKED"),
        "gave_up": gave_up,
        "last_answer": max(answered_at.values()),
        "priya": priya,
    }


# ---------- 2 · Waiting room: a gate lets people in, in order ----------
def run_v2(seed=7):
    rng = random.Random(seed)
    arrival = [(t, u) for u, t in enumerate(sorted(rng.random() for _ in range(USERS)), start=1)]  # same people, same order
    seats = SEATS
    per_request = 1.0 / CAPACITY
    server_free_at = 0.0
    result, answered_at, priya = {}, {}, []
    requests = 0
    for place, (t, u) in enumerate(arrival, start=1):
        if seats == 0:
            # the waiting room already knows it's over: tell everyone still waiting right away
            result[u], answered_at[u] = "SOLD OUT", max(t, server_free_at)
        else:
            requests += 1
            start = max(t, server_free_at)  # the gate only lets in what the server can handle
            server_free_at = start + per_request
            seats -= 1
            result[u], answered_at[u] = "BOOKED", server_free_at
        if u == PRIYA:
            priya.append(f"place in line {place:,}: {result[u]}, told at {clock(answered_at[u])}, 1 try")
    return {
        "name": "Version 2 · waiting room",
        "requests": requests,
        "timeouts": 0,
        "wasted": 0,
        "booked": sum(1 for r in result.values() if r == "BOOKED"),
        "gave_up": 0,
        "last_answer": max(answered_at.values()),
        "priya": priya,
    }


def main():
    print("0 · Two people click berth 23 at the same moment")
    print("   no lock  :", " AND ".join(race(False)), "both got it  <- double booking")
    print("   with lock:", " AND ".join(race(True)), "got it, the other is told 'sorry'")
    print()
    print(f"{SEATS} seats · {USERS:,} users in 1 second · server handles {CAPACITY:,} requests/s · "
          f"users give up waiting after {TIMEOUT:.0f}s")
    print()
    a, b = run_v1(), run_v2()
    rows = [
        ("Booking requests the server handled", "requests", "{:,}"),
        ("Requests that timed out (an error)", "timeouts", "{:,}"),
        ("Seats booked", "booked", "{:,}"),
        ("Users who gave up after 10 tries", "gave_up", "{:,}"),
        ("Everyone had an answer after", "last_answer", "{:,.1f} s"),
    ]
    print(f"{'':38}{'NO QUEUE':>14}{'WAITING ROOM':>16}")
    for label, key, fmt in rows:
        print(f"{label:38}{fmt.format(a[key]):>14}{fmt.format(b[key]):>16}")
    print()
    print(f"Priya (user #{PRIYA:,}):")
    print("   no queue    :", a["priya"][0] if a["priya"] else "-")
    if len(a["priya"]) > 1:
        print("                ", f"... {len(a['priya'])} tries in all, last:", a["priya"][-1])
    print("   waiting room:", b["priya"][0])


if __name__ == "__main__":
    main()
