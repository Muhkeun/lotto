"""동행복권 로또 6/45 전 회차 당첨번호 수집 -> data/kr.csv"""
import csv, datetime, json, os, time, urllib.request

API = "https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do"
HEAD = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.dhlottery.co.kr/lt645/result"}
OUT = os.path.join(os.path.dirname(__file__), "data", "kr.csv")


def get(qs):
    req = urllib.request.Request(f"{API}?{qs}", headers=HEAD)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["data"]["list"]


def main():
    rows = {}
    # API 가 "최신" 조회를 빈 목록으로 줘서, 1회(2002-12-07)부터 주 1회로 최신 회차를 추정해 그 위부터 내려온다
    latest = (datetime.date.today() - datetime.date(2002, 12, 7)).days // 7 + 1
    page = get(f"srchDir=center&srchLtEpsd={latest}") or get(f"srchDir=center&srchLtEpsd={latest - 1}")
    while page:
        for d in page:
            rows[d["ltEpsd"]] = d
        cur = min(d["ltEpsd"] for d in page)
        if cur <= 1:
            break
        page = get(f"srchDir=older&srchCursorLtEpsd={cur}")
        time.sleep(0.3)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["draw", "date", "n1", "n2", "n3", "n4", "n5", "n6", "bonus",
                    "rnk1_winners", "rnk3_winners", "sales"])
        for k in sorted(rows):
            d = rows[k]
            w.writerow([k, d["ltRflYmd"], *[d[f"tm{i}WnNo"] for i in range(1, 7)], d["bnsWnNo"],
                        d["rnk1WnNope"], d["rnk3WnNope"], d["rlvtEpsdSumNtslAmt"]])
    print(f"{len(rows)} draws, {min(rows)}~{max(rows)} -> {OUT}")


if __name__ == "__main__":
    main()
