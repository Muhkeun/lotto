"""Vietlott Mega 6/45 (2016-07~) 1등 본번호 수집.

출처 3곳을 날짜로 대조한다.
- GitHub vietvudanh/vietlott-data data/power645.jsonl (vietlott.vn AJAX 크롤, 회차 00198~)
- ketquadientoan.com 전체 회차 목록 (2016-07 첫 회부터)
- minhngoc.net.vn 날짜별 페이지(회차번호 포함): 위 두 곳 중 한 곳에만 있는 회차를 확인
- xskt.com.vn 날짜별 페이지: minhngoc 에 없는 초기 회차(2016-07~10) 확인
모든 회차는 출처 2곳 이상이 일치해야 기록한다.
겹치는 날짜는 출처끼리 같아야 하고, 하나라도 다르면 중단한다.
vietlott.vn 본 사이트는 Cloudflare 챌린지로 자동 수집 불가.
"""
import calendar, csv, json, re, sys, time, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "vietnam_mega645.csv"
GH = "https://raw.githubusercontent.com/vietvudanh/vietlott-data/main/data/power645.jsonl"
# 넓은 기간을 한 번에 요청하면 일부 회차가 빠져서 나온다(2024년 통째 요청 시 1~5월 누락). 월 단위로 받는다.
KQ = "https://www.ketquadientoan.com/tat-ca-ky-xo-so-mega-6-45.html?datef=01-{m:02d}-{y}&datet={last}-{m:02d}-{y}"
MN = "https://www.minhngoc.net.vn/ket-qua-xo-so/dien-toan-vietlott/mega-6x45/{d}.html"
XS = "https://xskt.com.vn/xsmega645/ngay-{d}-{m}-{y}"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}


def get(url):
    time.sleep(0.5)
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8")


def text(url):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", get(url), flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))


def kq_month(y, m):
    t = text(KQ.format(y=y, m=m, last=calendar.monthrange(y, m)[1]))
    rows = re.findall(r"(\d\d)/(\d\d)/(\d{4}) ((?:\d\d ){6})", t)
    return {f"{yy}-{mm}-{d}": sorted(map(int, n.split())) for d, mm, yy, n in rows if (yy, mm) == (str(y), f"{m:02d}")}


def mn_page(date):
    y, m, d = date.split("-")
    t = text(MN.format(d=f"{d}-{m}-{y}"))
    rows = re.findall(r"Kỳ vé: #(\d+) \| Ng&agrave;y quay thưởng (\d\d)/(\d\d)/(\d{4}) ((?:\d\d ){6})", t)
    return {f"{yy}-{mm}-{dd}": (int(i), sorted(map(int, n.split()))) for i, dd, mm, yy, n in rows}


def xs_page(date):
    y, m, d = date.split("-")
    t = text(XS.format(d=int(d), m=int(m), y=y))
    r = re.search(rf"XS Mega ngày {int(d)}-{int(m)}-{y} Kỳ mở thưởng: #(\d+) Kết quả ((?:\d\d ){{6}})", t)
    return (int(r.group(1)), sorted(map(int, r.group(2).split()))) if r else None


def main():
    gh, gh_id = {}, {}
    for line in get(GH).splitlines():
        r = json.loads(line)
        gh[r["date"]] = sorted(r["result"])
        gh_id[r["date"]] = int(r["id"])
    kq = {}
    now = time.gmtime()
    for y in range(2016, now.tm_year + 1):
        for m in range(1, 13):
            if (2016, 7) <= (y, m) <= (now.tm_year, now.tm_mon):
                kq.update(kq_month(y, m))
    both = gh.keys() & kq.keys()
    diff = [d for d in both if gh[d] != kq[d]]
    print(f"github {len(gh)}, ketquadientoan {len(kq)}, 겹침 {len(both)}, 불일치 {len(diff)}")
    if diff:
        sys.exit(f"불일치: {sorted(diff)}")
    rows = {**kq, **gh}

    # 한 출처에만 있는 회차는 minhngoc 으로 확인. 날짜 페이지에 그 날 포함 이전 몇 회가 같이 나온다.
    single = sorted(gh.keys() ^ kq.keys(), reverse=True)
    mn = {}
    for d in single:
        if d not in mn:
            mn.update(mn_page(d))
    bad = [d for d in single if d in mn and mn[d][1] != rows[d]]
    if bad:
        sys.exit(f"minhngoc 불일치: {bad}")
    rest = sorted(d for d in single if d not in mn)
    xs = {d: xs_page(d) for d in rest}
    bad = [d for d, v in xs.items() if v and v[1] != rows[d]]
    if bad:
        sys.exit(f"xskt 불일치: {bad}")
    unverified = [d for d, v in xs.items() if not v]
    print(f"단일 출처 {len(single)}회: minhngoc 확인 {len(single) - len(rest)}, xskt 확인 {len(rest) - len(unverified)}, 미확인 {unverified}")
    if unverified:
        sys.exit("미확인 회차가 있어 중단")

    # 회차번호 = 날짜순 위치. github·minhngoc 회차번호와 맞아야 빠진 회차가 없다.
    order = {d: i + 1 for i, d in enumerate(sorted(rows))}
    assert all(order[d] == i for d, (i, _) in mn.items() if d in order), "minhngoc 회차번호 불일치"
    assert all(order[d] == i for d, (i, _) in xs.items()), "xskt 회차번호 불일치"
    assert all(order[d] == i for d, i in gh_id.items()), "github 회차번호 불일치"

    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
        for d in sorted(rows):
            n = rows[d]
            assert len(n) == 6 == len(set(n)) and all(1 <= x <= 45 for x in n), (d, n)
            w.writerow(["vietlott_mega645", d, *n])
    print(OUT, len(rows), min(rows), max(rows))


if __name__ == "__main__":
    main()
