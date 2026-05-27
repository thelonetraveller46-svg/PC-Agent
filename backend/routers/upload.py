"""
Upload API router for Product Care Orchestrator Agent
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
import os
import csv
import io
from typing import Dict, Any
from backend.config import settings

router = APIRouter(prefix="/api", tags=["upload"])

UPLOAD_DIR = "backend/uploads"

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Handle file upload and perform initial analysis
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in [".csv", ".txt", ".json", ".pdf"]:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_ext}")

    try:
        # Save file to uploads directory
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        content = await file.read()
        
        with open(file_path, "wb") as f:
            f.write(content)
            
        # Analysis phase
        analysis_summary = ""
        metadata = {"filename": file.filename, "size": len(content), "type": file_ext}
        
        if file_ext == ".csv":
            # Basic CSV analysis
            decoded_content = content.decode("utf-8")
            reader = csv.DictReader(io.StringIO(decoded_content))
            rows = list(reader)
            analysis_summary = f"Detected {len(rows)} data rows in CSV. Columns: {', '.join(reader.fieldnames or [])}."
            metadata["row_count"] = len(rows)
            metadata["columns"] = reader.fieldnames
        elif file_ext == ".pdf":
            # Mock PDF analysis for now
            analysis_summary = "Technical PDF report detected. Extracting engineering specifications..."
            metadata["is_technical"] = True
        elif file_ext == ".txt":
            # Extract content to allow agent to parse filled templates
            decoded_content = content.decode("utf-8", errors="replace")
            analysis_summary = f"Extracted Document Text:\n{decoded_content[:3000]}"
            metadata["is_text"] = True
        else:
            analysis_summary = f"Text-based document processed ({len(content)} bytes)."

        return {
            "status": "success",
            "filename": file.filename,
            "analysis": analysis_summary,
            "metadata": metadata
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
