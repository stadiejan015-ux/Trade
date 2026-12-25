"""Schreibt die 25 Aktien, alle 1000 Bewertungen und die Regeln in eine Excel-Datei."""
import csv, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
H = Path(__file__).parent; sys.argv = ["x", "--test"]
import robust                                              # Basisliste und Stabilitaet
R = list(csv.DictReader(open(H / "stufe2.csv"))); D = {r["ticker"]: r for r in R}
LAND = {"United States": "USA", "Brazil": "Brasilien", "Canada": "Kanada", "China": "China"}
# Kuerzel: (Geschaeft, Warum interessant, Groesstes Risiko)
T = {
"EQH": ("Lebensversicherung", "Fusion mit Corebridge zum 1.1.2027, neues Kürzel ab 4.1.: EQF; soll 500 Mio. $ pro Jahr sparen", "Fusion kann haken; Lebensversicherer sind generell billig (MetLife: KGV 8)"),
"STRL": ("Bau für Rechenzentren", "Auftragsbestand 6,1 Mrd. $; Aktie nach starkem Kurssturz günstig", "Hängt am KI-Bauboom; Marge gerät unter Druck"),
"NVDA": ("KI-Chips", "Umsatz zuletzt +103 %, trotzdem KGV unter 9", "KI-Ausgaben könnten nachlassen; Exportregeln für China"),
"PDD": ("Onlinehandel (Temu)", "Sehr niedriges KGV, hoher Geldzufluss", "Umsatz im 3. Quartal nicht mehr gewachsen; Temu-Geschäft -12 %; China-Regeln"),
"LPLA": ("Plattform für Finanzberater", "Gewinn über Erwartung; Kurs fiel Ende Oktober rund 15 % an einem Tag", "Weniger neue Berater; Angst vor KI und sinkenden Zinserträgen"),
"AMG": ("Vermögensverwaltung", "Rekord von 974 Mrd. $ verwaltetem Geld, starke Zuflüsse", "Fallende Börsen drücken die Gebühren"),
"EXPE": ("Reiseportal", "KGV 9,5; Gewinnmarge steigt; Prognose 2026 angehoben", "Vorsichtiger Ausblick fürs 4. Quartal; KI-Reiseassistenten"),
"JBL": ("Auftragsfertiger für Elektronik", "Prognose im Dezember angehoben; KI-Umsatz +92 % erwartet", "Hängt am KI-Boom; dünne Marge; Kurs sprang schon rund 20 %"),
"YMM": ("Lkw-Vermittlung in China", "Gewinn im 3. Quartal +49 %, hoher Geldzufluss", "Schwacher Ausblick fürs 4. Quartal; China-Regeln"),
"DELL": ("Computer und KI-Server", "Auftragsbestand für KI-Server 132 Mrd. $", "Kurs in einem Jahr fast verdreifacht; geringe Marge bei KI-Servern"),
"ZTO": ("Paketdienst in China", "Marktführer mit 20 % Anteil; Preise steigen wieder", "Alibaba verkauft Anteile; Preiskampf könnte zurückkommen"),
"FIX": ("Gebäudetechnik für Rechenzentren", "Auftragsbestand 17,8 Mrd. $; erwartet 2027 rund 25 % Wachstum", "Teuerste Aktie der Liste (KGV 17,7); hängt am KI-Bauboom"),
"SBS": ("Wasserversorger São Paulo", "Privatisiert; Tarif steigt im Januar um 6,2 %", "Politik und Währung in Brasilien; nur 6 Analysten"),
"SYF": ("Kreditkarten", "KGV 6; Kreditausfälle zuletzt gesunken (4,79 %)", "Zinsobergrenze für Kreditkarten in der Diskussion; Rezession"),
"DECK": ("Schuhe (Hoka, Ugg)", "KGV 9,5 bei hoher Marge", "Wachstum kühlt ab: Umsatz zuletzt nur +3,5 %"),
"HALO": ("Biotechnik, Lizenzen", "Lizenzeinnahmen wachsen zweistellig", "Niederlage vor Gericht in Deutschland im November; nur 16 % bis zum Kursziel"),
"BKNG": ("Reiseportal", "Übernachtungen +7 %; hoher Geldzufluss", "KI-Reiseassistenten; Expedia ist nach Zahlen günstiger"),
"KNX": ("Lkw-Spedition", "Frachtpreise steigen wieder (+9,7 %)", "Gewinnsprung 2027 ist noch nicht verdient; hängt an der Konjunktur"),
"HBM": ("Kupferbergbau", "Neue große Kupfermine in Arizona im Bau", "Kupferpreis; Marge schon doppelt so hoch wie üblich"),
"NBIX": ("Medikamente fürs Nervensystem", "Umsatz im 3. Quartal +41 %", "Preisdruck in den USA; Gewinnschätzungen gehen stark auseinander"),
"JLL": ("Immobiliendienstleister", "Rekordgewinn im 3. Quartal; Aktienrückkauf über 500 Mio. $", "Höhere Zinsen bremsen Immobiliengeschäfte"),
"ABEV": ("Brauerei", "Gewinn je Aktie +15 %; hohe Ausschüttung", "Kaum Mengenwachstum; Analysten eher skeptisch"),
"DVA": ("Dialysezentren", "Mehr Behandlungen für 2027 erwartet", "Schulden; weniger gut zahlende Privatpatienten"),
"FCX": ("Kupferbergbau", "Mine Grasberg soll bis Ende 2027 wieder voll laufen", "Fällt der Kupferpreis, fällt der Gewinn; Verzögerung bei Grasberg"),
"TIMB": ("Mobilfunk Brasilien", "FCF-Rendite 18 %; zwei Banken stuften im November hoch", "Nur 12 % bis zum Kursziel; Währung; knappste Aufnahme"),
}
PICK = robust.base; assert set(PICK) == set(T), set(PICK) ^ set(T)
stab = {t: round(100 * robust.n[t] / robust.N) for t in PICK}
HEAD, GREEN, GREY = (PatternFill("solid", fgColor=c) for c in ("1F4E79", "E2EFDA", "F2F2F2")); LINE = Border(bottom=Side(style="thin", color="D9D9D9"))
def head(ws, row, cols):
    for j, (h, w) in enumerate(cols, 1):
        c = ws.cell(row, j, h); c.font = Font(bold=True, color="FFFFFF"); c.fill = HEAD; c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); ws.column_dimensions[L(j)].width = w
    ws.row_dimensions[row].height = 48
