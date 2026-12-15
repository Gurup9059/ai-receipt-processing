
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

from src.database import get_receipts

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AI Receipt Processing Dashboard",
    page_icon="🧾",
    layout="wide"
)

st.title("🧾 AI Receipt Processing Dashboard")
st.caption("AI-powered receipt extraction, validation and analytics")

# =====================================================
# 2. FILE PATHS
# =====================================================

IMAGE_FOLDER = Path("data/test/images")
OCR_TEXT_FOLDER = Path("data/processed/ocr_text")

# =====================================================
# 3. LOAD DATA FROM MYSQL
# =====================================================

@st.cache_data(ttl=30)
def load_data():
    return get_receipts()


if st.sidebar.button("🔄 Refresh Database Data"):
    st.cache_data.clear()
    st.rerun()


try:
    df = load_data()
   

    # Exclude the extra API test record
    df = df[df["validation_status"].notna()].copy()

    st.sidebar.success("Connected to MySQL")
    
except Exception as e:
    st.error(f"Could not load data from MySQL: {e}")
    st.stop()


if df.empty:
    st.warning("No receipt records found in MySQL.")
    st.stop()


# =====================================================
# 4. DATA PREPROCESSING
# =====================================================

required_columns = [
    "image_file",
    "merchant_name",
    "receipt_date",
    "total_amount",
    "tax_amount",
    "currency",
    "quality_status"
]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    st.error(f"Missing required columns: {missing_columns}")
    st.stop()


df["total_amount"] = pd.to_numeric(
    df["total_amount"], errors="coerce"
)

df["tax_amount"] = pd.to_numeric(
    df["tax_amount"], errors="coerce"
)

df["receipt_date"] = pd.to_datetime(
    df["receipt_date"],
    errors="coerce",
    dayfirst=True
)

# =====================================================
# 5. SIDEBAR FILTERS
# =====================================================

st.sidebar.title("🔎 Dashboard Filters")

statuses = sorted(
    df["quality_status"].dropna().unique().tolist()
)

selected_statuses = st.sidebar.multiselect(
    "Quality Status",
    options=statuses,
    default=statuses
)

filtered_df = df[
    df["quality_status"].isin(selected_statuses)
    | df["quality_status"].isna()
].copy()

currencies = sorted(
    filtered_df["currency"].dropna().unique().tolist()
)

selected_currencies = st.sidebar.multiselect(
    "Currency",
    options=currencies,
    default=currencies
)

include_missing_currency = st.sidebar.checkbox(
    "Include receipts with missing currency",
    value=True
)

currency_mask = filtered_df["currency"].isin(
    selected_currencies
)

if include_missing_currency:
    currency_mask |= filtered_df["currency"].isna()

filtered_df = filtered_df[currency_mask].copy()


# =====================================================
# 6. RECEIPT PROCESSING OVERVIEW
# =====================================================

st.subheader("📊 Receipt Processing Overview")

col1, col2, col3, col4 = st.columns(4)

total_receipts = len(filtered_df)

passed = (
    filtered_df["quality_status"] == "PASS"
).sum()

passed_with_info = (
    filtered_df["quality_status"] == "PASS_WITH_INFO"
).sum()

need_review = (
    filtered_df["quality_status"] == "REVIEW"
).sum()

col1.metric("Total Receipts", total_receipts)
col2.metric("Passed", passed)
col3.metric("Passed with Info", passed_with_info)
col4.metric("Need Review", need_review)

st.divider()


# =====================================================
# 6.1 DATA VALIDATION OVERVIEW
# =====================================================

st.subheader("✅ Data Validation Overview")

validation_col1, validation_col2, validation_col3, validation_col4 = st.columns(4)

validation_total = filtered_df["validation_status"].notna().sum()

validation_passed = (
    filtered_df["validation_status"] == "VALID"
).sum()

validation_review = (
    filtered_df["validation_status"] == "REVIEW"
).sum()

validation_invalid = (
    filtered_df["validation_status"] == "INVALID"
).sum()

validation_col1.metric("Validated Receipts", validation_total)
validation_col2.metric("Valid", validation_passed)
validation_col3.metric("Need Review", validation_review)
validation_col4.metric("Invalid", validation_invalid)

st.divider()


# =====================================================
# 6.2 MANUAL REVIEW REQUIRED
# =====================================================

st.subheader("🔍 Receipts Requiring Manual Review")

review_df = filtered_df[
    filtered_df["validation_status"].isin(["REVIEW", "INVALID"])
].copy()

if not review_df.empty:

    review_columns = [
        "image_file",
        "merchant_name",
        "receipt_date",
        "total_amount",
        "tax_amount",
        "validation_status",
        "validation_review_reason",
        "invalid_reason"
    ]

    st.dataframe(
        review_df[review_columns],
        use_container_width=True,
        hide_index=True
    )

    st.caption(f"{len(review_df)} receipts require manual attention.")

    review_csv = review_df[review_columns].to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Manual Review Report",
        data=review_csv,
        file_name="manual_review_report.csv",
        mime="text/csv"
    )

