import os
from PIL import Image, ImageDraw, ImageFont
import random

# Path to the font we downloaded
FONT_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "fonts", "Caveat.ttf")

def generate_handwriting_image(text: str, output_path: str):
    """
    Placeholder for Phase 3 (Stable Diffusion + LoRA).
    For now, uses PIL and Caveat font with slight jitter.
    """
    # Simply returns the text for now, as the actual rendering
    # is currently handled by the LayoutEngine's add_paragraph 
    # for this prototype. 
    # In Phase 3, this will return an image of the handwritten text.
    return text

def get_font_info():
    """
    Returns path and basic config for the handwriting-style font.
    """
    return {
        "path": FONT_PATH,
        "size": 24,
        "line_spacing": 30
    }
