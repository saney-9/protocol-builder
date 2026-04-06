import docx
import openpyxl
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

docs_dir = r'C:\Users\saney\Desktop\srikanth\clinical_projects\protocol writter\docs'

# Read all docx files
for fname in ['Background.docx', 'clinical_protocol_full_document.docx', 'requirements.docx']:
    fpath = os.path.join(docs_dir, fname)
    print(f"\n{'='*80}")
    print(f"FILE: {fname}")
    print(f"{'='*80}")
    doc = docx.Document(fpath)
    for p in doc.paragraphs:
        if p.text.strip():
            print(p.text)

# Read all xlsx files
for fname in ['competitive_analysis.xlsx', 'standards.xlsx']:
    fpath = os.path.join(docs_dir, fname)
    print(f"\n{'='*80}")
    print(f"FILE: {fname}")
    print(f"{'='*80}")
    wb = openpyxl.load_workbook(fpath)
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        print(f"\n--- Sheet: {sheet_name} ---")
        for row in ws.iter_rows(values_only=True):
            vals = [str(c) if c is not None else '' for c in row]
            print(' | '.join(vals))
