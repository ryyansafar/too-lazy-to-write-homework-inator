import fitz  # PyMuPDF
import os

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts all text from a given PDF file.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
    doc = fitz.open(pdf_path)
    full_text = ""
    
    for page in doc:
        full_text += page.get_text() + "\n"
        
    doc.close()
    return full_text.strip()

def parse_assignment_from_pdf(pdf_path: str):
    """
    Parses a PDF into a list of questions/answers.
    For now, treats the entire PDF as a single long answer or split by double newlines.
    """
    text = extract_text_from_pdf(pdf_path)
    
    # Simple heuristic: Split by "Question" or double newlines
    # This can be improved with LLM parsing later
    sections = [s.strip() for s in text.split("\n\n") if s.strip()]
    
    return sections

if __name__ == "__main__":
    # Test stub
    import sys
    if len(sys.argv) > 1:
        print(extract_text_from_pdf(sys.argv[1]))