else:
    st.success("No receipts require manual review.")

st.divider()

# =====================================================
# 6.3 RECEIPT IMAGE PREVIEW
# =====================================================

st.subheader("🖼️ Review Receipt Image")

if not review_df.empty:

    selected_image = st.selectbox(
        "Select a receipt to inspect",
        review_df["image_file"].tolist()
    )

    image_path = IMAGE_FOLDER / selected_image

    if image_path.exists():

        selected_receipt = review_df[
            review_df["image_file"] == selected_image
        ].iloc[0]

        col1, col2 = st.columns(2)

        with col1:
            st.image(
                str(image_path),
                caption=selected_image,
                use_container_width=True
            )

        with col2:
            st.write("### Receipt Details")
            st.write("Merchant:", selected_receipt["merchant_name"])
            st.write("Date:", selected_receipt["receipt_date"])
            st.write("Total:", selected_receipt["total_amount"])
            st.write("Tax:", selected_receipt["tax_amount"])
            st.write("Validation:", selected_receipt["validation_status"])
            st.write(
                "Review Reason:",
                selected_receipt["validation_review_reason"]
            )
            st.write(
                "Invalid Reason:",
                selected_receipt["invalid_reason"]
            )

    else:
        st.warning("Receipt image not found.")





# =====================================================
# 7. SPENDING ANALYTICS
# =====================================================

st.subheader("💰 Spending Analytics")

metric_col1, metric_col2, metric_col3 = st.columns(3)

valid_totals = filtered_df.dropna(
    subset=["total_amount"]
).copy()

valid_tax = filtered_df.dropna(
    subset=["tax_amount"]
).copy()

# Normalize currency labels without combining different currencies
valid_totals["currency"] = (
    valid_totals["currency"]
    .fillna("Unknown")
    .astype(str)
    .str.strip()
    .replace("", "Unknown")
)

valid_tax["currency"] = (
    valid_tax["currency"]
    .fillna("Unknown")
    .astype(str)
    .str.strip()
    .replace("", "Unknown")
)

# Calculate receipt totals and averages separately by currency
currency_totals = (
    valid_totals.groupby("currency")["total_amount"]
    .agg(total="sum", average="mean", count="count")
    .reset_index()
)

# Calculate tax separately by currency
currency_tax = (
    valid_tax.groupby("currency")["tax_amount"]
    .sum()
    .reset_index()
)

metric_col1.metric(
    "Total Receipts",
    len(filtered_df)
)

with metric_col2:
    st.markdown("**Receipt Amount by Currency**")

    if not currency_totals.empty:
        for _, row in currency_totals.iterrows():
            currency = row["currency"]

            st.write(
                f"**{currency}**"
            )
            st.write(
                f"Total: {row['total']:,.2f} | "
                f"Average: {row['average']:,.2f}"
            )
    else:
        st.write("N/A")

with metric_col3:
    st.markdown("**Extracted Tax by Currency**")

    if not currency_tax.empty:
        for _, row in currency_tax.iterrows():
            st.write(
                f"**{row['currency']}**: "
                f"{row['tax_amount']:,.2f}"
            )
    else:
        st.write("N/A")

st.caption(
    "All monetary totals and averages are calculated separately "
    "by currency. No currency conversion or cross-currency addition "
    "is performed."
)


# =====================================================
# 8. MERCHANT-WISE SPENDING
# =====================================================

st.subheader("🏪 Merchant-wise Spending")

merchant_data = filtered_df.dropna(
    subset=["merchant_name", "total_amount"]
).copy()