f = lambda v: float(v) if v not in ("", None) else None
wb = Workbook(); ws = wb.active; ws.title = "Top 25"
ws["A1"] = "25 günstige Aktien mit Potenzial für 2027"; ws["A1"].font = Font(bold=True, size=14)
ws["A2"] = "Auswahl aus den 1.000 größten Aktien an US-Börsen, Kurse vom 24.12.2026. Vorauswahl, keine Anlageberatung."
ws["A3"] = "Stabilität = wie oft die Aktie bei 3.000 zufällig veränderten Gewichtungen in der Liste bleibt. Grün = mindestens 90 %."
head(ws, 5, [("Rang", 6), ("Kürzel", 8), ("Firma", 30), ("Geschäft", 27), ("Land", 10), ("Kurs $", 10), ("KGV 2027", 9), ("Gewinn 2027 %", 10), ("Umsatz 2027 %", 10), ("Bis Kursziel %", 10), ("Punkte", 8), ("Stabilität %", 10), ("Warum interessant", 46), ("Größtes Risiko", 46)])
for i, t in enumerate(PICK, 1):
    r = D[t]; v = [i, t, r["name"], T[t][0], LAND.get(r["country"], r["country"]), f(r["price"]), f(r["pe_fwd"]), f(r["eps_growth"]), f(r["rev_growth"]), f(r["upside"]), f(r["score"]), stab[t], T[t][1], T[t][2]]
    for j, x in enumerate(v, 1):
        c = ws.cell(5 + i, j, x); c.border = LINE; c.alignment = Alignment(vertical="center", wrap_text=j in (3, 4, 13, 14), horizontal="center" if j in (1, 2) else "left" if j in (13, 14) else None, indent=1 if j in (13, 14) else 0)
        c.number_format = {6: "#,##0.00", 7: "0.0", 8: "0", 9: "0", 10: "0", 11: "0.0", 12: "0"}.get(j, "General")
    ws.cell(5 + i, 2).font = Font(bold=True); ws.row_dimensions[5 + i].height = 32
    if stab[t] >= 90: ws.cell(5 + i, 12).fill = GREEN
ws.freeze_panes = "D6"
w2 = wb.create_sheet("Alle 1000"); K = [("Kürzel", "ticker", 9), ("Firma", "name", 38), ("Branche", "sector", 19), ("Ergebnis", "status", 62), ("Punkte", "score", 9), ("Kurs $", "price", 11), ("KGV 2027", "pe_fwd", 10), ("Gewinn 2027 %", "eps_growth", 11), ("Umsatz 2027 %", "rev_growth", 11), ("FCF-Rendite %", "fcf_yield", 11), ("Schulden/ EBITDA", "debt_ebitda", 11), ("Bis Kursziel %", "upside", 11), ("Analysten", "analysts", 10)]
head(w2, 1, [(h, w) for h, _, w in K])
for i, r in enumerate(R, 2):
    for j, (_, k, _) in enumerate(K, 1):
        x = r[k] if j < 5 else f(r[k])
        if k == "status": x = "Top 25" if r["ticker"] in T else {"ok": "bestanden"}.get(x, x)
        c = w2.cell(i, j, x); c.number_format = "#,##0.00" if k == "price" else "0" if k == "analysts" else "0.0" if j > 4 else "General"
        if r["ticker"] in T: c.fill = GREEN
w2.freeze_panes = "C2"; w2.auto_filter.ref = f"A1:{L(len(K))}{len(R) + 1}"
w3 = wb.create_sheet("Regeln"); w3.column_dimensions["A"].width = 130
for i, z in enumerate((H / "REGELN.md").read_text().splitlines(), 1): w3.cell(i, 1, z.replace("**", "").lstrip("# ")).alignment = Alignment(wrap_text=True)
for w in (ws, w2): w.page_setup.orientation = "landscape"; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(H / "Top25_aus_1000_Aktien_2026-12-24.xlsx"); print("gespeichert", len(R), "Aktien,", len(PICK), "Auswahl")
