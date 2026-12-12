
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException

from src.receipt_worker import process_receipt
from src.database import get_receipts, save_receipt


app = FastAPI(
    title="AI Receipt Processing API",
    description="Upload receipts, extract data using PaddleOCR and Gemini, and retrieve receipts from MySQL.",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "AI Receipt Processing API is running",
        "status": "healthy"
    }


@app.post("/process-receipt")
async def process_receipt_api(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    allowed_extensions = {".jpg", ".jpeg", ".png"}
    extension = Path(file.filename).suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG and PNG files are supported"
        )

    try:
        with TemporaryDirectory() as temp_dir:

            temp_path = Path(temp_dir)
            image_path = temp_path / f"receipt{extension}"
            output_path = temp_path / "result.json"

            image_data = await file.read()

            if not image_data:
                raise HTTPException(
                    status_code=400,
                    detail="Uploaded file is empty"
                )

            image_path.write_bytes(image_data)

            result = process_receipt(image_path, output_path)

            if result.get("status") != "SUCCESS":
                raise HTTPException(
                    status_code=422,
                    detail=result.get("error", "Receipt processing failed")
                )

            # Generate a unique database filename
            original_name = Path(file.filename).name
            result["image_file"] = f"api_{uuid4().hex[:8]}_{original_name}"

            # Save extracted receipt data to MySQL
            save_receipt(result)

            return {
                "message": "Receipt processed and saved to MySQL successfully",
                "data": result
            }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/receipts")
def get_all_receipts():

    try:
        df = get_receipts()

        return {
            "total_receipts": len(df),
            "data": df.fillna("").to_dict(orient="records")
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