if not merchant_data.empty:

    merchant_summary = (
        merchant_data.groupby(
            ["merchant_name", "currency"],
            dropna=False
        )["total_amount"]
        .sum()
        .reset_index()
        .sort_values("total_amount", ascending=False)
        .head(10)
    )

    merchant_summary["currency"] = (
        merchant_summary["currency"].fillna("Unknown")
    )

    fig = px.bar(
        merchant_summary,
        x="merchant_name",
        y="total_amount",
        color="currency",
        barmode="group",
        title="Top 10 Merchant and Currency Groups",
        labels={
            "merchant_name": "Merchant",
            "total_amount": "Spending",
            "currency": "Currency"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No merchant spending data available.")

# =====================================================
# 9. MONTHLY SPENDING TREND
# =====================================================

st.subheader("📅 Monthly Spending Trend")

monthly_df = filtered_df.dropna(
    subset=["receipt_date", "total_amount"]
).copy()

if not monthly_df.empty:

    monthly_df["month"] = (
        monthly_df["receipt_date"]
        .dt.to_period("M")
        .astype(str)
    )

    monthly_summary = (
        monthly_df.groupby(
            ["month", "currency"],
            dropna=False
        )["total_amount"]
        .sum()
        .reset_index()
    )

    monthly_summary["currency"] = (
        monthly_summary["currency"].fillna("Unknown")
    )

    fig = px.line(
        monthly_summary,
        x="month",
        y="total_amount",
        color="currency",
        markers=True,
        title="Monthly Spending by Currency",
        labels={
            "month": "Month",
            "total_amount": "Spending",
            "currency": "Currency"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No monthly spending data available.")

# =====================================================
# 10. CURRENCY DISTRIBUTION
# =====================================================

st.subheader("💱 Currency Distribution")

currency_data = (
    filtered_df["currency"]
    .fillna("Not Extracted")
    .value_counts()
    .reset_index()
)

currency_data.columns = [
    "currency",
    "receipt_count"
]

if not currency_data.empty:

    fig = px.pie(
        currency_data,
        names="currency",
        values="receipt_count",
        title="Receipts by Currency",
        hole=0.4
    )

    st.plotly_chart(fig, use_container_width=True)

# =====================================================
# 11. RECEIPT DETAILS TABLE
# =====================================================

st.divider()

st.subheader("📋 Extracted Receipt Details")

display_columns = [
    "image_file",
    "merchant_name",
    "merchant_address",
    "receipt_date",
    "receipt_time",
    "total_amount",
    "tax_amount",
    "currency",
    "quality_status"
]

display_columns = [
    col for col in display_columns
    if col in filtered_df.columns
]

st.dataframe(
    filtered_df[display_columns],
    use_container_width=True,
    hide_index=True
)

# =====================================================
# 12. INDIVIDUAL RECEIPT INSPECTION
# =====================================================

st.divider()

st.subheader("🔍 Individual Receipt Inspection")

if not filtered_df.empty:

    receipt_options = (
        filtered_df["image_file"]
        .dropna()
        .astype(str)
        .tolist()
    )

    if receipt_options:

        selected_receipt = st.selectbox(
            "Select a receipt to inspect",
            options=receipt_options
        )

        receipt_row = filtered_df[
            filtered_df["image_file"].astype(str)
            == selected_receipt
        ].iloc[0]

        image_col, details_col = st.columns(2)

        with image_col:

            st.write("### Original Receipt Image")

            image_path = IMAGE_FOLDER / selected_receipt

            if image_path.exists():

                st.image(
                    str(image_path),
                    caption=selected_receipt,
                    use_container_width=True
                )

            else:
                st.warning("Original receipt image not found.")

        with details_col:

            st.write("### Extracted Information")

            fields = [
                "merchant_name",
                "merchant_address",
                "receipt_date",
                "receipt_time",
                "total_amount",
                "tax_amount",
                "currency",
                "quality_status"
            ]

            for field in fields:

                if field in filtered_df.columns:

                    value = receipt_row[field]

                    if pd.isna(value):
                        value = "Not extracted"

                    st.write(
                        f"**{field.replace('_', ' ').title()}:** {value}"
                    )

            if "review_reason" in filtered_df.columns:

                st.write("### Review Reason")

                value = receipt_row["review_reason"]

                st.write(
                    value if pd.notna(value) else "None"
                )

            if "info_reason" in filtered_df.columns:

                st.write("### Additional Information")

                value = receipt_row["info_reason"]

                st.write(
                    value if pd.notna(value) else "None"
                )

        # -------------------------------------------------
        # Raw PaddleOCR Text
        # -------------------------------------------------

        st.divider()

        st.write("### 📝 Raw PaddleOCR Text")

        ocr_file = (
            OCR_TEXT_FOLDER /
            f"{Path(selected_receipt).stem}.txt"
        )

        if ocr_file.exists():

            try:
                ocr_text = ocr_file.read_text(
                    encoding="utf-8"
                )

                if ocr_text.strip():

                    with st.expander(
                        "View original OCR-extracted text",
                        expanded=False
                    ):

                        st.text_area(
                            "PaddleOCR output",
                            value=ocr_text,
                            height=300,
                            disabled=True
                        )

                        st.download_button(
                            label="Download OCR text",
                            data=ocr_text,
                            file_name=(
                                f"{Path(selected_receipt).stem}_ocr.txt"
                            ),
                            mime="text/plain",
                            key=(
                                f"download_ocr_"
                                f"{Path(selected_receipt).stem}"
                            )
                        )

                else:
                    st.warning("The OCR text file is empty.")

            except Exception as e:
                st.error(f"Could not read OCR text: {e}")

        else:
            st.warning(f"OCR text file not found: {ocr_file}")

    else:
        st.info("No receipt images available.")

else:
    st.info("No receipts match the selected filters.")

# =====================================================
# 13. CSV DOWNLOAD
# =====================================================

st.divider()

st.subheader("📥 Download Results")

csv_data = filtered_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Filtered Receipt Results",
    data=csv_data,
    file_name="receipt_results.csv",
    mime="text/csv"
)

# =====================================================
# 14. FOOTER
# =====================================================

st.divider()

st.caption(
    "AI Receipt Processing System | "
    "PaddleOCR + Gemini 2.5 Flash + "
    "Python + MySQL + Streamlit"
)
