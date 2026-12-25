"""Laedt je Aktie Statistik- und Prognoseseite von stockanalysis.com (S&P-Daten) und schreibt data.csv.
Gewinne werden auf Kalenderjahre umgerechnet: GJ-Ende im Monat m -> KJ27 = m/12*GJ27 + (12-m)/12*GJ28."""
import csv, datetime as dt, html, re, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from universe import ROWS

HERE = Path(__file__).parent
CACHE = Path(sys.argv[1]); CACHE.mkdir(parents=True, exist_ok=True)
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"

def get(job):
    t, page = job
    f = CACHE / f"{t}_{page}.html"
    if f.exists() and f.stat().st_size > 20000: return None
    url = f"https://stockanalysis.com/stocks/{t.lower()}/{page}/"
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
                f.write_bytes(r.read()); time.sleep(0.4); return None
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == 3: return f"{t}/{page}: HTTP {e.code}"
            time.sleep(4 * (i + 1))
        except Exception as e:
            if i == 3: return f"{t}/{page}: {e}"
            time.sleep(2)

def text(t, page):
    f = CACHE / f"{t}_{page}.html"
    if not f.exists(): return ""
    s = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", f.read_text(errors="ignore"))
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))

ADS_FACTOR = {"SHEL": 2}   # Prognose je Stammaktie, Kurs je ADS (= 2 Stammaktien)
MUL = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}
def n(s):
    if s is None: return None
    m = re.fullmatch(r"[+$€]?(-?)[$€]?([\d,]*\.?\d+)([KMBT]?)%?", s.strip())
    return None if not m else (-1 if m[1] else 1) * float(m[2].replace(",", "")) * MUL.get(m[3], 1)
def f1(pat, s):
    m = re.search(pat, s); return n(m[1]) if m else None
V = r"(-?\$?-?[\d,]*\.?\d+[KMBT]?%?|n/a)"

def parse(t):
    s, f = text(t, "statistics"), text(t, "forecast")
    r = {"ticker": t}
    m = re.search(r"Alerts Compare ([\d,.]+) [+-]?[\d,.]+ \([+-]?[\d.]+%\) (?:At close: )?(\w{3} \d+, \d{4})", s)
    r["price"], r["asof"] = (n(m[1]), m[2]) if m else (None, "")
    for k, p in {"mcap": r"Market Cap ([\d.]+[MBT]) Enterprise", "ev_ebitda": rf"EV / EBITDA {V} EV / EBIT", "pe_fwd_site": rf"Forward PE {V} PS Ratio",
                 "pe_ttm": rf"PE Ratio {V} Forward PE", "fcf_yield": rf"FCF Yield {V}", "roe": rf"Return on Equity \(ROE\) {V}", "roic": rf"\(ROIC\) {V}",
                 "debt_ebitda": rf"Debt / EBITDA {V}", "chg52": rf"52-Week Price Change \+?{V}", "beta": rf"Beta \(5Y\) {V}",
                 "target": rf"Price Target {V} Price Target Diff", "analysts": r"Analyst Count (\d+)", "div_yield": rf"Dividend Yield {V}",
                 "eps3y": rf"EPS Growth Forecast \(3Y\) {V}", "rev3y": rf"Revenue Growth Forecast \(3Y\) {V}", "ma200": rf"200-Day Moving Average {V}"}.items():
        r[k] = f1(p, s)
    m = re.search(r"Analyst Consensus:? (Strong Buy|Buy|Hold|Sell|Strong Sell)", s + f); r["consensus"] = m[1] if m else ""
    def pair(lab):
        m = re.search(rf"{lab} This Year {V}(?: from {V})?.*?{lab} Next Year {V} from {V}", f)
        return (n(m[2]), n(m[1]), n(m[3])) if m else (None,) * 3
    e0, e1, e2 = pair("EPS"); v0, v1, v2 = pair("Revenue")
    fy = re.search(r"Fiscal Year ((?:FY \d{4}E? )+)Period Ending ((?:\w{3} \d+, \d{4} )+)", f)
    end = None
    if fy:
        ends = re.findall(r"\w{3} \d+, \d{4}", fy[2]); est = [d for y, d in zip(fy[1].split("FY")[1:], ends) if "E" in y]
        if est:
            end = dt.datetime.strptime(est[0], "%b %d, %Y").date()
            if end.day <= 7: end = end.replace(day=1) - dt.timedelta(days=1)
    r["fy_end"], r["e0"], r["e1"], r["e2"] = end, e0, e1, e2
    if end and None not in (e1, e2) and (e0 is not None or end.year == 2026):
        w = end.month / 12
        def cal(a0, a1, a2):
            if end.year == 2026: return (a1, a2)                      # KJ26, KJ27 (GJ endet ~Dez)
            return (w * a0 + (1 - w) * a1, w * a1 + (1 - w) * a2)     # GJ endet 2027
        c26, c27 = cal(e0, e1, e2)
        if None not in (v1, v2) and (v0 is not None or end.year == 2026):
            u26, u27 = cal(v0, v1, v2); r["rev_growth"] = round(100 * (u27 / u26 - 1), 2)
        if c26 and c26 > 0: r["eps_growth"] = round(100 * (c27 / c26 - 1), 2)
        elif e0 and e0 > 0 and c27 > 0: r["eps_growth"] = round(100 * ((c27 / e0) ** .5 - 1), 2)   # Verlust 2026: Wachstum p.a. ueber 2 Jahre
        # KGV der Prognosetabelle gilt fuer e1 (Waehrung/ADR umgerechnet) -> auf KJ27 skalieren
        m = re.search(r"Forward PE ((?:-?[\d,.]+ |- )+)", f[f.find("Fiscal Year FY"):])
        pe1 = n(m[1].split()[-1]) if m else None
        if pe1 and t in ADS_FACTOR: pe1 /= ADS_FACTOR[t]
        if pe1 and pe1 > 0 and c27 > 0: r["pe_fwd"] = round(pe1 * e1 / c27, 2)
        elif r["price"] and c27 > 0 and "Financial currency is" not in f: r["pe_fwd"] = round(r["price"] / c27, 2)   # Tabelle zeigt FFO statt KGV
    return r

if __name__ == "__main__":
    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        errs = [e for e in ex.map(get, [(t, p) for t, _ in ROWS for p in ("statistics", "forecast")]) if e]
    print(f"Abruf {time.time()-t0:.0f}s, Fehler: {errs}")
    rows = [parse(t) for t, _ in ROWS]
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(HERE / "data.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(rows)
    for k in cols: 
        miss = [r["ticker"] for r in rows if r.get(k) in (None, "")]
        if miss: print("fehlt", k, len(miss), miss[:25])
    print("Stichtage:", {r["asof"] for r in rows})
    chk = [(r["ticker"], r["pe_fwd"], r["pe_fwd_site"], round(r["pe_fwd"] / r["pe_fwd_site"] - 1, 2)) for r in rows if r.get("pe_fwd") and r.get("pe_fwd_site")]
    print("Gegenprobe KJ27-KGV gegen 12-Monats-KGV:", len(chk), "geprueft, Abweichung >20%:", [c for c in chk if abs(c[3]) > .20])
