"""Bewertet data.csv (eine Zeile je Aktie) und schreibt ranking.csv.

Punkte 0-100, je Kennzahl als Rang (Perzentil):
  45 % Bewertung  : KGV erwartet, EV/EBITDA, FCF-Rendite  (halb Sektor-, halb Gesamtrang)
  25 % Wachstum   : erwartetes Gewinn- und Umsatzwachstum naechstes Jahr
  20 % Qualitaet  : ROIC (Finanzen: ROE, nur Sektorrang), Schulden/EBITDA
  10 % Analysten  : Abstand zum mittleren Kursziel (klein gewichtet, da oft zu optimistisch)
Ausschluss als moegliche Value-Falle: erwarteter Gewinn sinkt, FCF negativ, Schulden/EBITDA > 4.
FCF, EV/EBITDA und Schuldenregel gelten nicht fuer Finanzen (EV/EBITDA und Schulden auch nicht fuer GM, DE, CAT); FCF/Schuldenregel nicht fuer Versorger/Immobilien.
Immobilien: KGV zaehlt nicht (Abschreibungen verzerren), nur EV/EBITDA.
Fehlt das erwartete KGV oder Gewinnwachstum: keine Wertung, Zeile bleibt mit Grund sichtbar.
"""
import csv, sys
from pathlib import Path
from universe import ROWS

HERE = Path(__file__).parent
NUM = ["price", "pe_fwd", "ev_ebitda", "fcf_yield", "eps_growth", "rev_growth", "roe", "roic", "debt_ebitda", "target"]
CAPTIVE_FINANCE = {"GM", "DE", "CAT"}   # Schulden stammen grossteils aus der eigenen Autobank/Kreditsparte
CAPITAL_HEAVY = {"Versorger", "Immobilien"}

def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def pct(vals, v, high_good):
    """Anteil der Vergleichswerte, die v schlaegt (Gleichstand zaehlt halb), 0-100."""
    if v is None or len(vals) < 2: return None
    beat = sum((v > o) if high_good else (v < o) for o in vals) + 0.5 * (sum(o == v for o in vals) - 1)
    return 100 * beat / (len(vals) - 1)

def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None

def score(rows):
    for r in rows:
        for k in NUM: r[k] = num(r.get(k))
        if r["sector"] == "Finanzen": r["ev_ebitda"] = r["fcf_yield"] = r["debt_ebitda"] = None
        if r["sector"] in CAPITAL_HEAVY: r["fcf_yield"] = r["debt_ebitda"] = None
        if r["ticker"] in CAPTIVE_FINANCE: r["debt_ebitda"] = r["ev_ebitda"] = None
        for k in ("pe_fwd", "ev_ebitda"):
            if r[k] is not None and r[k] <= 0: r[k] = None      # negatives KGV ist nicht "billig"
        r["upside"] = 100 * (r["target"] / r["price"] - 1) if r["target"] and r["price"] else None
    def rk(r, k, hi, sector=False):
        pool = [o[k] for o in rows if o[k] is not None and (not sector or o["sector"] == r["sector"])]
        return pct(pool, r[k], hi)
    for r in rows:
        val = mean([mean([rk(r, k, hi), rk(r, k, hi, True)]) for k, hi in
                    (("pe_fwd", False), ("ev_ebitda", False), ("fcf_yield", True)) if not (k == "pe_fwd" and r["sector"] == "Immobilien")])
        gro = mean([rk(r, "eps_growth", True), rk(r, "rev_growth", True)])
        qua = rk(r, "roe", True, True) if r["sector"] == "Finanzen" else mean([rk(r, "roic", True), rk(r, "debt_ebitda", False)])
        ana = rk(r, "upside", True)
        parts = [(val, 45), (gro, 25), (qua, 20), (ana, 10)]
        flags = []
        if r["eps_growth"] is not None and r["eps_growth"] < 0: flags.append("Gewinn sinkt")
        if r["fcf_yield"] is not None and r["fcf_yield"] < 0: flags.append("FCF negativ")
        if r["debt_ebitda"] is not None and r["debt_ebitda"] > 4: flags.append("Schulden hoch")
        missing = [k for k in ("price", "pe_fwd", "eps_growth") if r[k] is None]
        r["status"] = "Daten fehlen: " + ",".join(missing) if missing else ("Ausschluss: " + "; ".join(flags) if flags else "ok")
        have = [(p, w) for p, w in parts if p is not None]
        r["score"] = None if missing else round(sum(p * w for p, w in have) / sum(w for _, w in have), 1)
        for n, (p, _) in zip(("s_val", "s_growth", "s_quality", "s_analyst"), parts): r[n] = None if p is None else round(p, 1)
    return sorted(rows, key=lambda r: (r["status"] != "ok", r["score"] is None, -(r["score"] or 0)))

def selftest():
    assert pct([10, 20, 30], 10, False) == 100 and pct([10, 20, 30], 30, False) == 0
    base = dict(sector="Industrie", price=100, ev_ebitda=10, fcf_yield=5, rev_growth=5, roe=15, roic=12, debt_ebitda=1, target=110)
    a = dict(base, ticker="GUT", pe_fwd=8, eps_growth=12); b = dict(base, ticker="TEUER", pe_fwd=40, eps_growth=12)
    c = dict(base, ticker="FALLE", pe_fwd=5, eps_growth=-20); d = dict(base, ticker="LUECKE", pe_fwd="", eps_growth=5)
    out = {r["ticker"]: r for r in score([a, b, c, d])}
    assert out["GUT"]["score"] > out["TEUER"]["score"]
    assert out["FALLE"]["status"].startswith("Ausschluss") and out["LUECKE"]["score"] is None
    print("Selbsttest ok")

if __name__ == "__main__":
    selftest()
    if "--test" in sys.argv: sys.exit()
    data = {r["ticker"]: r for r in csv.DictReader(open(HERE / "data.csv"))}
    rows = [dict(data.get(t, {}), ticker=t, sector=s) for t, s in ROWS]
    ranked = score(rows)
    cols = ["ticker", "sector", "status", "score", "s_val", "s_growth", "s_quality", "s_analyst"] + NUM + ["upside", "asof"]
    with open(HERE / "ranking.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(ranked)
    ok = [r for r in ranked if r["status"] == "ok"]
    print(f"{len(rows)} Aktien, {len(ok)} gewertet ohne Ausschluss, {sum(r['score'] is None for r in rows)} mit Datenluecken")
    for r in ok[:30]: print(r["ticker"], r["sector"], r["score"], r["pe_fwd"], r["eps_growth"], r["upside"])
