
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Create and return a MySQL database connection."""

    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        database=os.getenv("MYSQL_DATABASE"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD")
    )


def save_receipt(result):
    """Insert or update a receipt, including confidence and performance metrics."""

    connection = get_connection()
    cursor = connection.cursor()

    query = """
        INSERT INTO receipts (
            merchant_name,
            merchant_address,
            receipt_date,
            receipt_time,
            total_amount,
            tax_amount,
            currency,
            image_file,
            status,
            error,
            quality_status,
            review_reason,
            info_reason,
            confidence_status,
            confidence_reason,
            prompt_token_count,
            candidates_token_count,
            total_token_count,
            processing_time_seconds
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        )

        ON DUPLICATE KEY UPDATE
            merchant_name = VALUES(merchant_name),
            merchant_address = VALUES(merchant_address),
            receipt_date = VALUES(receipt_date),
            receipt_time = VALUES(receipt_time),
            total_amount = VALUES(total_amount),
            tax_amount = VALUES(tax_amount),
            currency = VALUES(currency),
            status = VALUES(status),
            error = VALUES(error),
            quality_status = VALUES(quality_status),
            review_reason = VALUES(review_reason),
            info_reason = VALUES(info_reason),
            confidence_status = VALUES(confidence_status),
            confidence_reason = VALUES(confidence_reason),
            prompt_token_count = VALUES(prompt_token_count),
            candidates_token_count = VALUES(candidates_token_count),
            total_token_count = VALUES(total_token_count),
            processing_time_seconds = VALUES(processing_time_seconds)
    """

    values = (
        result.get("merchant_name"),
        result.get("merchant_address"),
        result.get("receipt_date"),
        result.get("receipt_time"),
        result.get("total_amount"),
        result.get("tax_amount"),
        result.get("currency"),
        result.get("image_file"),
        result.get("status"),
        result.get("error"),
        result.get("quality_status"),
        result.get("review_reason"),
        result.get("info_reason"),
        result.get("confidence_status"),
        result.get("confidence_reason"),
        result.get("prompt_token_count", 0),
        result.get("candidates_token_count", 0),
        result.get("total_token_count", 0),
        result.get("processing_time_seconds", 0)
    )

    try:
        cursor.execute(query, values)
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


def get_receipts():
    """Retrieve all receipts from MySQL as a Pandas DataFrame."""

    import pandas as pd

    connection = get_connection()

    try:
        query = """
            SELECT
                merchant_name,
                merchant_address,
                receipt_date,
                receipt_time,
                total_amount,
                tax_amount,
                currency,
                image_file,
                status,
                error,
                quality_status,
                review_reason,
                info_reason,
                confidence_status,
                confidence_reason,
                validation_status,
                validation_review_reason,
                invalid_reason,
                prompt_token_count,
                candidates_token_count,
                total_token_count,
                processing_time_seconds
            FROM receipts
            WHERE validation_status IS NOT NULL
            ORDER BY id
        """

        return pd.read_sql(query, connection)

    finally:
        connection.close()
