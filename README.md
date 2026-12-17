# AI Receipt Processing System

An AI-powered receipt processing system that extracts structured information from receipt images using **PaddleOCR and Google Gemini 2.5 Flash**. The system validates extracted data, stores results in MySQL, and provides a Streamlit dashboard and FastAPI endpoints for receipt management.

## 1. Project Overview

Manual receipt processing is time-consuming and can introduce data-entry errors. This project automates receipt information extraction and validation using OCR and Large Language Models (LLMs).

The system processes receipt images and extracts:

- Merchant name
- Merchant address
- Receipt date
- Receipt time
- Total amount
- Tax amount
- Currency

It also tracks processing status, Gemini token usage, and processing time.

## 2. Key Features

- **OCR Processing:** Extracts text from receipt images using PaddleOCR.
- **AI-Powered Extraction:** Uses Google Gemini 2.5 Flash to convert OCR text into structured JSON.
- **Data Validation:** Checks required fields, date formats, and monetary values.
- **Accuracy Evaluation:** Compares extracted data against SROIE ground-truth labels.
- **MySQL Integration:** Stores extracted receipt information and validation results.
- **Streamlit Dashboard:** Displays receipt statistics, spending analytics, and review information.
- **FastAPI Backend:** Provides API endpoints for receipt processing and retrieval.
- **Failure Handling:** Captures OCR and Gemini processing errors and records failed receipts.
- **Token Usage Tracking:** Records Gemini input, output, and total token counts.
- **Processing Time Tracking:** Measures the time taken to process individual receipts.
- **Cost Estimation:** Estimates Gemini API costs using token usage and configured pricing.
- **Automated Testing:** Includes unit and API tests using pytest.

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| OCR | PaddleOCR |
| LLM | Google Gemini 2.5 Flash |
| AI Integration | Google Gen AI SDK |
| Data Processing | Pandas, NumPy |
| Backend API | FastAPI |
| Frontend Dashboard | Streamlit |
| Database | MySQL |
| Testing | Pytest |
| Environment Management | Python Virtual Environment, python-dotenv |
| Version Control | Git, GitHub |

## 4. System Architecture

The processing workflow follows these steps:

1. Receipt images are provided as input.
2. Images are resized when necessary to improve OCR stability.
3. PaddleOCR extracts text from the receipt.
4. Extracted text is sent to Gemini 2.5 Flash.
5. Gemini identifies the requested receipt fields and returns structured JSON.
6. Extracted information is validated.
7. Processing results and validation information are stored in MySQL.
8. The Streamlit dashboard displays receipt information and analytics.
9. FastAPI provides backend endpoints for application integration.

### Architecture Flow

```text
           Receipt Images
                 |
                 v
          Image Preprocessing
                 |
                 v
              PaddleOCR
                 |
                 v
           Extracted OCR Text
                 |
                 v
         Google Gemini 2.5 Flash
                 |
                 v
          Structured JSON Data
                 |
                 v
          Data Validation
                 |
                 v
             MySQL DB
                 |
          +------+------+
          |             |
          v             v
   Streamlit UI     FastAPI
    Dashboard        Backend
```

## 5. Dataset

This project uses the **ICDAR 2019 SROIE dataset**.

Dataset characteristics:

- 200 receipt images used for this evaluation.
- Ground-truth labels available for company, address, date, and total.
- Receipt images contain different layouts, text styles, and image resolutions.

The dataset's ground-truth fields are used to evaluate extraction accuracy.

## 6. OCR and AI Extraction

### PaddleOCR

PaddleOCR is used to extract text from receipt images.

The project uses PaddleOCR's PP-OCRv5 models.

During testing, some high-resolution images caused native processing failures. Resizing images to 848 × 1200 pixels resolved the observed issue, allowing all 200 receipt images to complete the OCR and extraction pipeline successfully.

### Google Gemini 2.5 Flash

Gemini processes OCR text and extracts structured receipt information.

The extraction prompt includes instructions for:

- Identifying the correct merchant.
- Prioritizing registered company names when clearly printed.
- Extracting complete addresses.
- Distinguishing dates from invoice numbers.
- Identifying the final payable amount.
- Separating tax from the final total.
- Extracting currency only when explicitly identifiable.
- Returning valid JSON without inventing missing information.

