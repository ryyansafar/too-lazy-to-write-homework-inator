from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import os

def images_to_pdf(image_paths: list[str], output_pdf_path: str):
    """
    Combines images into a single PDF file.
    """
    c = canvas.Canvas(output_pdf_path, pagesize=A4)
    width, height = A4

    for image_path in image_paths:
        if os.path.exists(image_path):
            # ReportLab uses points (1/72 inch). A4 is 595x842 points.
            # Our images are sized proportionally to A4, so we draw them to fit.
            c.drawImage(image_path, 0, 0, width, height)
            c.showPage()
    
    c.save()
    return output_pdf_path
