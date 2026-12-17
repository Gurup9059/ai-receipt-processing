
import pandas as pd
from src.database import get_connection

CSV_FILE = "data/processed/validated_receipts_with_confidence.csv"

df = pd.read_csv(CSV_FILE)

# Safety checks
if len(df) != 200:
    raise ValueError(f"Expected 200 receipts, found {len(df)}")

if df["image_file"].isna().any():
    raise ValueError("Missing image_file values")

if df["image_file"].duplicated().any():
    raise ValueError("Duplicate image_file values found")

required_columns = [
    "image_file",
    "confidence_status",
    "confidence_reason",
    "validation_status",
    "review_reason",
    "invalid_reason"
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Missing CSV columns: {missing}")

connection = get_connection()
cursor = connection.cursor()

try:
    cursor.execute("SELECT image_file FROM receipts")
    database_files = {row[0] for row in cursor.fetchall()}

    csv_files = set(df["image_file"].astype(str))
    missing_files = csv_files - database_files

    if missing_files:
        raise ValueError(
            f"{len(missing_files)} CSV receipts not found in MySQL: "
            f"{sorted(missing_files)}"
        )

    query = """
        UPDATE receipts
        SET
            confidence_status = %s,
            confidence_reason = %s,
            validation_status = %s,
            validation_review_reason = %s,
            invalid_reason = %s
        WHERE image_file = %s
    """

    for _, row in df.iterrows():
        values = (
            row["confidence_status"],
            None if pd.isna(row["confidence_reason"]) else row["confidence_reason"],
            row["validation_status"],
            None if pd.isna(row["review_reason"]) else row["review_reason"],
            None if pd.isna(row["invalid_reason"]) else row["invalid_reason"],
            row["image_file"]
        )
        cursor.execute(query, values)

    connection.commit()

    print("SYNC SUCCESSFUL")
    print("CSV receipts:", len(df))
    print("Matched database receipts:", len(csv_files))
    print("VALID:", (df["validation_status"] == "VALID").sum())
    print("REVIEW:", (df["validation_status"] == "REVIEW").sum())
    print("INVALID:", (df["validation_status"] == "INVALID").sum())
    print("Extra database rows were not modified.")

except Exception:
    connection.rollback()
    raise

finally:
    cursor.close()
    connection.close()
