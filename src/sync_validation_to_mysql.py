
import pandas as pd

from src.database import get_connection

INPUT_FILE = "data/processed/validated_receipts.csv"


def sync_validation():
    df = pd.read_csv(INPUT_FILE)

    required_columns = [
        "image_file",
        "validation_status",
        "review_reason",
        "invalid_reason"
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

    df = df[required_columns].copy()

    if df["image_file"].isna().any():
        raise ValueError("Some receipts have no image_file.")

    if df["image_file"].duplicated().any():
        raise ValueError("Duplicate image_file values found.")

    if len(df) != 200:
        raise ValueError(
            f"Expected 200 receipts, but found {len(df)}. Sync stopped."
        )

    connection = get_connection()
    cursor = connection.cursor()

    try:
        placeholders = ", ".join(["%s"] * len(df))

        cursor.execute(
            f"SELECT COUNT(*) FROM receipts "
            f"WHERE image_file IN ({placeholders})",
            tuple(df["image_file"])
        )

        matched_count = cursor.fetchone()[0]

        if matched_count != len(df):
            raise ValueError(
                f"Only {matched_count} of {len(df)} receipts "
                "matched MySQL. Sync stopped."
            )

        query = """
            UPDATE receipts
            SET
                validation_status = %s,
                validation_review_reason = %s,
                invalid_reason = %s
            WHERE image_file = %s
        """

        values = [
            (
                row.validation_status,
                row.review_reason if pd.notna(row.review_reason) else None,
                row.invalid_reason if pd.notna(row.invalid_reason) else None,
                row.image_file
            )
            for row in df.itertuples(index=False)
        ]

        cursor.executemany(query, values)
        connection.commit()

        print("========== VALIDATION SYNC ==========")
        print(f"Receipts matched: {matched_count}")
        print(f"Receipts synchronized: {len(values)}")
        print(df["validation_status"].value_counts().to_string())
        print("=====================================")

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    sync_validation()
