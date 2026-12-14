# AI-Powered Receipt Processing System

## Dashboard Preview

![AI Receipt Processing Dashboard](dashboard.png)

An AI-powered receipt processing application that extracts, validates, stores, and analyzes structured information from receipt images using PaddleOCR, Google Gemini, Python, FastAPI, MySQL, and Streamlit.

## Project Overview

This project automates receipt data extraction using Optical Character Recognition (OCR) and Large Language Models (LLMs).

PaddleOCR extracts text from receipt images, while Google Gemini converts unstructured OCR text into structured financial information.

The extracted information is validated, assessed for quality, stored in MySQL, and displayed through an interactive Streamlit dashboard.

The application also provides a FastAPI backend for receipt uploads and data retrieval.

## Key Features

- **OCR Processing:** Extract text using PaddleOCR.
- **AI-Powered Extraction:** Use Google Gemini to identify receipt information.
- **Structured Data Extraction:** Extract merchant name, address, date, time, total amount, tax, and currency.
- **Batch Processing:** Process multiple receipt images.
- **Crash Recovery:** Isolate receipt processing using individual workers.
- **Data Validation:** Validate extracted fields and identify incomplete or invalid information.
- **OCR Recovery:** Save raw OCR text independently.
- **Quality Assessment:** Categorize extraction results based on quality checks.
- **MySQL Integration:** Store and retrieve receipt records.
- **FastAPI Backend:** Upload receipts and retrieve processed information through REST API endpoints.
- **Interactive Dashboard:** Explore receipt data, analytics, and individual extraction results using Streamlit.
- **Manual Review:** Identify receipts requiring attention and download a review report.
- **Automated Testing:** Validate API endpoints using pytest.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| OCR | PaddleOCR |
| Generative AI | Google Gemini |
| Data Processing | Pandas, NumPy |
| Image Processing | OpenCV, Pillow |
| Backend API | FastAPI |
| Database | MySQL |
| Visualization | Plotly |
| Dashboard | Streamlit |
| Testing | Pytest |
| Environment Management | Python Virtual Environment |

## System Architecture

```text
Receipt Images
      |
      v
Image Preprocessing
(OpenCV)
      |
      v
PaddleOCR
(Text Extraction)
      |
      v
OCR Text
      |
      v
Google Gemini
(Structured Information Extraction)
      |
      v
Extracted Receipt Data
      |
      v
Data Validation
      |
      v
Quality Assessment
      |
      v
MySQL Database
      |
      +------------------+
      |                  |
      v                  v
FastAPI Backend    Streamlit Dashboard
      |                  |
      v                  v
Receipt Upload     Analytics and Reports
and Retrieval      Manual Review
```

## Extracted Information

The system extracts:

- Merchant Name
- Merchant Address
- Receipt Date
- Receipt Time
- Total Amount
- Tax Amount
- Currency

## Project Structure

```text
ai-receipt-processing/
|
|-- api.py
|-- app.py
|-- requirements.txt
|-- README.md
|-- .env.example
|-- .gitignore
|
|-- src/
|   |-- ocr_engine.py
|   |-- llm_extractor.py
|   |-- receipt_worker.py
|   |-- pipeline.py
|   |-- quality_checker.py
|   |-- data_validator.py
|   |-- receipt_analytics.py
|   |-- database.py
|   |-- sync_csv_to_mysql.py
|   |-- sync_validation_to_mysql.py
|   |-- batch_processor.py
|
|-- tests/
|   |-- test_api.py
|
|-- notebooks/
|
|-- data/
```

Original receipt images and generated processing files are excluded from the public repository.

## Processing Results

The OCR and AI extraction pipeline was tested on 200 receipt images.

| Metric | Result |
|---|---:|
| Total Receipts | 200 |
| Successfully Processed | 200 |
| Failed Processing | 0 |

### Quality Assessment

| Quality Category | Receipts |
|---|---:|
| Passed | 159 |
| Passed with Information | 41 |
| Need Review | 0 |

### Data Validation Results

| Validation Status | Receipts |
|---|---:|
| Valid | 189 |
| Need Review | 9 |
| Invalid | 2 |
| Total Validated | 200 |

**Note:** Quality assessment and data validation are separate checks. Successful processing means the pipeline completed without processing errors. Validation results identify missing or invalid extracted fields; they do not represent independently verified extraction accuracy.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Gurup9059/ai-receipt-processing.git
cd ai-receipt-processing
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows:

```powershell
venv\Scripts\activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root and configure the Gemini API key and MySQL connection details.

```env
GEMINI_API_KEY=your_gemini_api_key
DB_HOST=localhost
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=receipt_processing
```

Use the exact environment variable names expected by your application. Never upload `.env` or expose API keys and database credentials publicly.

Ensure MySQL Server is running and the required database and table are configured.

### 6. Run the Streamlit dashboard

```bash
streamlit run app.py
```

### 7. Run the FastAPI backend

```bash
uvicorn api:app --reload
```

API base URL:

```text
http://127.0.0.1:8000
```

Swagger API documentation:

```text
http://127.0.0.1:8000/docs
```

### 8. Run automated tests

```bash
python -m pytest tests/test_api.py -v
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API health check |
| POST | `/process-receipt` | Upload and process a receipt |
| GET | `/receipts` | Retrieve stored receipt records |

## Dataset

This project was developed using receipt images from the ICDAR 2019 SROIE dataset.

Users should obtain the dataset from its official source and comply with its licensing and usage conditions.

## Future Improvements

- Docker-based deployment
- Improved extraction accuracy evaluation
- Human-in-the-loop correction workflow
- Cloud deployment
- Production monitoring and logging

## Author

AI / Generative AI Engineering Project

**Technologies:** Python | PaddleOCR | Google Gemini | FastAPI | MySQL | Streamlit | Generative AI
