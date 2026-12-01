"""PCSO Mega Lotto 6/45 1등 번호 수집.

pcso.gov.ph 결과 검색은 Akamai 가 403 으로 막아(dev-01·맥 모두) 직접 못 받는다.
대신 PCSO 결과를 옮겨 둔 공개 사본 여러 곳을 날짜로 대조해, 2곳 이상이 같은 번호인 회차만 기록한다.
한 곳이라도 다른 번호를 내면 그 회차는 빼고 목록을 출력한다.
"""
import csv, datetime, json, re, sys, time, urllib.request
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "philippines_mega645.csv"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
SRC = {
    # PCSO 검색 결과 열(LOTTO GAME, COMBINATIONS, DRAW DATE) 그대로, 2014-01~2024-01
    "LottoAnalysis": "https://raw.githubusercontent.com/ayoungmanwithanoldsoul/LottoAnalysis/master/lottery_data.csv",
    # 2016-01~, PCSO·lottopcso·lottobalita 수집 병합
    "keithjntlla": "https://raw.githubusercontent.com/keithjntlla/pcso-lotto-results/main/data/v2/results-645.json",
    # 2024-01~, pcso.gov.ph 수집(막히면 GMA News)
    "kimken147": "https://raw.githubusercontent.com/kimken147/pcso-results-data/main/data/results/6-45.json",
    "opendata-ph": "https://raw.githubusercontent.com/opendata-ph/pcso-lotto/main/data/6-45/2022.json",
    # 지난 해는 연도별 페이지, 올해는 메인 페이지. 6/45 범위를 벗어난 번호가 실린 행도 있어(2026-11-23) 단독으로는 쓰지 않는다.
    "lottopcso": "https://www.lottopcso.com/6-45-lotto-result-history-summary-year-{y}/",
    "lottopcso_now": "https://www.lottopcso.com/6-45-lotto-result-history-and-summary/",
}


def get(url):
    time.sleep(0.5)
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8-sig")


def nums(s):
    return tuple(sorted(int(x) for x in re.findall(r"\d+", s)))


def load():
    src = defaultdict(dict)  # date -> {source: nums}
    for r in csv.reader(get(SRC["LottoAnalysis"]).splitlines()):
        if r and r[0] == "Megalotto 6/45":
            d = datetime.datetime.strptime(r[2], "%m/%d/%Y").date().isoformat()
            assert src[d].get("LottoAnalysis", nums(r[1])) == nums(r[1]), d  # 같은 날 중복 행은 같아야 함
            src[d]["LottoAnalysis"] = nums(r[1])
    for x in json.loads(get(SRC["keithjntlla"]))["draws"]:
        src[x["date"]]["keithjntlla"] = nums(x["combination"])
    for x in json.loads(get(SRC["kimken147"]))["draws"]:
        src[x["date"]]["kimken147"] = nums(" ".join(x["numbers"]))
    for x in json.loads(get(SRC["opendata-ph"]))["data"]:
        src[x["date"]]["opendata-ph"] = nums(x["combination"])
    for y in (2022, 2023, 2024, None):
        t = re.sub(r"<[^>]+>", " ", get(SRC["lottopcso"].format(y=y) if y else SRC["lottopcso_now"]))
        y = y or datetime.date.today().year
        for mon, day, yy, n in re.findall(r"([A-Z][a-z]{2})\.? (\d{1,2}), (\d{4})\s+((?:\d{2}-){5}\d{2})", t):
            if int(yy) == y:
                d = datetime.datetime.strptime(f"{mon} {day} {yy}", "%b %d %Y").date().isoformat()
                src[d]["lottopcso"] = nums(n)
    return src


def main():
    src = load()
    rows, conflict, single = {}, [], defaultdict(int)
    for d, s in sorted(src.items()):
        for k, n in list(s.items()):
            if not (len(n) == 6 == len(set(n)) and all(1 <= x <= 45 for x in n)):
                print("6/45 규칙 위반 값 버림", d, k, n)
                del s[k]
        vals = set(s.values())
        if len(vals) > 1:
            conflict.append((d, s))
        elif len(s) >= 2:
            rows[d] = vals.pop()
        else:
            single[(next(iter(s)), d[:4])] += 1
    print(f"기록 {len(rows)}회, 단일 출처라 제외 {sum(single.values())}회, 출처 불일치로 제외 {len(conflict)}회")
    print("단일 출처(출처, 연도): 회수", dict(sorted(single.items())))
    for d, s in conflict:
        print("불일치", d, s)
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
        for d, n in sorted(rows.items()):
            assert len(n) == 6 == len(set(n)) and all(1 <= x <= 45 for x in n), (d, n)
            w.writerow(["pcso_mega645", d, *n])
    print("연도별", dict(sorted(__import__("collections").Counter(d[:4] for d in rows).items())))
    print(OUT, len(rows), min(rows), max(rows))


if __name__ == "__main__":
    main()
