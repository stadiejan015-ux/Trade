"""100 Aktien aus 11 Sektoren. Festgelegt VOR dem Abruf der Kennzahlen."""
UNIVERSE = {
    "Technologie": "AAPL MSFT NVDA AVGO AMD TSM ASML SAP ORCL CRM ADBE QCOM MU NOW",
    "Kommunikation": "GOOGL META NFLX DIS CMCSA VZ TMUS SPOT",
    "Zyklischer Konsum": "AMZN TSLA HD LOW NKE SBUX MCD BKNG GM LULU BABA",
    "Basiskonsum": "WMT COST PG KO PEP PM TGT KHC EL",
    "Gesundheit": "LLY UNH JNJ MRK PFE ABBV NVO TMO ABT ISRG REGN CVS ELV",
    "Finanzen": "JPM BAC WFC C GS V MA PYPL BLK AXP BRK.B PGR",
    "Industrie": "CAT GE HON UNP UPS DE LMT RTX BA FDX UBER",
    "Energie": "XOM CVX SHEL COP SLB EOG OXY",
    "Grundstoffe": "LIN FCX NEM NUE DOW",
    "Versorger": "NEE DUK SO CEG VST",
    "Immobilien": "PLD AMT O SPG EQIX",
}
ROWS = [(t, s) for s, ts in UNIVERSE.items() for t in ts.split()]
assert len(ROWS) == 100 == len({t for t, _ in ROWS}), len(ROWS)
