"""Ireland Lotto + Lotto Plus 1 + Lotto Plus 2, only the 6/45 periods.

6/45 periods (lottery.co.uk/irish-lotto/history, en.wikipedia Irish National Lottery):
  2006-11-04 .. 2015-09-02 (6/47 from 2015-09-03), and again from 2026-09-05.
Lotto Plus draws use the main game's numbers, so they share the matrix.
The official site (lottery.ie) blocks this region (Cloudflare 1009), so independent result sites are
cross-checked and a draw is kept only when at least two sources give a valid set and all valid sets agree
(a source row that is not 6 distinct numbers in 1..45 is a typo there and is reported, not used):
  A irishlottery.com yearly archive (main, plus1, plus2)
  B lottery.co.uk yearly archive (main only)
  C lotto.net per-draw page (main, plus1, plus2)
"""
import csv, os, re, sys, time, urllib.request, datetime as dt

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0"}
OUT = os.path.join(os.path.dirname(__file__), "..", "ireland_lotto.csv")
PERIODS = [(dt.date(2006, 11, 4), dt.date(2015, 9, 2)), (dt.date(2026, 9, 5), dt.date(2100, 1, 1))]
YEARS = list(range(2006, 2016)) + [2026]
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def get(url):
    err = None
    for _ in range(3):
        time.sleep(0.4)
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8", "replace")
        except Exception as e:
            err = e
            time.sleep(3)
    raise RuntimeError(f"{url}: {err}")


def in_period(d):
    return any(a <= d <= b for a, b in PERIODS)


def main6(balls):
    nums = sorted(int(x) for x in balls)
    if len(nums) == 6 and len(set(nums)) == 6 and all(1 <= n <= 45 for n in nums):
        return tuple(nums)
    return ("INVALID", *nums)  # source typo: never written, reported


def src_a():  # irishlottery.com
    res = {}
    for y in YEARS:
        s = get(f"https://www.irishlottery.com/archive-{y}")
        for row in re.findall(r'(?s)<tr>\s*<td class="tbDate".*?</tr>', s):
            m = re.search(r"<span>(\d+)<sup>\w+</sup> (\w{3}) (\d{4})</span>", row)
            d = dt.date(int(m[3]), MONTHS[m[2].lower()], int(m[1]))
            if not in_period(d):
                continue
            for game, cell in (("ie_lotto", "maindrawBody"), ("ie_lotto_plus1", "plus1Body"), ("ie_lotto_plus2", "plus2Body")):
                c = re.search(rf'(?s)id="{cell}">(.*?)</td>', row)
                if c and "myBall" in c[1]:
                    res[(game, d)] = main6(re.findall(r'class="myBall ball [^"]*">(\d+)<', c[1]))
    return res


def src_b():  # lottery.co.uk
    res = {}
    for y in YEARS:
        s = get(f"https://www.lottery.co.uk/irish-lotto/results/archive-{y}")
        for m in re.finditer(r'(?s)href="/irish-lotto/results-(\d\d)-(\d\d)-(\d{4})"[^>]*class="smallerHeading".*?</td>(.*?)</td>', s):
            d = dt.date(int(m[3]), int(m[2]), int(m[1]))
            if in_period(d):
                res[("ie_lotto", d)] = main6(re.findall(r'class="result small irish-ball">(\d+)<', m[4]))
    return res


def balls_c(fragment):
    ul = re.search(r'(?s)<ul class="balls">(.*?)</ul>', fragment)
    return main6(re.findall(r'<li class="ball ball">\s*<span>(\d+)</span>', ul[1]))


def src_c(dates):  # lotto.net per-draw pages
    res = {}
    for d in sorted(dates):
        try:
            s = get(f"https://www.lotto.net/irish-lotto/results/{d.strftime('%B').lower()}-{d.day:02d}-{d.year}")
            res[("ie_lotto", d)] = balls_c(s)
        except Exception as e:  # missing page: this source just lacks the draw
            print("C-MISS", d, e, file=sys.stderr)
            continue
        for game, label in (("ie_lotto_plus1", "Irish Lotto Plus 1"), ("ie_lotto_plus2", "Irish Lotto Plus 2")):
            p = s.find(label, s.find("Additional Draw Results"))
            if s.find("Additional Draw Results") >= 0 and p >= 0:
                res[(game, d)] = balls_c(s[p:])
    return res


A = src_a()
B = src_b()
print("A", len(A), "B", len(B), file=sys.stderr)
C = src_c({k[1] for k in A} | {k[1] for k in B})
print("C", len(C), file=sys.stderr)
out, bad = [], []
for k in sorted(set(A) | set(B) | set(C), key=lambda k: (k[1], k[0])):
    vals = [s[k] for s in (A, B, C) if k in s and s[k][0] != "INVALID"]
    if len(vals) >= 2 and len(set(vals)) == 1:
        out.append((k[0], k[1].isoformat(), *vals[0]))
    else:
        bad.append((k, [s.get(k) for s in (A, B, C)]))
for b in bad:
    print("DROP", b, file=sys.stderr)
for k in sorted(set(A) | set(B) | set(C), key=lambda k: (k[1], k[0])):
    if any(k in s and s[k][0] == "INVALID" for s in (A, B, C)):
        print("INVALID-IN-SOURCE", k, [s.get(k) for s in (A, B, C)], file=sys.stderr)
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
    w.writerows(out)
print(len(out), "rows ->", os.path.abspath(OUT), "dropped", len(bad))
