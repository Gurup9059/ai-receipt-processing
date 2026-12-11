\# AI-Powered Receipt Processing System
## Dashboard Preview

![AI Receipt Processing Dashboard](dashboard.png)



An intelligent receipt processing application that combines \*\*PaddleOCR, Google Gemini, Python, and Streamlit\*\* to extract, validate, and analyze structured information from receipt images.



\## Project Overview



This project automates receipt data extraction using Optical Character Recognition (OCR) and Large Language Models (LLMs).



It processes receipt images, extracts text using PaddleOCR, and uses Google Gemini to convert unstructured OCR text into structured financial information.



The application also provides data validation, quality checks, analytics, and an interactive dashboard.



\## Key Features



\- \*\*OCR Processing:\*\* Extract text from receipt images using PaddleOCR.

\- \*\*AI-Powered Extraction:\*\* Use Google Gemini to identify important receipt fields.

\- \*\*Structured Data Extraction:\*\* Extract merchant name, address, date, time, total amount, tax amount, and currency.

\- \*\*Batch Processing:\*\* Process multiple receipts through an automated pipeline.

\- \*\*Crash Recovery:\*\* Isolate receipt processing using individual workers.

\- \*\*Data Validation:\*\* Validate extracted fields and identify incomplete information.

\- \*\*OCR Recovery:\*\* Recover and save raw OCR text independently.

\- \*\*Quality Assessment:\*\* Categorize extraction results based on validation checks.

\- \*\*Interactive Dashboard:\*\* Explore receipt data, analytics, and individual extraction results using Streamlit.



\## Technology Stack



| Category | Technologies |

|---|---|

| Programming Language | Python |

| OCR | PaddleOCR |

| Generative AI | Google Gemini |

| Data Processing | Pandas, NumPy |

| Image Processing | OpenCV, Pillow |

| Visualization | Plotly |

| Dashboard | Streamlit |

| Environment Management | Python Virtual Environment |



\## System Architecture



```text

Receipt Images

&#x20;     |

&#x20;     v

Image Preprocessing

(OpenCV)

&#x20;     |

&#x20;     v

PaddleOCR

(Text Extraction)

&#x20;     |

&#x20;     v

OCR Text

&#x20;     |

&#x20;     v

Google Gemini

(Structured Information Extraction)

&#x20;     |

&#x20;     v

Extracted Receipt Data

&#x20;     |

&#x20;     v

Data Validation

&#x20;     |

&#x20;     v

Quality Assessment

&#x20;     |

&#x20;     v

CSV Reports and Analytics

&#x20;     |

&#x20;     v

Streamlit Dashboard

```



\## Extracted Information



The system extracts the following fields:



\- Merchant Name

\- Merchant Address

\- Receipt Date

\- Receipt Time

\- Total Amount

\- Tax Amount

\- Currency



\## Project Structure



```text

ai-receipt-processing/

|

|-- app.py

|-- requirements.txt

|-- README.md

|-- .gitignore

|

|-- src/

|   |-- ocr\_engine.py

|   |-- llm\_extractor.py

|   |-- receipt\_worker.py

|   |-- pipeline.py

|   |-- quality\_checker.py

|   |-- data\_validator.py

|   |-- receipt\_analytics.py

|   |-- compare\_results.py

|   |-- recover\_ocr\_text.py

|   |-- batch\_processor.py

|   |-- evaluate\_ocr.py

|   |-- field\_extractor.py

|   |-- receipt\_processor.py

|

|-- notebooks/

|   |-- 1\_dataset\_exploration.ipynb

|   |-- 02\_dataset\_analysis.ipynb

|

|-- data/

&#x20;   |-- evaluation/

&#x20;   |-- input/

&#x20;   |-- processed/

&#x20;   |-- test/

```



Original receipt images and generated processing files are excluded from the public repository.



\## Processing Results



The pipeline was tested on a dataset of 200 receipt images.



| Metric | Result |

|---|---:|

| Total Receipts | 200 |

| Successfully Processed | 200 |

| Failed Processing | 0 |

| Passed Quality Checks | 159 |

| Passed with Information | 41 |

| Need Review | 0 |



\*\*Note:\*\* Successful processing means the pipeline completed without processing errors. Quality-check categories measure field completeness and validation, not independently verified extraction accuracy.



\## Installation



\### 1. Clone the repository



```bash

git clone https://github.com/YOUR\_USERNAME/ai-receipt-processing.git

cd ai-receipt-processing

```



\### 2. Create a virtual environment



```bash

python -m venv venv

```



\### 3. Activate the environment



Windows:



```powershell

venv\\Scripts\\activate

```



\### 4. Install dependencies



```bash

pip install -r requirements.txt

```



\### 5. Configure the Gemini API key



Create a `.env` file in the project root:



```env

GEMINI\_API\_KEY=your\_gemini\_api\_key

```



Never upload your `.env` file or expose your API key publicly.



\### 6. Run the Streamlit dashboard



```bash

streamlit run app.py

```



\## Dataset



This project was developed using receipt images from the ICDAR 2019 SROIE dataset.



Users should obtain the dataset from its official source and comply with its licensing and usage conditions.



\## Future Improvements



\- FastAPI backend integration

\- Docker deployment

\- MySQL database integration

\- Improved extraction accuracy evaluation

\- Human-in-the-loop correction workflow

\- Cloud deployment

\- Production monitoring and logging



\## Author



AI / Generative AI Engineering Project



\*\*Technologies:\*\* Python | PaddleOCR | Google Gemini | Generative AI | Streamlit
