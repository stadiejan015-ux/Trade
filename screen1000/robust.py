"""3000 zufaellige Gewichtungen: Wie oft bleibt jede der 25 unter den besten 25 (gleiche Streuungsregeln)?"""
import csv, random, sys
from collections import Counter
from pathlib import Path
H = Path(__file__).parent; random.seed(1)
R = [r for r in csv.DictReader(open(H / "stufe2.csv")) if r["status"] == "ok" and r["industry"]]
K = ("s_val", "s_growth", "s_quality", "s_analyst")
X = [[float(r[k]) if r[k] else None for k in K] for r in R]
def pick(w):
    sc = [sum(a * b for a, b in zip(x, w) if a is not None) / sum(b for a, b in zip(x, w) if a is not None) for x in X]
    sec, ind, cn, out = Counter(), Counter(), 0, []
    for i in sorted(range(len(R)), key=lambda i: -sc[i]):
        r = R[i]; c = r["country"] in ("China", "Hong Kong", "Macau")
        if sec[r["sector"]] >= 4 or ind[r["industry"]] >= 2 or (c and cn >= 3): continue
        out.append(r["ticker"]); sec[r["sector"]] += 1; ind[r["industry"]] += 1; cn += c
        if len(out) == 25: break
    return out
base = pick((45, 25, 20, 10)); n = Counter(); N = 3000
for _ in range(N): n.update(pick([b * random.uniform(.5, 1.5) for b in (45, 25, 20, 10)]))
print("Basis:", base); print("Anteil %:", {t: round(100 * n[t] / N) for t in base}); print("Nachruecker:", [(t, round(100 * c / N)) for t, c in n.most_common(45) if t not in base][:10])