Missing or unavailable values are represented as `null`.

## 7. Field-Level Accuracy Evaluation

The extracted results were compared with the SROIE ground-truth labels for 200 receipts.

### Evaluation Results

| Field | Correct Predictions | Accuracy |
|---|---:|---:|
| Company Name | 163 / 200 | 81.50% |
| Address | 141 / 200 | 70.50% |
| Date | 170 / 200 | 85.00% |
| Total Amount | 195 / 200 | 97.50% |

### Evaluation Method

- Company name and address: Case, spaces, and punctuation are ignored during comparison.
- Date: Calendar-date comparison is used.
- Total amount: Numeric comparison with a tolerance of 0.01.
- Missing predictions are counted as incorrect.

These are individual field-level exact-match rates after normalization. They are not a single overall accuracy score.

### Evaluation Limitations

The accuracy evaluation covers only the four fields available in the SROIE ground truth:

- Company name
- Address
- Date
- Total amount

Receipt time, tax amount, and currency are extracted by the system but are not included in this ground-truth accuracy evaluation.

The extraction prompt was refined during development using observations from the same dataset. Therefore, the reported accuracy may be optimistic and should not be interpreted as independent benchmark performance. A separate unseen test dataset is recommended for unbiased evaluation.


### Untouched Holdout Comparison: Approach A vs Approach B

To compare two extraction strategies, the dataset was split into 140 tuning receipts and 60 untouched holdout receipts. The two sets contain no overlapping receipts. Both approaches produced successful results for all 60 holdout receipts.

- **Approach A:** PaddleOCR text extraction followed by Gemini extraction.
- **Approach B:** Vision LLM extraction directly from receipt images.

#### Holdout Field-Level Accuracy

| Field | Approach A | Approach B |
|---|---:|---:|
| Company Name | 90.00% (54/60) | 95.00% (57/60) |
| Address | 83.33% (50/60) | 85.00% (51/60) |
| Date | 80.00% (48/60) | 81.67% (49/60) |
| Total Amount | 98.33% (59/60) | 100.00% (60/60) |

#### Straight-Through Processing

A receipt is considered eligible for straight-through processing only when all four evaluated fields are correct.

| Measure | Approach A | Approach B |
|---|---:|---:|
| All four fields correct | 36/60 | 40/60 |
| Straight-through rate | 60.00% | 66.67% |
| Human review required | 24/60 | 20/60 |
| Review rate | 40.00% | 33.33% |

Approach B improved the straight-through rate by 6.67 percentage points on this holdout set.

#### Processing Time and Estimated Cost

| Measure | Approach A | Approach B |
|---|---:|---:|
| Average processing time | 15.01 seconds | 4.55 seconds |
| Estimated cost per receipt | $0.000799 | $0.000840 |
| Estimated cost per 1,000 receipts | $0.799 | $0.840 |

Approach B was approximately 69.7% faster in the measured worker timings, with an estimated API cost approximately 5.1% higher. Costs are estimates based on configured model pricing and recorded token usage, not actual provider invoices. Image-token accounting may be incomplete.

#### Holdout Conclusion

Approach B performed better across all four evaluated fields and achieved a higher straight-through rate in this experiment. Date extraction remains the weakest field. Approach B is the stronger candidate for further controlled testing, but human review should remain in place for uncertain or incorrect extractions.

These 60-receipt holdout results are separate from the 200-receipt production-dataset evaluation above. They should not be combined into one accuracy figure.

The documented notebook is available at [`notebooks/03_model_evaluation.ipynb`](notebooks/03_model_evaluation.ipynb).

### Experimental Line-Item Validation

An experimental heuristic was developed to compare the extracted receipt total against the largest detected item amount in the OCR text.

- Tested on 140 tuning receipts.
- PASS: 125 receipts (89.29%).
- REVIEW: 15 receipts (10.71%).

