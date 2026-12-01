"""로또 6/45 번호 생성기

1. 소거: 국내외 6/45 역대 1등 조합과 5개 이상 겹치는 조합은 버린다.
2. 출현율 가중: 전체·최근 출현이 적은 번호일수록 뽑힐 가중치를 높인다.
3. 패턴 필터: 합계·홀짝·저고·연번·AC값·끝수가 역대 당첨에서 흔한 범위 안에 있는 조합만 남긴다.
4. 인기 회피: 회차별 3등 당첨자 수로 번호별 인기도를 추정해, 남들이 덜 고르는 조합을 우선한다.
5. 최종 N개는 서로 3개 이상 겹치지 않게 고른다.
"""
import csv, glob, math, os, random, sys
from collections import Counter
from itertools import combinations

HERE = os.path.dirname(os.path.abspath(__file__))
ALL = 8_145_060          # C(45,6)
RANK3_COMBOS = 6 * 38    # 본번호 5개 일치 + 보너스 불일치 조합 수
NEAR = 5                 # 과거 1등과 이만큼 이상 겹치면 소거
RECENT = 100             # 최근 출현율을 볼 회차 수
ALPHA = 2.0              # 출현율 가중 세기
MIN_SHARE = 0.03         # 패턴 값이 역대 당첨의 이 비율 미만이면 탈락
SAMPLES = 300_000


def load():
    kr = []
    with open(os.path.join(HERE, "data", "kr.csv")) as f:
        for r in csv.DictReader(f):
            kr.append({"draw": int(r["draw"]), "nums": tuple(sorted(int(r[f"n{i}"]) for i in range(1, 7))),
                       "rnk3": int(r["rnk3_winners"]), "sales": int(r["sales"])})
    foreign = {}
    for p in sorted(glob.glob(os.path.join(HERE, "data", "foreign", "*.csv"))):
        with open(p) as f:
            foreign[os.path.basename(p)] = [tuple(sorted(int(r[f"n{i}"]) for i in range(1, 7))) for r in csv.DictReader(f)]
    return kr, foreign


def ac(nums):
    return len({b - a for a, b in combinations(nums, 2)}) - 5


def features(n):
    return {
        "sum": sum(n) // 10,                                    # 10 단위 구간
        "odd": sum(x % 2 for x in n),
        "low": sum(x <= 22 for x in n),
        "consec": sum(b - a == 1 for a, b in zip(n, n[1:])),
        "ac": ac(n),
        "same_end": max(Counter(x % 10 for x in n).values()),
    }


def allowed_patterns(kr):
    """각 패턴 값 중 역대 당첨의 MIN_SHARE 이상을 차지한 값만 허용"""
    cnt = {}
    for d in kr:
        for k, v in features(d["nums"]).items():
            cnt.setdefault(k, Counter())[v] += 1
    return {k: {v for v, c in c_.items() if c / len(kr) >= MIN_SHARE} for k, c_ in cnt.items()}


def number_weights(kr):
    """전체·최근 출현이 기대보다 적을수록 큰 가중치"""
    def deficit(draws):
        c = Counter(x for d in draws for x in d["nums"])
        exp = len(draws) * 6 / 45
        return {i: exp / max(c[i], 1) for i in range(1, 46)}
    a, b = deficit(kr), deficit(kr[-RECENT:])
    return {i: (a[i] * math.sqrt(b[i])) ** ALPHA for i in range(1, 46)}


def popularity(kr):
    """3등 당첨자 수 / 균등 기대치의 로그를 번호 합으로 회귀(릿지). 값이 클수록 남들이 많이 고르는 번호.
    ponytail: 번호별 가산 모델이라 번호 간 조합 효과(용지 모양 등)는 못 잡는다."""
    rows = [d for d in kr if d["draw"] >= 100 and d["rnk3"] > 0]  # 초기 2000원 시절 제외
    X, y = [], []
    for d in rows:
        exp = d["sales"] / 1000 * RANK3_COMBOS / ALL
        X.append(d["nums"])
        y.append(math.log(d["rnk3"] / exp))
    mean_y = sum(y) / len(y)
    # 정규방정식 (X^T X + λI) b = X^T (y - mean), X 는 0/1 지시 행렬
    A = [[0.0] * 45 for _ in range(45)]
    v = [0.0] * 45
    for nums, t in zip(X, y):
        for i in nums:
            v[i - 1] += t - mean_y
            for j in nums:
                A[i - 1][j - 1] += 1
    for i in range(45):
        A[i][i] += 10.0
    b = solve(A, v)
    return {i + 1: b[i] for i in range(45)}


def solve(A, v):
    n = len(v)
    M = [row[:] + [v[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def near_set(winners):
    """과거 1등 조합의 NEAR 개 부분집합 전부"""
    return {s for w in winners for s in combinations(w, NEAR)}


def weighted_combo(rng, nums, weights):
    pick = set()
    while len(pick) < 6:
        pick.add(rng.choices(nums, weights)[0])
    return tuple(sorted(pick))


def generate(n_sets=5, seed=None):
    kr, foreign = load()
    winners = {d["nums"] for d in kr} | {c for v in foreign.values() for c in v}
    near = near_set(winners)
    allow = allowed_patterns(kr)
    w = number_weights(kr)
    pop = popularity(kr)
    rng = random.Random(seed)
    nums, weights = list(w), list(w.values())

    cand = {}
    for _ in range(SAMPLES):
        c = weighted_combo(rng, nums, weights)
        if c in cand or any(s in near for s in combinations(c, NEAR)):
            continue
        if any(v not in allow[k] for k, v in features(c).items()):
            continue
        cand[c] = sum(pop[x] for x in c) - sum(math.log(w[x]) for x in c) / ALPHA * 0.1

    picks = []
    for c in sorted(cand, key=cand.get):
        if all(len(set(c) & set(p)) <= 2 for p in picks):
            picks.append(c)
        if len(picks) == n_sets:
            break
    return picks, {"kr": len(kr), "foreign": {k: len(v) for k, v in foreign.items()},
                   "winners": len(winners), "candidates": len(cand), "weights": w, "pop": pop}


def _check():
    assert ac((1, 2, 3, 4, 5, 6)) == 0
    assert features((1, 2, 3, 4, 5, 6))["consec"] == 5
    assert all(abs(x - y) < 1e-9 for x, y in zip(solve([[2, 0], [0, 4]], [2, 8]), [1, 2]))
    picks, info = generate(seed=1)
    near = near_set({d["nums"] for d in load()[0]})
    for p in picks:
        assert len(p) == 6 and len(set(p)) == 6 and all(1 <= x <= 45 for x in p)
        assert not any(s in near for s in combinations(p, NEAR))
    print("check ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        _check()
        sys.exit()
    picks, info = generate()
    print(f"한국 {info['kr']}회, 해외 {sum(info['foreign'].values())}회 {info['foreign']}")
    print(f"소거 대상 1등 조합 {info['winners']}개, 통과 후보 {info['candidates']}개")
    for i, p in enumerate(picks, 1):
        print(f"{i}: {' '.join(f'{x:2d}' for x in p)}")
