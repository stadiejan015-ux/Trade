"""Laedt je Aktie zwei Seiten (nur Text gespeichert). Aufruf: fetch_all.py <cache> <seite,seite> [tickerliste.txt]"""
import csv, html, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
C = Path(sys.argv[1]); C.mkdir(parents=True, exist_ok=True); PAGES = sys.argv[2].split(",")
T = Path(sys.argv[3]).read_text().split() if len(sys.argv) > 3 else [r["ticker"] for r in csv.DictReader(open(Path(__file__).parent / "universe.csv"))]
URL = {"statistics": "statistics/", "forecast": "forecast/", "overview": "", "fin": "financials/", "company": "company/"}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}
def get(j):
    t, p = j; f = C / f"{t}_{p}.txt"
    if f.exists(): return
    for i in range(5):
        try:
            s = urllib.request.urlopen(urllib.request.Request(f"https://stockanalysis.com/stocks/{t.lower()}/{URL[p]}", headers=UA), timeout=25).read().decode("utf8", "ignore")
            s = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", s)
            if p == "fin": s = re.sub(r"</t[dh]>", " ¦ ", re.sub(r"</tr>", " ¶ ", s))
            if p == "overview": s = re.sub(r'<a[^>]+href="/stocks/(sector|industry)/([a-z0-9-]+)/"', r" @\1:\2 <a", s)
            f.write_text(re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))); time.sleep(.3); return
        except urllib.error.HTTPError as e:
            if e.code == 404: f.write_text("404"); return f"{t}/{p}: 404"
            time.sleep(5 * (i + 1))
        except Exception as e: time.sleep(3)
    return f"{t}/{p}: aufgegeben"
t0 = time.time()
with ThreadPoolExecutor(8) as ex: err = [e for e in ex.map(get, [(t, p) for t in T for p in PAGES]) if e]
print(f"{len(T)} Aktien x {PAGES}: {time.time()-t0:.0f}s, Fehler {len(err)}: {err[:30]}")