The check is a screening mechanism, not an accuracy measurement. REVIEW cases can arise from discounts, paid or tendered amounts, tax amounts, adjustment notes, and OCR artifacts. Some cases require manual inspection to distinguish legitimate receipt calculations from extraction errors.

This experiment remains separate from the production receipt-processing and MySQL validation workflow. It is not used to automatically classify receipts as INVALID or REVIEW.

Further work is required to evaluate the heuristic on the untouched holdout dataset and improve discount and adjustment detection before considering production integration.

## 8. Data Validation

A separate validation module checks the extracted receipt information.

### Validation Rules

| Field | Validation Rule |
|---|---|
| Merchant Name | Must not be empty |
| Merchant Address | Must not be empty |
| Receipt Date | Must be a valid date |
| Total Amount | Must be numeric, finite, and greater than zero |
| Tax Amount | Must be numeric, finite, and non-negative |
| Missing Tax | Requires review |
| Missing Required Information | Requires review |

### Validation Results

| Status | Receipts |
|---|---:|
| VALID | 189 |
| REVIEW | 9 |
| INVALID | 2 |
| **Total** | **200** |

Validation results represent data-quality checks, not extraction accuracy.

The validation rules were developed and refined using this project dataset. They are rule-based checks rather than a separately trained machine-learning model.

## 9. Streamlit Dashboard

The Streamlit dashboard provides an interface for viewing and monitoring processed receipts.

### Dashboard Features

- Total receipt count.
- Validation status overview.
- Valid, review, and invalid receipt counts.
- Receipt filtering and search.
- Receipt details and extracted information.
- Spending analytics.
- Currency-specific receipt totals.
- Currency-specific average receipt amounts.
- Extracted tax totals by currency.
- Receipt data visualization.
- CSV export.
- Manual review of receipts requiring attention.

### Currency Handling

Monetary values are grouped by currency.

Different currencies are not added together, and no currency conversion is performed.

## 10. FastAPI Backend

The project includes a FastAPI backend for application integration.

The API provides functionality for:

- Checking API health.
- Retrieving receipt information.
- Processing receipt uploads.
- Handling invalid file types.
- Handling empty image uploads.

Run the API using:

```bash
uvicorn api:app --reload
```

API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## 11. Gemini Token Usage and Processing Time

The system records Gemini API usage information for instrumented receipt processing.

Tracked metrics:

- `prompt_token_count`
- `candidates_token_count`
- `total_token_count`
- `processing_time_seconds`

These metrics are saved in worker result JSON files and stored in MySQL.

### Live Sample Measurement

One live receipt was processed using Gemini 2.5 Flash.

| Metric | Result |
|---|---:|
| Input Tokens | 1,318 |
| Output Tokens | 150 |
| Total Tokens | 1,468 |
| Processing Time | 16.204 seconds |

These measurements represent one live sample, not the average across all 200 receipts.

### Estimated Gemini API Cost

The cost estimation script uses the following configured standard paid-tier pricing assumptions:

- Input tokens: $0.30 per million tokens.
- Output tokens: $2.50 per million tokens.

For the instrumented sample:

| Metric | Estimated Cost |
|---|---:|
| Input Cost | $0.0003954 |
| Output Cost | $0.0003750 |
| Total Cost | $0.0007704 |
| Estimated Cost for 200 Receipts | $0.154080 |

The 200-receipt figure is a projection based on the single measured receipt's token usage. It is not the measured cost of processing all 200 receipts.

Actual API charges may vary depending on model pricing, usage, billing terms, and other applicable charges.

## 12. Error Handling

The processing worker handles failures during OCR and Gemini extraction.

Examples include:

- Empty OCR text.
- OCR processing exceptions.
- Empty Gemini responses.
- Invalid JSON responses.
- Gemini responses that are not JSON objects.
- Other processing exceptions.

When processing fails, the worker records:

- Receipt image filename.
- Failed processing status.
- Error message.
- Available token usage.
- Processing time.

Failed receipts are saved as JSON results for troubleshooting.

Automatic retries and retry scheduling are not currently implemented.

## 13. Automated Testing

The project uses pytest for automated testing.

### Test Coverage

