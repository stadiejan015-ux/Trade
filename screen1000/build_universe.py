"""Die 1000 groessten US-gelisteten Aktien aus den Sektorlisten von stockanalysis.com -> universe.csv"""
import csv, html, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
SEK = {"communication-services": "Kommunikation", "consumer-discretionary": "Zyklischer Konsum", "consumer-staples": "Basiskonsum", "energy": "Energie",
       "financials": "Finanzen", "healthcare": "Gesundheit", "industrials": "Industrie", "materials": "Grundstoffe", "real-estate": "Immobilien",
       "technology": "Technologie", "utilities": "Versorger"}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
MUL = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}
def load(k):
    s = urllib.request.urlopen(urllib.request.Request(f"https://stockanalysis.com/stocks/sector/{k}/", headers=UA), timeout=30).read().decode("utf8", "ignore")
    out = []
    for tr in re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", s):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"<td[^>]*>([\s\S]*?)</td>", tr)]
        if len(c) >= 7 and re.fullmatch(r"[\d.,]+[KMBT]", c[3]): out.append(dict(ticker=c[1], name=c[2], sector=SEK[k], mcap=float(c[3][:-1].replace(",", "")) * MUL[c[3][-1]]))
    return out
with ThreadPoolExecutor(4) as ex: L = list(ex.map(load, SEK))
for k, l in zip(SEK, L): print(f"{SEK[k]:18s} {len(l):4d} Zeilen, kleinste {l[-1]['mcap']/1e9:.2f} Mrd.")
rows, seen = [], set()
for r in sorted((r for l in L for r in l), key=lambda r: -r["mcap"]):
    if r["name"] in seen: continue
    seen.add(r["name"]); rows.append(r)
rows = rows[:1000]
cut = rows[-1]["mcap"]
print("Schwelle Platz 1000:", cut / 1e9, "Mrd. | Listen reichen tief genug:", all(l[-1]["mcap"] < cut or len(l) < 500 for l in L))
assert len(rows) == 1000 == len({r["ticker"] for r in rows})
with open(Path(__file__).parent / "universe.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
