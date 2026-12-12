import pandas as pd
from src.database import save_receipt

CSV_FILE = "data/processed/quality_check_results.csv"

df = pd.read_csv(CSV_FILE)

for _, row in df.iterrows():
    result = row.astype(object).where(pd.notna(row), None).to_dict()
    save_receipt(result)

print(f"SUCCESS: Updated {len(df)} receipts with quality information.")