| Test Module | Tests |
|---|---:|
| Data Validator | 17 |
| Gemini Extractor | 7 |
| Receipt Worker | 2 |
| FastAPI | 4 |
| **Total** | **30** |

### Test Results

**30 tests passed.**

The tests cover:

- Data validation rules.
- Gemini response parsing.
- Empty and invalid extraction responses.
- Successful receipt processing.
- Failed receipt processing.
- Token usage recording.
- Processing time recording.
- API health and receipt endpoints.
- Invalid file type and empty upload handling.

The tests use mocks for external services where appropriate. They do not represent 30 live OCR or Gemini API executions.

### Run Tests

```bash
python -m pytest tests/test_data_validator.py tests/test_llm_extractor.py tests/test_receipt_worker.py tests/test_api.py -v
```

## 14. Project Folder Structure

```text
ai-receipt-processing/
│
├── data/
│   ├── test/
│   │   ├── images/
│   │   └── evaluation_labels.csv
│   │
│   └── processed/
│       ├── worker_results/
│       ├── pipeline_results_v3.csv
│       ├── validated_receipts.csv
│       ├── accuracy_evaluation.csv
│       └── accuracy_summary.csv
│
├── src/
│   ├── ocr_engine.py
│   ├── llm_extractor.py
│   ├── receipt_worker.py
│   ├── pipeline.py
│   ├── data_validator.py
│   ├── database.py
│   └── sync_validation_to_mysql.py
│
├── tests/
│   ├── test_data_validator.py
│   ├── test_llm_extractor.py
│   ├── test_receipt_worker.py
│   └── test_api.py
│
├── app.py
├── api.py
├── evaluate_accuracy.py
├── estimate_gemini_cost.py
├── requirements.txt
├── README.md
└── .gitignore
```

Some generated data files and local configuration files are excluded from version control.

## 15. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/Gurup9059/ai-receipt-processing.git
```

```bash
cd ai-receipt-processing
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key

DB_HOST=localhost
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=receipt_processing
```

Use your own credentials. Never commit the `.env` file or expose API keys and database passwords publicly.

### Step 5: Configure MySQL

Create the database:

```sql
CREATE DATABASE receipt_processing;
```

Configure the database table using the project's database setup and schema.

### Step 6: Run the Streamlit Dashboard

```bash
streamlit run app.py
```

### Step 7: Run the FastAPI Backend

```bash
uvicorn api:app --reload
```

## 16. Running the Project

### Run Receipt Processing

```bash
python -m src.pipeline
```

### Run Data Validation

```bash
python -m src.data_validator
```

Use the project's configured validation execution command if the module exposes a different entry point.

### Evaluate Extraction Accuracy

```bash
python evaluate_accuracy.py
```

### Estimate Gemini API Cost

```bash
python estimate_gemini_cost.py
```

### Run Automated Tests

```bash
python -m pytest tests/test_data_validator.py tests/test_llm_extractor.py tests/test_receipt_worker.py tests/test_api.py -v
```

## 17. Future Improvements

- Evaluate on an independent receipt dataset.
- Improve merchant and address extraction accuracy.
- Add automatic retry and backoff for transient API failures.
- Add asynchronous receipt processing.
- Improve OCR handling for low-quality and rotated images.
- Add authentication and authorization to the API.
- Add production deployment using Docker.
- Add monitoring and structured application logging.
- Expand ground-truth evaluation to tax, currency, and time when suitable labels are available.
- Improve cost and latency benchmarking across a larger instrumented sample.

## 18. Conclusion

This project demonstrates an end-to-end AI-powered receipt processing workflow combining OCR, Large Language Models, data validation, database integration, API development, and dashboard visualization.

The system successfully processed 200 SROIE receipt images and achieved the following normalized field-level accuracy:

- Company name: 81.50%
- Address: 70.50%
- Date: 85.00%
- Total amount: 97.50%

It also includes rule-based validation, MySQL storage, API integration, automated tests, and Gemini usage monitoring.

The project demonstrates how Generative AI and traditional data-processing techniques can be combined to automate financial document processing.

## 19. Author

**AI / Generative AI Project**

GitHub Repository:  
https://github.com/Gurup9059/ai-receipt-processing
