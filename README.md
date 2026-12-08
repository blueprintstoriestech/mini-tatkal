# mini-tatkal

A tiny model of why a booking site falls over at 10 AM, and how a waiting room fixes it.
From the Blueprint Stories video **"Why IRCTC Crashes at 10 AM (I Built a Mini Tatkal Queue)"**.

```bash
python3 mini_tatkal.py
```
Standard library only, no installs. Runs in about a second.

## What it shows
0. **Two people, one berth:** without a lock, both get berth 23 (double booking). With a lock, only one does.
1. **No queue:** 100,000 users press Book in the same second. Requests time out, users refresh, and every refresh adds load (a retry storm).
2. **Waiting room:** a gate lets users in, in arrival order, only as fast as the server can handle.

## Result (see `output.txt`)
|  | No queue | Waiting room |
|---|---|---|
| Booking requests the server handled | 908,155 | 100 |
| Requests that timed out | 897,950 | 0 |
| Seats booked | 100 | 100 |
| Users who gave up after 10 tries | 89,795 | 0 |
| Everyone had an answer after | 74.5 s | 1.0 s |

Change `SEATS`, `USERS`, `CAPACITY` and `TIMEOUT` at the top and run it again.

## Honest limits
This is a teaching model, not IRCTC. No real servers, payments or Aadhaar checks, and it doesn't claim how IRCTC
is built inside (that isn't public). The waiting room here also handles 100,000 "join the line" requests, but those
are tiny compared to a booking.
