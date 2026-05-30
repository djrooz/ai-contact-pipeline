"""
Run this script once to generate a sample Excel brief for testing:
  python create_sample_brief.py
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

wb = openpyxl.Workbook()

# === INFO SHEET ===
ws_info = wb.active
ws_info.title = "info"

header_fill = PatternFill("solid", fgColor="1F4E79")
header_font = Font(color="FFFFFF", bold=True)

info_data = [
    ("Parameter", "Value", "Notes"),
    ("Geography", "Italy", "HQ must be in country"),
    ("HQ Required", "Yes", ""),
    ("Industry", "Cosmetics, Personal Care, Fragrances", "Only core/profiling companies"),
    ("Industry Strict", "Yes", "Must be 80%+ of business"),
    ("Revenue Min", "$250M+", "Annual revenue threshold"),
    ("Job Levels", "Director, VP, C-Level", "Target seniority"),
    ("Job Functions", "Product, Strategy, IT, Digital Transformation, Innovation, R&D, Quality, Compliance, Sourcing, NPD", ""),
    ("Limit Per Company", "2", "Max contacts per company"),
    ("Target Count", "30", "Total contacts needed"),
    ("Deadline", "2026-06-30", ""),
]

for row_idx, row in enumerate(info_data, 1):
    for col_idx, value in enumerate(row, 1):
        cell = ws_info.cell(row=row_idx, column=col_idx, value=value)
        if row_idx == 1:
            cell.fill = header_fill
            cell.font = header_font

ws_info.column_dimensions['A'].width = 22
ws_info.column_dimensions['B'].width = 70
ws_info.column_dimensions['C'].width = 35

# === SUP SHEET ===
ws_sup = wb.create_sheet("sup")

sup_data = [
    ("Company Name", "Notes"),
    ("L'Oréal", "Global cosmetics giant"),
    ("Estée Lauder", ""),
    ("Coty Inc", ""),
    ("Henkel AG", ""),
    ("Beiersdorf AG", ""),
    ("Unilever", "FMCG conglomerate"),
    ("Procter & Gamble", ""),
    ("LVMH", "Luxury group, all beauty subsidiaries"),
    ("Kering", "Fashion/beauty group"),
    ("Shiseido", "Japanese cosmetics"),
    ("Revlon", ""),
    ("Avon Products", ""),
    ("Mary Kay", ""),
    ("Oriflame", ""),
    ("Amway", ""),
    ("Inter Parfums", ""),
    ("Prestige Consumer Healthcare", ""),
    ("Church & Dwight", ""),
    ("Energizer Holdings", ""),
    ("Spectrum Brands", ""),
    ("Central Garden & Pet", ""),
    ("Edgewell Personal Care", ""),
    ("Prestige Brands Holdings", ""),
    ("Revlon Consumer Products", ""),
    ("Alberto Culver", ""),
    ("Chattem", ""),
    ("Neutrogena", "J&J subsidiary"),
    ("Aveeno", "J&J subsidiary"),
    ("Johnson & Johnson Consumer", ""),
    ("Reckitt Benckiser", ""),
    ("Colgate-Palmolive", ""),
    ("Sara Lee", ""),
    ("Dial Corporation", ""),
    ("Playtex Products", ""),
    ("Sun Products", ""),
    ("Prestige International", ""),
    ("Parfums de Coeur", ""),
    ("Revlon Professional", ""),
    ("OPI Products", ""),
    ("Sally Beauty", ""),
    ("Regis Corporation", ""),
    ("Ulta Beauty", "Retailer"),
    ("Sephora", "LVMH retailer"),
    ("Douglas Holding", "Retailer"),
]

for row_idx, row in enumerate(sup_data, 1):
    for col_idx, value in enumerate(row, 1):
        cell = ws_sup.cell(row=row_idx, column=col_idx, value=value)
        if row_idx == 1:
            cell.fill = header_fill
            cell.font = header_font

ws_sup.column_dimensions['A'].width = 35
ws_sup.column_dimensions['B'].width = 30

wb.save("sample_brief.xlsx")
print("sample_brief.xlsx created successfully")
print("  Upload this file to test the pipeline")
