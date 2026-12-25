"""Belastungstest: 5000 zufaellige Gewichtungen. Wie oft liegt eine Aktie in den besten 15 bzw. ist sie beste ihres Sektors?"""
import csv, random
from collections import Counter
random.seed(1)
R = [r for r in csv.DictReader(open("ranking.csv")) if r["status"] == "ok"]
S = ["s_val", "s_growth", "s_quality", "s_analyst"]
top, best, N = Counter(), Counter(), 5000
for _ in range(N):
    w = [random.uniform(.25, .65), random.uniform(.10, .40), random.uniform(.05, .35), random.uniform(0, .20)]
    def sc(r):
        p = [(float(r[k]), x) for k, x in zip(S, w) if r[k]]
        return sum(a * b for a, b in p) / sum(b for _, b in p)
    o = sorted(R, key=sc, reverse=True)
    top.update(r["ticker"] for r in o[:15])
    seen = set()
    for r in o:
        if r["sector"] not in seen: seen.add(r["sector"]); best[r["sector"], r["ticker"]] += 1
print("In Top 15 (%):", {t: round(100 * c / N) for t, c in top.most_common(24)})
for (s, t), c in sorted(best.items(), key=lambda x: (x[0][0], -x[1])):
    if c > .1 * N: print(f"  bester in {s}: {t} {100*c/N:.0f}%")
