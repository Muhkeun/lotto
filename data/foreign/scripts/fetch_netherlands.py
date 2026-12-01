"""Netherlands Lotto (6 uit 45) — official lotto-api.nederlandseloterij.nl.

The API only publishes the last ~52 draw dates, so this covers that window only.
Each draw date can hold several draws (regular + Lotto XL, doubled on Super Zaterdag); every draw is a row.
Lotto XL uses the same 1..45 numbers with its own top prize -> game nl_lotto_xl.
"""
import csv, json, os, time, urllib.request

API = "https://lotto-api.nederlandseloterij.nl/api/draws"
OUT = os.path.join(os.path.dirname(__file__), "..", "netherlands_lotto.csv")

def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))

out = []
for d in sorted(x["drawDate"] for x in get(f"{API}/published")["publishedDraws"]):
    time.sleep(0.4)
    for r in get(f"{API}/results/{d}")["results"]:
        assert r["draw"]["drawDate"] == d, r
        nums = sorted(r["winningNumbers"]["numbers"])
        assert len(nums) == 6 and len(set(nums)) == 6 and all(1 <= n <= 45 for n in nums), r
        out.append(("nl_lotto_xl" if r["isXlDraw"] else "nl_lotto", d, *nums))
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
    w.writerows(out)
print(len(out), "rows ->", os.path.abspath(OUT))
