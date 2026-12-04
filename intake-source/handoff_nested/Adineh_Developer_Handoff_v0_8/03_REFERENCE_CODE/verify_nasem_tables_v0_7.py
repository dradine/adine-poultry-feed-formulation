"""Independent transcription check for NASEM 2026 Table 14-1 and 14-3.
Requires pypdf and openpyxl. Run from package root with the paths below adjusted
if the source files are stored elsewhere.
"""
from pathlib import Path
import re, json, hashlib
from pypdf import PdfReader
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
# Works both in the R&D workspace (references/) and in the packaged Continuity ZIP.
REF_DIR = ROOT / "references" if (ROOT / "references").exists() else ROOT / "06_NASEM_AND_RESEARCH"
PDF = REF_DIR / "NASEM2026_user_provided_working_copy.pdf"
XLSX = REF_DIR / "Adineh_NASEM2026_Reference_v0_5_5_UserScopeOverlay_v0_6.xlsx"
reader = PdfReader(str(PDF))
wb = load_workbook(XLSX, data_only=True, read_only=True)

# Table 14-1: pages 381-382 (zero-based PDF indices 380-381).
pdf14_1 = {}
for idx in (380, 381):
    for line in (reader.pages[idx].extract_text() or "").splitlines():
        if re.match(r"^\s*\d{1,2}\s", line):
            tokens = [x.replace(",", "") for x in line.split()]
            if len(tokens) == 11:
                vals = [float(x) for x in tokens]
                pdf14_1[int(vals[0])] = vals
ws = wb["NASEM_14-1_Lys"]
diffs14_1 = []
for row in ws.iter_rows(values_only=True):
    try:
        day = int(row[0])
    except (ValueError, TypeError):
        continue
    for col, (a, b) in enumerate(zip(row[:11], pdf14_1[day])):
        if abs(float(a) - float(b)) > 1e-8:
            diffs14_1.append({"day": day, "column": col, "workbook": a, "pdf": b})

# Table 14-3: pages 385-386 (indices 384-385), 11 AA rows x five bands.
pdf14_3 = {}
for idx in (384, 385):
    for line in (reader.pages[idx].extract_text() or "").splitlines():
        m = re.match(r"^(Sulfur amino acids|Methionine|Lys|Threonine|Valine|Isoleucine|Arginine|Tryptophan|Leucine|Histidine|Phenylalanine)\s+(.+)$", line.strip())
        if not m:
            continue
        try:
            vals = [float(x.replace(",", "")) for x in m.group(2).split()]
        except ValueError:
            continue
        if len(vals) == 10:
            pdf14_3[m.group(1)] = vals
label_map = {
    "Sulfur amino acids (Met+Cys)": "Sulfur amino acids", "Methionine": "Methionine",
    "Lysine": "Lys", "Threonine": "Threonine", "Valine": "Valine",
    "Isoleucine": "Isoleucine", "Arginine": "Arginine", "Tryptophan": "Tryptophan",
    "Leucine": "Leucine", "Histidine": "Histidine", "Phenylalanine": "Phenylalanine",
}
bands = [(0,600),(601,1600),(1601,2800),(2801,3600),(3601,4300)]
ws = wb["NASEM_14-3_SID"]
diffs14_3 = []
records14_3 = 0
for row in ws.iter_rows(values_only=True):
    if row[0] not in label_map:
        continue
    label = label_map[row[0]]
    band_idx = bands.index((int(row[1]), int(row[2])))
    values = pdf14_3[label]
    expected_pct, expected_mg = values[2*band_idx], values[2*band_idx+1]
    records14_3 += 1
    if abs(float(row[3])-expected_pct) > 1e-8 or abs(float(row[4])-expected_mg) > 1e-8:
        diffs14_3.append({"aa": row[0], "band": bands[band_idx], "pct": [row[3],expected_pct], "mg_d": [row[4],expected_mg]})

result = {
    "pdf_pages": len(reader.pages),
    "pdf_sha256": hashlib.sha256(PDF.read_bytes()).hexdigest(),
    "workbook_sha256": hashlib.sha256(XLSX.read_bytes()).hexdigest(),
    "table_14_1": {"daily_rows": len(pdf14_1), "numeric_values_compared": len(pdf14_1)*11, "differences": diffs14_1, "status": "PASS" if len(pdf14_1)==56 and not diffs14_1 else "FAIL"},
    "table_14_3": {"amino_acid_rows": len(pdf14_3), "band_records_compared": records14_3, "numeric_values_compared": records14_3*2, "differences": diffs14_3, "status": "PASS" if len(pdf14_3)==11 and records14_3==55 and not diffs14_3 else "FAIL"},
}
print(json.dumps(result, ensure_ascii=False, indent=2))
if result["table_14_1"]["status"] != "PASS" or result["table_14_3"]["status"] != "PASS":
    raise SystemExit(1)
