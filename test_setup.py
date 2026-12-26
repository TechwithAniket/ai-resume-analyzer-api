from pathlib import Path
import pandas as pd
from resume_parser import extract_text_from_pdf

# 1. Test PDF parsing on the first IT resume automatically
it_folder = Path("data/data/INFORMATION-TECHNOLOGY")
first_pdf = next(it_folder.glob("*.pdf"))

print(f"📄 Testing PDF: {first_pdf.name}")
pdf_text = extract_text_from_pdf(first_pdf)
print("Preview (first 300 chars):\n", pdf_text[:300])
print(f"Total characters extracted: {len(pdf_text)}\n")

# 2. Test loading the full CSV dataset
df = pd.read_csv("Resume/Resume.csv")
print("📊 CSV Loaded Successfully!")
print("Shape (rows, cols):", df.shape)
print("Columns:", df.columns.tolist())
print("\nTop 5 Categories:\n", df['Category'].value_counts().head())