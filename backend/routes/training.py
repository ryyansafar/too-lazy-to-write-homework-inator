from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
import os
import uuid
import shutil
import zipfile
from training.prepare_dataset import process_pdf

router = APIRouter()

@router.post("/upload_and_process")
async def upload_and_process(files: list[UploadFile] = File(...)):
    """
    Receives PDF files, processes them, and returns a path to a zip of images.
    """
    try:
        job_id = str(uuid.uuid4())
        job_dir = os.path.join("outputs", "training", job_id)
        raw_dir = os.path.join(job_dir, "raw")
        processed_dir = os.path.join(job_dir, "processed")
        os.makedirs(raw_dir, exist_ok=True)
        os.makedirs(processed_dir, exist_ok=True)

        # 1. Save uploaded PDFs
        for file in files:
            if not file.filename.endswith(".pdf"):
                continue
            path = os.path.join(raw_dir, file.filename)
            with open(path, "wb") as f:
                f.write(await file.read())
            
            # 2. Process PDF
            process_pdf(path, processed_dir)
            
        # 3. Zip the processed images
        zip_path = os.path.join("outputs", "training", f"processed_{job_id}.zip")
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for root, dirs, files_in_dir in os.walk(processed_dir):
                for file_in_dir in files_in_dir:
                    zipf.write(os.path.join(root, file_in_dir), arcname=file_in_dir)
            
        return {"zip_path": zip_path}
        
    except Exception as e:
        print(f"Error in training upload: {e}")
        raise HTTPException(status_code=500, detail=str(e))

import subprocess
import sys

@router.post("/train_style")
async def train_style(job_id: str):
    """
    Triggers the LoRA training for a specific job_id (dataset).
    """
    try:
        job_dir = os.path.join("outputs", "training", job_id)
        processed_dir = os.path.join(job_dir, "processed")
        output_model_dir = os.path.join("models", "handwriting_lora")
        
        if not os.path.exists(processed_dir):
            raise HTTPException(status_code=404, detail="Processed dataset not found for this job.")

        # Construct the training command
        # Using sys.executable to ensure we use the same python environment
        cmd = [
            sys.executable, "training/train_lora.py",
            "--data_dir", processed_dir,
            "--output_dir", output_model_dir,
            "--epochs", "5", # Low epochs for quick demo, increase for quality
            "--batch_size", "1"
        ]

        # Run in background (non-blocking for the API, but we'll wait for it here for simplicity 
        # or use a background task in a real app)
        print(f"Starting training command: {' '.join(cmd)}")
        
        # For a real app, we'd use BackgroundTasks or Celery. 
        # Here we'll just run it and return when started/finished.
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        return {"status": "Training started", "job_id": job_id, "pid": process.pid}

    except Exception as e:
        print(f"Error starting training: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download_sources")
async def download_sources(path: str):
    """
    Endpoint to download the processed source images as a zip.
    """
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, media_type="application/zip", filename="handwriting_sources.zip")
