import os
import cv2
import numpy as np
import fitz  # PyMuPDF
from PIL import Image

def preprocess_image(image_np):
    """
    Applies grayscale, thresholding, and noise removal to a handwriting scan.
    """
    # 1. Grayscale
    gray = cv2.cvtColor(image_np, cv2.COLOR_BGR2GRAY)
    
    # 2. Bilateral filtering to smooth noise while preserving handwriting edges
    # Use small d, larger sigmaColor/sigmaSpace for subtle but effective smoothing
    smoothed = cv2.bilateralFilter(gray, 5, 50, 50)
    
    # 3. Thresholding (Adaptive)
    thresh = cv2.adaptiveThreshold(
        smoothed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 11, 2
    )
    
    # 4. Noise removal (Opening to remove small dots, Closing to fill small gaps)
    kernel = np.ones((2, 2), np.uint8)
    # Opening (erosion followed by dilation) removes small objects (noise dots)
    processed = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
    # Closing (dilation followed by erosion) fills small holes in strokes
    processed = cv2.morphologyEx(processed, cv2.MORPH_CLOSE, kernel)
    
    return processed

def process_pdf(pdf_path, output_dir):
    """
    Extracts pages from a PDF and processes them.
    """
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    processed_paths = []

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        
        # High DPI for better quality (300 DPI)
        pix = page.get_pixmap(matrix=fitz.Matrix(300/72, 300/72))
        
        # Convert pixmap to numpy array
        img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        if pix.n == 4: # RGBA -> BGR
            img_np = cv2.cvtColor(img_np, cv2.COLOR_RGBA2BGR)
        else: # RGB -> BGR
            img_np = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
            
        # Preprocess
        processed = preprocess_image(img_np)
        
        # Resize to 1024x1024 for Stable Diffusion training
        resized = cv2.resize(processed, (1024, 1024), interpolation=cv2.INTER_AREA)
        
        # Save
        filename = f"{os.path.basename(pdf_path)}_page_{page_num+1}.png"
        save_path = os.path.join(output_dir, filename)
        cv2.imwrite(save_path, resized)
        processed_paths.append(save_path)
        
    doc.close()
    return processed_paths

if __name__ == "__main__":
    # Test stub
    import sys
    if len(sys.argv) > 2:
        process_pdf(sys.argv[1], sys.argv[2])
