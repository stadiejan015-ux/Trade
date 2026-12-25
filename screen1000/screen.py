"""Wertet die 1000 Aktien nach REGELN.md aus. Aufruf: screen.py <cache> stufe1|stufe2 | --test"""
import csv, re, sys
from pathlib import Path
H = Path(__file__).parent
TEST = "--test" in sys.argv
C = Path("/tmp") if TEST else Path(sys.argv[1])
MODE = None if TEST else sys.argv[2]
sys.argv = ["x", str(C)]
sys.path.insert(0, str(H.parent / "screen"))
import fetch, score as S                                  # Auslesen und Perzentil-Rang vom 100er-Lauf wiederverwenden
def text(t, p):
    f = C / f"{t}_{p}.txt"
    return f.read_text() if f.exists() else ""
fetch.text = text
AUTOBANK = {"GM", "F", "DE", "CAT", "PCAR", "CNH", "HOG", "TM", "HMC"}
NUM = ["price", "pe_fwd", "pe_fwd_site", "ev_ebitda", "fcf_yield", "eps_growth", "eps3y", "rev_growth", "roe", "roic", "debt_ebitda", "target", "analysts"]

VORSICHT = {"NBIX": 16.95, "TIGO": 14.68}                     # Finviz-KGV > 20 % hoeher: die vorsichtigere Zahl gilt

def stage1(rows):
    for r in rows:
        for k in NUM: r[k] = S.num(r.get(k))
        r["pe_fwd"] = VORSICHT.get(r["ticker"], r["pe_fwd"])
        s = r["sector"]
        if s == "Finanzen" or r["ticker"] in AUTOBANK: r["ev_ebitda"] = r["debt_ebitda"] = None
        if s in ("Finanzen", "Versorger", "Immobilien"): r["fcf_yield"] = None
        if s in ("Versorger", "Immobilien"): r["debt_ebitda"] = None
        if r["fcf_yield"] is not None and r["fcf_yield"] > 25: r["fcf_yield"] = None      # Kundengelder, kein eigener Geldfluss
        for k in ("pe_fwd", "ev_ebitda", "debt_ebitda"):
            if r[k] is not None and r[k] <= 0: r[k] = None
        r["adr"] = ""
        if r["pe_fwd"] and r["pe_fwd_site"]:                  # ADR: Prognose je Stammaktie, Kurs je Anteilschein
            q = r["pe_fwd"] / r["pe_fwd_site"]
            if any(abs(q / k - 1) < .18 for k in (2, 3, 4, 5, 6, 8, 10, 20, 1/2, 1/3, 1/4, 1/5, 1/10)) and abs(q - 1) > .25:
                r["pe_fwd"], r["adr"] = r["pe_fwd_site"], "KGV = 12-Monats-KGV (ADR)"
        r["upside"] = 100 * (r["target"] / r["price"] - 1) if r["target"] and r["price"] else None
        pe = r["pe_fwd"] if s != "Immobilien" else None
        need = {"Kurs": r["price"], "Gewinnprognose": r["eps_growth"], "Umsatzprognose": r["rev_growth"], "Kursziel": r["upside"]}
        if s != "Immobilien": need["KGV 2027"] = pe
        if s in ("Immobilien",): need["EV/EBITDA"] = r["ev_ebitda"]
        miss = [k for k, v in need.items() if v is None]; f = []
        if not miss:
            if (r["analysts"] or 0) < 5: f.append("unter 5 Analysten")
            if pe and r["pe_fwd_site"] and abs(pe / r["pe_fwd_site"] - 1) > .25: f.append("KGV-Quellen widersprechen sich")
            if r["eps_growth"] < 0: f.append("Gewinn sinkt")
            if r["rev_growth"] < 0: f.append("Umsatz sinkt")
            if r["fcf_yield"] is not None and r["fcf_yield"] < 0: f.append("FCF negativ")
            if r["debt_ebitda"] is not None and r["debt_ebitda"] > 4: f.append("Schulden hoch")
            if r["upside"] < 10: f.append("Kursziel < 10 % ueber Kurs")
        r["status"] = "Daten fehlen: " + ", ".join(miss) if miss else "Ausschluss: " + "; ".join(f) if f else "ok"
    pool = [r for r in rows if not r["status"].startswith("Daten")]
    by = {}
    for r in pool: by.setdefault(r["sector"], []).append(r)
    def rk(r, k, hi, sec=False): return S.pct([o[k] for o in (by[r["sector"]] if sec else pool) if o[k] is not None], r[k], hi)
    for r in pool:
        v = S.mean([S.mean([rk(r, k, hi), rk(r, k, hi, True)]) for k, hi in (("pe_fwd", False), ("ev_ebitda", False), ("fcf_yield", True))
                    if not (k == "pe_fwd" and r["sector"] == "Immobilien")])
        g = S.mean([rk(r, k, True) for k in ("eps_growth", "eps3y", "rev_growth")])
        q = rk(r, "roe", True, True) if r["sector"] == "Finanzen" else S.mean([rk(r, "roic", True), rk(r, "debt_ebitda", False)])
        p = [(v, 45), (g, 25), (q, 20), (rk(r, "upside", True), 10)]; h = [(a, w) for a, w in p if a is not None]
        r["score"] = round(sum(a * w for a, w in h) / sum(w for _, w in h), 1)
        r.update({k: None if a is None else round(a, 1) for k, (a, _) in zip(("s_val", "s_growth", "s_quality", "s_analyst"), p)})
    return sorted(rows, key=lambda r: (r["status"] != "ok", r["status"].startswith("Daten"), -(r.get("score") or 0)))

