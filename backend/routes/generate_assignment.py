from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import uuid
import shutil
from backend.services.llm_service import generate_answers
from backend.services.diagram_service import generate_diagram
from backend.services.pdf_service import images_to_pdf
from backend.services.handwriting_service import get_font_info
from backend.services.pdf_parsing_service import parse_assignment_from_pdf
from backend.utils.text_formatter import parse_answer
from backend.utils.layout_engine import LayoutEngine

router = APIRouter()

class AssignmentRequest(BaseModel):
    questions: list[str]

@router.post("/generate_assignment")
async def generate_assignment(request: AssignmentRequest):
    try:
        # 1. Setup job directory
        job_id = str(uuid.uuid4())
        job_dir = os.path.join("outputs", "jobs", job_id)
        img_dir = os.path.join(job_dir, "images")
        diag_dir = os.path.join(job_dir, "diagrams")
        os.makedirs(img_dir, exist_ok=True)
        os.makedirs(diag_dir, exist_ok=True)
        
        # 2. Generate answers from LLM
        answers = generate_answers(request.questions)
        
        # 3. Initialize Layout Engine
        font_info = get_font_info()
        layout_engine = LayoutEngine(font_info["path"], font_info["size"], font_info["line_spacing"])
        
        # 4. Process each answer
        for i, answer in enumerate(answers):
            process_single_answer(answer, layout_engine, diag_dir, i)
        
        # 5. Save pages as images
        page_paths = layout_engine.save_pages(img_dir)
        
        # 6. Export to PDF
        pdf_path = os.path.join("outputs", "pdfs", f"assignment_{job_id}.pdf")
        os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
        images_to_pdf(page_paths, pdf_path)
        
        return {"pdf_path": pdf_path}
        
    except Exception as e:
        print(f"Error generating assignment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate_from_pdf")
async def generate_from_pdf(file: UploadFile = File(...)):
    """
    Accepts a textual PDF, extracts content, and renders it in handwriting.
    """
    try:
        job_id = str(uuid.uuid4())
        job_dir = os.path.join("outputs", "jobs", job_id)
        raw_pdf_path = os.path.join(job_dir, "input.pdf")
        img_dir = os.path.join(job_dir, "images")
        diag_dir = os.path.join(job_dir, "diagrams")
        os.makedirs(job_dir, exist_ok=True)
        os.makedirs(img_dir, exist_ok=True)
        os.makedirs(diag_dir, exist_ok=True)

        # 1. Save uploaded PDF
        with open(raw_pdf_path, "wb") as f:
            f.write(await file.read())

        # 2. Parse text from PDF
        sections = parse_assignment_from_pdf(raw_pdf_path)

        # 3. Initialize Layout Engine
        font_info = get_font_info()
        layout_engine = LayoutEngine(font_info["path"], font_info["size"], font_info["line_spacing"])

        # 4. Process each section as an answer
        for i, section in enumerate(sections):
            process_single_answer(section, layout_engine, diag_dir, i)

        # 5. Save and Export
        page_paths = layout_engine.save_pages(img_dir)
        pdf_path = os.path.join("outputs", "pdfs", f"assignment_pdf_{job_id}.pdf")
        images_to_pdf(page_paths, pdf_path)

        return {"pdf_path": pdf_path}

    except Exception as e:
        print(f"Error generating from PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def process_single_answer(answer, layout_engine, diag_dir, index):
    parts = parse_answer(answer)
    for part_type, content in parts:
        if part_type == "text":
            layout_engine.add_paragraph(content)
        elif part_type == "diagram":
            diag_path = os.path.join(diag_dir, f"diag_{index}_{uuid.uuid4().hex[:6]}.png")
            generate_diagram(content, diag_path)
            layout_engine.add_diagram(diag_path)

@router.get("/download_pdf")
async def download_pdf(path: str):
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path, media_type="application/pdf", filename="assignment.pdf")
