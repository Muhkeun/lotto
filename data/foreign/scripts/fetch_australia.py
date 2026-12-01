"""Australian Lotto Bloc 6/45 games: official Lotterywest results CSV.

Source: https://api.lotterywest.wa.gov.au/api/v1/games/<id>/results-csv
(thelott.com API returns 403 to non-AU clients.)
"""
import csv, datetime, io, pathlib, time, urllib.request

GAMES = {  # lotterywest game id -> (game label, output file)
    5127: ("AU Saturday Lotto", "australia_saturday_lotto.csv"),
    5128: ("AU Monday Lotto", "australia_monday_lotto.csv"),
    5129: ("AU Wednesday Lotto", "australia_wednesday_lotto.csv"),
}
URL = "https://api.lotterywest.wa.gov.au/api/v1/games/{}/results-csv"
OUT = pathlib.Path(__file__).resolve().parent.parent


def fetch(gid):
    req = urllib.request.Request(URL.format(gid), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8-sig")


def parse(text, label):
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        nums = sorted(int(r[f"Winning Number {i}"]) for i in range(1, 7))
        assert len(set(nums)) == 6 and all(1 <= n <= 45 for n in nums), r
        d = datetime.datetime.strptime(r["Draw date"], "%d/%m/%Y").date().isoformat()
        rows.append([label, d, *nums])
    rows.sort(key=lambda x: x[1])
    assert len({x[1] for x in rows}) == len(rows), "duplicate draw date"
    return rows


def main():
    for i, (gid, (label, fname)) in enumerate(GAMES.items()):
        if i:
            time.sleep(0.5)
        rows = parse(fetch(gid), label)
        with open(OUT / fname, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
            w.writerows(rows)
        print(fname, len(rows), rows[0][1], rows[-1][1])


if __name__ == "__main__":
    main()