def margins(t, s=None):
    """(Marge heute, [letzte 5 volle Geschaeftsjahre], Umsatzwachstum heute in %); operative Marge, sonst Nettomarge."""
    rows = {}
    for tr in (text(t, "fin") if s is None else s).split("¶"):
        c = [x.strip() for x in tr.split("¦")]
        if len(c) > 4: rows.setdefault("Fiscal Year" if c[0].endswith("Fiscal Year") else c[0], c[1:])   # Name muss genau passen
    def line(*ks):
        for k in ks:
            if k in rows: return [S.num(x.replace("%", "").replace(",", "")) for x in rows[k]]
    fy = rows.get("Fiscal Year", [])
    m, g = line("Operating Margin", "Profit Margin"), line("Revenue Growth")
    if not m: return None
    off = 1 if fy and "TTM" in fy[0] else 0
    return m[0], [x for x in m[off:off + 5] if x is not None], g[0] if g else None

CHINA_GESCHAEFT = {"PDD"}                                    # Sitz Irland, Geschaeft ueberwiegend in China
def country(t, s):
    m = re.search(r"Country (?!Comparison)([A-Z][A-Za-z ]+?) (?:Founded|IPO|Industry|Sector|Employees)", s)
    return "China" if t in CHINA_GESCHAEFT else m[1] if m else ""

def trap(now, hist, g_now, g_next):
    out = []
    if now is not None and len(hist) >= 3:
        avg, old = sum(hist) / len(hist), hist[::-1]          # alt -> neu
        fell = any(a > 0 and min(old[i + 1:]) < a * 2 / 3 for i, a in enumerate(old[:-1]))
        if fell and (avg <= 0 or now > 1.5 * avg) and now > 0: out.append(f"Rekordgewinn (Marge {now:.0f} %, Schnitt {avg:.0f} %)")
    if g_now is not None and g_next is not None and g_now >= 8 and g_next < g_now / 2 and g_next < 6: out.append(f"Wachstumsbruch (Umsatz {g_now:.0f} % -> {g_next:.0f} %)")
    return out

def selftest():
    assert trap(79.7, [74.6, 26.1, 5.2, -23, 31.6], 300, 60)            # Micron: zyklisches Hoch
    assert not trap(12.4, [10.7, 6.4, 3.0, -5.8, -22], 14, 15.8)        # Uber: Marge nur gestiegen
    assert not trap(66.1, [60.4, 62.4, 54.1, 20.7, 37.3], 93, 73)       # Nvidia: Faktor 1,41 < 1,5
    fix = "x Fiscal Year ¦ TTM ¦ FY 2025 ¦ FY 2024 ¦ FY 2023 ¶ Revenue Revenue Growth ¦ 13,118 ¦ 11,670 ¦ 12,747 ¦ 10,448 ¶ Revenue Growth ¦ 7.42% ¦ -8.45% ¦ 22.00% ¦ - ¶ Operating Margin ¦ 18.43% ¦ -8.26% ¦ 20.59% ¦ 8.90% ¶"
    assert margins("", fix) == (18.43, [-8.26, 20.59, 8.9], 7.42)       # Auslesen: Prozentzeile, nicht Umsatz in Mio.
    assert country("X", "By Country Comparison Tool Earnings New By Industry x Country United States Founded 1993") == "United States"
    assert country("X", "By Country Comparison Tool Earnings New By Industry") == ""
    assert "Wachstumsbruch" in trap(35.4, [36.6, 36.4, 34.3, 34.6], 12.1, 5.2)[0]   # Adobe
    b = dict(sector="Industrie", price=100, pe_fwd_site=10, ev_ebitda=9, fcf_yield=5, eps3y=9, rev_growth=5, roe=15, roic=12, debt_ebitda=1, target=130, analysts=12)
    o = {r["ticker"]: r for r in stage1([dict(b, ticker="GUT", pe_fwd=10, eps_growth=12), dict(b, ticker="ADR", pe_fwd=14, eps_growth=12),
         dict(b, ticker="ADR5", pe_fwd=46, eps_growth=12), dict(b, ticker="SINKT", pe_fwd=10, eps_growth=-5), dict(b, ticker="LEER", pe_fwd=None, eps_growth=5)])}
    assert o["GUT"]["status"] == "ok" and "widersprechen" in o["ADR"]["status"] and o["ADR5"]["pe_fwd"] == 10 and "sinkt" in o["SINKT"]["status"] and o["LEER"]["status"].startswith("Daten")
    print("Selbsttest ok")

