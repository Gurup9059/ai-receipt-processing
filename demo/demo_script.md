# AI Receipt Processing System — 2-Minute Demo Script

## 0:00–0:20 | Introduction
"Hello, this is my AI-Powered Receipt Processing System. It automates receipt data extraction, validation, storage and analysis. The project uses Python, PaddleOCR, Google Gemini, FastAPI, MySQL and Streamlit."

## 0:20–0:40 | Architecture and API
"Here is the project architecture. Docker Compose runs the FastAPI application and MySQL database. FastAPI provides the interface for uploading and processing receipts."

Show the running Docker containers and FastAPI Swagger page at http://localhost:8000/docs.

## 0:40–1:00 | Receipt Processing
"I upload a receipt image. The system processes the image using OCR and AI extraction to identify important information, including merchant name, address, date, total amount and tax."

Show a successful receipt upload and its extracted result.

## 1:00–1:20 | Database
"The extracted information is stored in MySQL. This allows the application to retrieve and manage processed receipt records."

Show the receipt record in the database, if available.

## 1:20–1:40 | Dashboard
"The Streamlit dashboard presents receipt information and validation results. It helps users monitor processing outcomes and review receipts that need attention."

Show the dashboard and its validation overview.

## 1:40–2:00 | Evaluation and Conclusion
"I evaluated two extraction approaches using an untouched holdout set of 60 receipts. Approach A achieved a 60 percent straight-through rate, while Approach B achieved 66.67 percent. Approach B was also faster in the experiment. Human review remains important for uncertain results. This project demonstrates an end-to-end AI receipt processing workflow."

Show the holdout comparison table and finish.
