"""Hungary Hatoslottó (6/45) — official szerencsejatek.hu CSV.

Columns: year;week;day;date;6hits(db,Ft);5+1(db,Ft);5;4;3;numbers...
Until 2007 a 7th number (pótszám, used only for the 5+1 class) follows the 6 main numbers; it is dropped.
Draws before 2004-11 have no date in the source; date is left empty (not derived from year/week).
"""
import csv, os, urllib.request

URL = "https://bet.szerencsejatek.hu/cmsfiles/hatos.csv"
OUT = os.path.join(os.path.dirname(__file__), "..", "hungary_hatoslotto.csv")

raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8-sig")
out = []
for r in csv.reader(raw.splitlines(), delimiter=";"):
    nums = [int(x) for x in r[14:] if x.strip()]
    assert len(nums) in (6, 7), r
    main = nums[:6]
    assert main == sorted(main) and len(set(main)) == 6 and all(1 <= n <= 45 for n in main), r
    d = r[3].strip()
    date = "-".join(d.rstrip(".").split(".")) if d else ""
    out.append(("hu_hatoslotto", date, *main))
out.reverse()  # source is newest first
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
    w.writerows(out)
print(len(out), "rows ->", os.path.abspath(OUT))