COLS = ["ticker", "name", "sector", "industry", "country", "status", "score", "s_val", "s_growth", "s_quality", "s_analyst", "mcap"] + NUM + ["upside", "pe_ttm", "chg52", "consensus", "margin_now", "margin_avg5", "rev_ttm", "adr", "asof"]
def save(rows, name):
    with open(H / name, "w", newline="") as f:
        w = csv.DictWriter(f, COLS, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

if __name__ == "__main__":
    selftest()
    if TEST: sys.exit()
    from collections import Counter
    if MODE == "stufe1":
        U = list(csv.DictReader(open(H / "universe.csv")))
        rows = stage1([{**fetch.parse(u["ticker"]), **{k: u[k] for k in ("ticker", "name", "sector", "mcap")}} for u in U])
        save(rows, "stufe1.csv")
        print(len(rows), Counter(r["status"].split(":")[0] for r in rows)); print(Counter(x for r in rows if r["status"] != "ok" for x in r["status"].split(": ")[1].split("; ")).most_common(14))
        print("Stichtage", Counter(r["asof"] for r in rows).most_common(5))
        (C / "top150.txt").write_text(" ".join(r["ticker"] for r in rows[:150]))
    else:
        rows = list(csv.DictReader(open(H / "stufe1.csv"))); nofin = []
        for r in rows[:150]:
            o, co = text(r["ticker"], "overview"), text(r["ticker"], "company")
            m = re.search(r"@industry:([a-z0-9-]+)", o); r["industry"] = m[1] if m else ""
            r["country"] = country(r["ticker"], co)
            x = margins(r["ticker"])
            if not x: nofin.append(r["ticker"]); continue
            r["margin_now"], r["margin_avg5"], r["rev_ttm"] = x[0], round(sum(x[1]) / len(x[1]), 1) if x[1] else "", x[2]
            if r["adr"] and r["country"] == "United States": r["status"] = "Stufe 2: KGV-Quellen widersprechen sich"; continue
            t = trap(x[0], x[1], x[2], S.num(r["rev_growth"]))
            if t: r["status"] = "Stufe 2: " + "; ".join(t)
        print("Laender:", Counter(r["country"] for r in rows[:150]).most_common(30)); print("ohne Historie:", nofin, "| ohne Land:", [r["ticker"] for r in rows[:150] if not r["country"]], "| ohne Branche:", [r["ticker"] for r in rows[:150] if not r["industry"]]); save(rows, "stufe2.csv")
        for r in rows[:150]:                                    # Fusion EQH/CRBG genehmigt (Dez. 2026): zaehlt als eine Firma
            if r["ticker"] == "CRBG" and r["status"] == "ok": r["status"] = "Stufe 2: Fusion mit EQH, zaehlt als eine Firma"
        save(rows, "stufe2.csv")
        sec, ind, cn, pick = Counter(), Counter(), 0, []
        for r in rows[:150]:
            if r["status"] != "ok": continue
            china = r["country"] in ("China", "Hong Kong", "Macau")
            if sec[r["sector"]] >= 4 or ind[r["industry"]] >= 2 or (china and cn >= 3): continue
            pick.append(r); sec[r["sector"]] += 1; ind[r["industry"]] += 1; cn += china
            if len(pick) == 25: break
        for i, r in enumerate(pick, 1): print(i, r["ticker"], r["name"][:28], "|", r["sector"], r["industry"], r["country"], "|", r["score"], "KGV", r["pe_fwd"], "EPS", r["eps_growth"], r["eps3y"], "Ums", r["rev_growth"], "Ziel", round(float(r["upside"])), "FCF", r["fcf_yield"], "n", r["analysts"], "Marge", r["margin_now"], r["margin_avg5"])
        (C / "top25.txt").write_text(" ".join(r["ticker"] for r in pick))
        print("Stufe 2 raus:", [(r["ticker"], r["status"][9:]) for r in rows[:150] if r["status"].startswith("Stufe 2")])
