"""Schreibt ranking.csv als lesbare Excel-Datei."""
import csv
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
H = Path(__file__).parent
R = list(csv.DictReader(open(H / "ranking.csv")))
TOP = ["NVDA", "BKNG", "UBER", "BAC", "VST"]
NOTE = {"NVDA": "Top 5", "BKNG": "Top 5", "UBER": "Top 5", "BAC": "Top 5", "VST": "Top 5",
        "MU": "Von Hand verworfen: Marge 80 % gegen 23 % im 5-Jahres-Schnitt (Rekordgewinn)",
        "NEM": "Von Hand verworfen: Marge 56 % gegen 23 % im 5-Jahres-Schnitt (haengt am Goldpreis)",
        "ADBE": "Von Hand verworfen: Abo-Wachstum 2027 laut Firma nur ca. 3 % (2026: 9,5 %)",
        "TSM": "Reserve: gleicher Treiber wie Nvidia", "ASML": "Gleicher Treiber wie Nvidia",
        "FCX": "Haengt am Kupferpreis; 2. bei Grundstoffen nach Newmont", "C": "Reserve: gleicher Treiber wie Bank of America",
        "WFC": "Gleicher Treiber wie Bank of America", "TMUS": "Reserve: ohne KI-Bezug"}
C = [("Rang", None, 6, "0"), ("Aktie", "ticker", 9, "@"), ("Branche", "sector", 19, "@"), ("Punkte", "score", 9, "0.0"),
     ("Kurs $", "price", 11, "#,##0.00"), ("KGV 2027", "pe_fwd", 11, "0.0"), ("Gewinn 2027 %", "eps_growth", 15, "0.0"),
     ("Umsatz 2027 %", "rev_growth", 15, "0.0"), ("FCF-Rendite %", "fcf_yield", 14, "0.0"), ("Schulden/EBITDA", "debt_ebitda", 16, "0.0"),
     ("Abstand Kursziel %", "upside", 18, "0.0"), ("Status", "status", 30, "@"), ("Anmerkung", None, 70, "@")]
wb = Workbook(); ws = wb.active; ws.title = "Alle 100"
ws["A1"] = "Aktien-Screening: 100 Aktien, Stand 24.12.2026"; ws["A1"].font = Font(bold=True, size=14)
ws["A2"] = "Punkte 0-100: 45 % Bewertung, 25 % Wachstum, 20 % Qualitaet, 10 % Analystenziel. Quelle: stockanalysis.com (S&P Global). Keine Anlageberatung."
for j, (h, _, w, _) in enumerate(C, 1):
    c = ws.cell(4, j, h); c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F4E79")
    c.alignment = Alignment(horizontal="center", vertical="center"); ws.column_dimensions[L(j)].width = w
for i, r in enumerate(R, 1):
    for j, (h, k, _, f) in enumerate(C, 1):
        v = (i if r["status"] == "ok" else None) if h == "Rang" else NOTE.get(r["ticker"]) if h == "Anmerkung" else r[k]
        if f not in ("@", "0") and v not in (None, ""): v = float(v)
        c = ws.cell(4 + i, j, v if v != "" else None); c.number_format = f
        if r["ticker"] in TOP: c.fill = PatternFill("solid", fgColor="BDD7EE"); c.font = Font(bold=True)
ws.freeze_panes = "C5"; ws.auto_filter.ref = f"A4:{L(len(C))}{4 + len(R)}"
ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(H / "Aktien_Screening_2026-12-24.xlsx"); print(len(R), "Zeilen")
