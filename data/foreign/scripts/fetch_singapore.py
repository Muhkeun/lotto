"""Singapore Pools TOTO 의 6/45 시기(1997-07-01 ~ 2014-10-06) 1등 번호(Additional Number 제외) 수집.

형식 이력(Wikipedia "Toto (lottery)"): 1997-07-01 6/42 -> 6/45, 2014-10-07 6/45 -> 6/49.
출처: singaporepools.com.sg 회차별 결과 페이지(공식, 서버가 결과를 HTML 에 넣어 준다).
없는 회차번호를 요청하면 최신 회차를 돌려주므로 Draw No. 가 요청과 같은지 확인한다.
"""
import base64, csv, datetime, re, time, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "singapore_toto645.csv"
URL = "https://www.singaporepools.com.sg/en/product/sr/Pages/toto_results.aspx?sppl={q}"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
START, END = datetime.date(1997, 7, 1), datetime.date(2014, 10, 6)
FIRST, LAST = 1150, 3010  # 위 기간을 넉넉히 덮는 회차번호(1200=1997-07-24, 3000=2014-10-27)


def draw(no):
    time.sleep(0.4)
    q = base64.b64encode(f"DrawNumber={no}".encode()).decode()
    t = urllib.request.urlopen(urllib.request.Request(URL.format(q=q), headers=UA), timeout=60).read().decode("utf-8", "replace")
    k = t.rfind("divSingleDraw")
    s = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t[k:k + 3000]))
    m = re.search(r"\w{3}, (\d{2} \w{3} \d{4}) Draw No\. (\d+) Winning Numbers ((?:\d+ ){6})Additional Number (\d+)", s)
    if not m or int(m.group(2)) != no:
        return None
    return m.group(1), sorted(map(int, m.group(3).split())), int(m.group(4))


def main():
    rows, bad, after = [], [], []
    for no in range(FIRST, LAST + 1):
        r = draw(no)
        if not r:
            bad.append((no, "없음"))
            continue
        ds, n, add = r
        if ds.endswith("0001"):
            bad.append((no, ds))
            continue
        d = datetime.datetime.strptime(ds, "%d %b %Y").date()
        if START <= d <= END:
            assert len(n) == 6 == len(set(n)) and all(1 <= x <= 45 for x in n) and add <= 45, (no, d, n, add)
            rows.append((no, d.isoformat(), n))
        elif d > END and max(n + [add]) > 45:
            after.append((no, d.isoformat()))
    nos = [r[0] for r in rows]
    print(f"기록 {len(rows)}, 회차 {nos[0]}~{nos[-1]}, 빈 회차 {[i for i in range(nos[0], nos[-1] + 1) if i not in nos]}")
    print("읽지 못한 회차:", bad)
    print("2014-10-07 이후 46~49 첫 등장:", after[:1])
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
        for _, d, n in rows:
            w.writerow(["sg_toto645", d, *n])
    print(OUT, len(rows), rows[0][1], rows[-1][1])


if __name__ == "__main__":
    main()
