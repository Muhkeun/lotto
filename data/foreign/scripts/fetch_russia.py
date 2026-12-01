"""Stoloto Спортлото «6 из 45» (구 Гослото 6 из 45, 게임코드 6x45) 1등 번호 수집.

출처: stoloto.ru 운영사 공식 아카이브 API (사이트 프론트가 쓰는 것과 같은 요청, 로그인 불필요).
Gosloto-Partner 값은 stoloto.ru 웹 번들(_app-*.js)에 공개된 상수.
하루 여러 회 추첨이라 같은 날짜 행이 여러 개다. date 는 추첨 시각의 모스크바 날짜.
"""
import csv, json, sys, time, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "russia_6x45.csv"
API = "https://www.stoloto.ru/p/api/mobile/api/v35/service/draws/archive?game=6x45&count=50&page={p}"
ONE = "https://www.stoloto.ru/p/api/mobile/api/v35/service/draws/6x45/{n}"
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)", "Gosloto-Partner": "bXMjXFRXZ3coWXh6R3s1NTdUX3dnWlBMLUxmdg"}


def page(p):
    time.sleep(0.5)
    d = json.loads(urllib.request.urlopen(urllib.request.Request(API.format(p=p), headers=H), timeout=60).read())
    assert d["requestStatus"] == "success", d
    return d.get("draws") or []


def one(n):
    time.sleep(0.5)
    d = json.loads(urllib.request.urlopen(urllib.request.Request(ONE.format(n=n), headers=H), timeout=60).read())
    assert d["requestStatus"] == "success", d
    return d["draw"]


def main():
    draws, p = {}, 1
    while dr := page(p):
        for x in dr:
            draws[x["number"]] = x
        p += 1
    # 수집 중 새 추첨이 생기면 페이지 경계가 밀려 몇 회가 빠진다. 빠진 번호는 회차별로 다시 받는다.
    for n in [i for i in range(1, max(draws) + 1) if i not in draws]:
        draws[n] = one(n)
    rows, skipped = [], []
    for num in sorted(draws):
        x = draws[num]
        n = sorted(int(v) for v in x.get("winningCombination") or [])
        if x["status"] != "COMPLETED" or not n:
            skipped.append((num, x["status"], x["date"]))
            continue
        assert len(n) == 6 == len(set(n)) and all(1 <= v <= 45 for v in n), (num, n)
        rows.append((num, x["date"][:10], n))
    missing = [i for i in range(1, max(draws) + 1) if i not in draws]
    print(f"페이지 {p - 1}, 추첨 {len(draws)}, 기록 {len(rows)}, 제외 {skipped}, 빠진 회차번호 {len(missing)}개 {missing[:20]}")
    with OUT.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["game", "date", "n1", "n2", "n3", "n4", "n5", "n6"])
        for _, d, n in rows:
            w.writerow(["stoloto_6x45", d, *n])
    print(OUT, len(rows), rows[0][:2], rows[-1][:2])


if __name__ == "__main__":
    main()
