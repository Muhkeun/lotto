"""Single-source 6/45 sets (used only as exclusion list): lotteryextreme.com monthly archives.

croatia_loto645_single_source.csv  Croatia Loto 6/45 from 1995-01 only. 6/45 confirmed by T. Tadic, PlayMath 10 (2006),
  "Loto 6/45 ... od 1995. vodi statistika" (586 draws), and the current rules (6 of 1..45). 1993-1994 rows exist in
  the archive but their matrix is not confirmed, so they are left out.
austria_lottoplus_single_source.csv  Austria LottoPlus (second 6/45 draw with the Lotto tips, since 2017-10-04).
Official sites (lutrija.hr: Incapsula, win2day.at: 403) are not reachable from this region.
"""
import csv, os, re, sys, time, urllib.parse, urllib.request, datetime as dt

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/130.0"}
HERE = os.path.join(os.path.dirname(__file__), "..")


def get(url, ym):
    err = None
    for _ in range(3):
        time.sleep(0.4)
        try:
            body = urllib.parse.urlencode({"year_month": ym}).encode()
            return urllib.request.urlopen(urllib.request.Request(url, body, UA), timeout=60).read().decode("utf-8", "replace")
        except Exception as e:
            err = e
            time.sleep(3)
    raise RuntimeError(f"{url} {ym}: {err}")


def months(y, m):
    t = dt.date.today()
    while (y, m) <= (t.year, t.month):
        yield f"{y}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def six(balls, where):
    nums = sorted(int(x) for x in balls)
    if len(nums) == 6 and len(set(nums)) == 6 and all(1 <= n <= 45 for n in nums):
        return nums
    print("SKIP invalid in source", where, balls, file=sys.stderr)  # source typo, e.g. 46 on 2011-08-28
    return None


def write(name, rows):
    rows = sorted({tuple(r) for r in rows}, key=lambda r: r[1])
    assert len({r[1] for r in rows}) == len(rows), f"{name}: two different sets on one date"
    with open(os.path.join(HERE, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
        w.writerows(rows)
    print(name, len(rows), rows[0][1], rows[-1][1], file=sys.stderr)


hr = []
for ym in months(1995, 1):
    s = get("https://www.lotteryextreme.com/croatia/loto6od45-results", ym)
    for blk in re.findall(r"(?s)<tr class='cy'><td class='cx'>(.*?)</ul>", s):
        d = re.search(r"(\d\d)\.(\d\d)\.(\d{4})", blk)
        date = f"{d[3]}-{d[2]}-{d[1]}"
        main = blk.split('class="dbx"')[0]  # numbers before the bonus marker
        n = six(re.findall(r"<li>(\d+)", main), date)
        if n:
            hr.append(("hr_loto645", date, *n))
write("croatia_loto645_single_source.csv", hr)

at = []
for ym in months(2017, 10):
    s = get("https://www.lotteryextreme.com/austria-lotto/results", ym)
    for blk in re.findall(r"(?s)<td class='cx' colspan=2>(.*?)(?=<tr class='cy'>|</table>)", s):
        d = re.search(r"(\d\d)\.(\d\d)\.(\d{4})", blk)
        date = f"{d[3]}-{d[2]}-{d[1]}"
        for ul in re.findall(r"(?s)<TD class='c1'>Plus<TD class='c1'><ul[^>]*>(.*?)</ul>", blk):
            n = six(re.findall(r"<li>(\d+)", ul), date)
            if n:
                at.append(("at_lottoplus", date, *n))
write("austria_lottoplus_single_source.csv", at)
