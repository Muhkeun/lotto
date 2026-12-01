"""Belgium Lotto (Nationale Loterij) — official draw API used by nationale-loterij.be.

Lotto became 6/45 on 2011-10-01 (was 6/42; VRT "What's new on 1 October" 2011-10-01). In the API that is draw id 1;
older 6/42 draws are legacy imports with negative ids (their numbers never exceed 42) but carry today's rule set,
so the cut is made on the draw date, and the rule set (6 picks of 1..45) is still asserted.
"""
import csv, datetime as dt, json, os, sys, time, urllib.request

API = "https://apim.prd.natlot.be/api/v4/draw-games/draws?status=PAYABLE&game-names=Lotto&size=62&date-from={}&date-to={}"
OUT = os.path.join(os.path.dirname(__file__), "..", "belgium_lotto.csv")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0", "Accept": "application/json"}
DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]


def get(url):
    time.sleep(0.4)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))


ms = lambda d: int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp() * 1000)
seen, out, skipped = set(), [], 0
FIRST_645 = dt.date(2011, 10, 1)
start, end = dt.date(2011, 9, 1), dt.date.today() + dt.timedelta(days=1)
while start < end:
    stop = start + dt.timedelta(days=60)
    page = get(API.format(ms(start), ms(stop)))
    draws = page["draws"]
    assert len(draws) < 62 and not page.get("nextItems"), (start, len(draws))  # window must not be truncated
    for d in draws:
        if d["id"] in seen:
            continue
        seen.add(d["id"])
        rs = d["gameRuleSet"]
        assert (rs["primarySelectionsLowNumber"], rs["primarySelectionsHighNumber"], rs["minPrimarySelections"], rs["maxPrimarySelections"]) == (1, 45, 6, 6), d["id"]
        date = dt.datetime.fromtimestamp(d["drawTime"] / 1000, dt.timezone.utc).date()
        if date < FIRST_645:
            assert int(d["id"]) < 0, d["id"]
            skipped += 1
            continue
        assert int(d["id"]) > 0, d["id"]
        assert not d.get("drawDay") or DAYS[date.weekday()] in d["drawDay"], d["id"]
        normal = [r["primary"] for r in d["results"] if r["drawType"] == "normal"]
        assert len(normal) == 1, d["id"]
        nums = sorted(int(x) for x in normal[0])
        assert len(nums) == 6 and len(set(nums)) == 6 and all(1 <= n <= 45 for n in nums), d["id"]
        out.append(("be_lotto", date.isoformat(), *nums))
    start = stop
out.sort(key=lambda r: r[1])
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
    w.writerows(out)
print(len(out), "rows ->", os.path.abspath(OUT), "| pre-2011-10-01 (6/42) draws skipped:", skipped, file=sys.stderr)
