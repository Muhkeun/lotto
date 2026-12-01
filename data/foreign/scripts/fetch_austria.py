"""Austria Lotto "6 aus 45" (6/45 since the first draw 1986-09-07), main draw only.

The official site (win2day.at / lotterien.at) answers 403 from this region, so two independent sites are
cross-checked and a draw is kept only when both give the same valid set on the same date:
  A lottoarchiv.at  (inline DATA array, compiled from win2day's official CSV downloads)
  B lotteryextreme.com monthly archive (POST year_month=YYYY-MM)
LottoPlus (second 6/45 draw since 2017-10-04) and the Friday bonus draws are only in one of these sources,
so they are reported, not written.
"""
import csv, datetime as dt, json, os, re, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0"}
OUT = os.path.join(os.path.dirname(__file__), "..", "austria_lotto.csv")


def get(url, data=None):
    err = None
    for _ in range(3):
        time.sleep(0.4)
        try:
            body = urllib.parse.urlencode(data).encode() if data else None
            return urllib.request.urlopen(urllib.request.Request(url, body, UA), timeout=60).read().decode("utf-8", "replace")
        except Exception as e:
            err = e
            time.sleep(3)
    raise RuntimeError(f"{url} {data}: {err}")


def six(nums):
    nums = sorted(int(x) for x in nums)
    ok = len(nums) == 6 and len(set(nums)) == 6 and all(1 <= n <= 45 for n in nums)
    return tuple(nums) if ok else ("INVALID", *nums)


def src_a():
    s = get("https://www.lottoarchiv.at/")
    return {r[0]: six(r[1:7]) for r in json.loads(re.search(r"const DATA=(\[.*?\]\]);", s, re.S)[1])}


def src_b():
    lotto, plus = {}, {}
    y, m = 1986, 9
    last = dt.date.today()
    while (y, m) <= (last.year, last.month):
        s = get("https://www.lotteryextreme.com/austria-lotto/results", {"year_month": f"{y}-{m:02d}"})
        for blk in re.findall(r"(?s)<td class='cx' colspan=2>(.*?)(?=<tr class='cy'>|</table>)", s):
            d = re.search(r"(\d\d)\.(\d\d)\.(\d{4})", blk)
            d = f"{d[3]}-{d[2]}-{d[1]}"
            for game, ul in re.findall(r"(?s)<TD class='c1'>(Lotto|Plus)<TD class='c1'><ul[^>]*>(.*?)</ul>", blk):
                nums = re.findall(r"<li>(\d+)", ul.split('class="dbx"')[0])  # main numbers before the bonus marker
                (lotto if game == "Lotto" else plus)[d] = six(nums)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return lotto, plus


A = src_a()
B, plus = src_b()
out, report = [], []
for d in sorted(set(A) | set(B)):
    a, b = A.get(d), B.get(d)
    if a and b and a == b and a[0] != "INVALID":
        out.append(("at_lotto", d, *a))
    else:
        report.append((d, a, b))
for r in report:
    print("DROP", r, file=sys.stderr)
print("LottoPlus single-source (lotteryextreme only), not written:", len(plus), min(plus, default=None), max(plus, default=None), file=sys.stderr)
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
    w.writerows(out)
print(len(out), "rows ->", os.path.abspath(OUT), "dropped", len(report), "| A", len(A), "B", len(B))
