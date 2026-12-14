
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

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

DATA_FILE = Path("data/processed/quality_check_results.csv")
IMAGE_FOLDER = Path("data/test/images")
OCR_TEXT_FOLDER = Path("data/processed/ocr_text")

# =====================================================
# 3. LOAD DATA
# =====================================================

def create_demo_data():
    """Create fictional records for cloud demonstration."""

    return pd.DataFrame({
        "image_file": [
            "demo_001.jpg",
            "demo_002.jpg",
            "demo_003.jpg",
            "demo_004.jpg",
            "demo_005.jpg"
        ],
        "merchant_name": [
            "ABC Supermarket",
            "City Cafe",
            "Green Pharmacy",
            "Fresh Mart",
            "Daily Needs"
        ],
        "merchant_address": [
            "Chennai",
            "Coimbatore",
            "Bangalore",
            "Chennai",
            "Madurai"
        ],
        "receipt_date": [
            "10/01/2026",
            "12/01/2026",
            "15/01/2026",
            "18/01/2026",
            "20/01/2026"
        ],
        "receipt_time": [
            "10:30 AM",
            "12:15 PM",
            "03:20 PM",
            "06:10 PM",
            "09:00 AM"
        ],
        "total_amount": [
            150.50, 78.00, 245.75, 320.00, 99.50
        ],
        "tax_amount": [
            7.50, 3.00, 12.25, 16.00, 4.50
        ],
        "currency": [
            "INR", "INR", "INR", "INR", "INR"
        ],
        "quality_status": [
            "PASS",
            "PASS",
            "PASS_WITH_INFO",
            "PASS",
            "REVIEW"
        ],
        "review_reason": [
            None, None, None, None, "Demo review record"
        ],
        "info_reason": [
            None, None, "Demo information", None, None
        ]
    })


@st.cache_data
def load_data():
    if DATA_FILE.exists():
        return pd.read_csv(DATA_FILE), False

    return create_demo_data(), True


try:
    df, demo_mode = load_data()

    if demo_mode:
        st.info(
            "Demo mode: Showing fictional sample receipt records. "
            "Actual receipt data is not available in the cloud."
        )

except Exception as e:
    st.error(f"Error loading dataset: {e}")
    st.stop()


if df.empty:
    st.warning("No receipt records found.")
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

currency_mask = filtered_df["currency"].isin(selected_currencies)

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
# 7. SPENDING ANALYTICS
# =====================================================

st.subheader("💰 Spending Analytics")

metric_col1, metric_col2, metric_col3 = st.columns(3)

valid_totals = filtered_df.dropna(subset=["total_amount"])

metric_col1.metric(
    "Receipts with Amount",
    len(valid_totals)
)

metric_col2.metric(
    "Average Receipt Amount",
    f"{valid_totals['total_amount'].mean():,.2f}"
    if not valid_totals.empty else "N/A"
)

metric_col3.metric(
    "Extracted Tax Total",
    f"{filtered_df['tax_amount'].sum():,.2f}"
)

st.caption(
    "Amounts are not converted between currencies. "
    "Compare spending within the same currency only."
)

st.divider()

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

            if demo_mode:
                st.info(
                    "Sample receipt image is not included in demo mode."
                )

            else:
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

                st.write(
                    receipt_row["review_reason"]
                    if pd.notna(receipt_row["review_reason"])
                    else "None"
                )

            if "info_reason" in filtered_df.columns:

                st.write("### Additional Information")

                st.write(
                    receipt_row["info_reason"]
                    if pd.notna(receipt_row["info_reason"])
                    else "None"
                )

        # -------------------------------------------------
        # Raw PaddleOCR Text
        # -------------------------------------------------

        st.divider()
        st.write("### 📝 Raw PaddleOCR Text")

        if demo_mode:
            st.info(
                "Raw OCR text is not available for fictional demo records."
            )

        else:
            ocr_file = (
                OCR_TEXT_FOLDER /
                f"{Path(selected_receipt).stem}.txt"
            )

            if ocr_file.exists():
                try:
                    ocr_text = ocr_file.read_text(encoding="utf-8")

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
    "PaddleOCR + Gemini 2.5 Flash + Python + Streamlit"
)
