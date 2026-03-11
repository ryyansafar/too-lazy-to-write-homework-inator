import os
import torch
from diffusers import StableDiffusionPipeline
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import cv2

class HandwritingAIService:
    def __init__(self, base_model="runwayml/stable-diffusion-v1-5"):
        self.device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
        self.base_model = base_model
        self.pipe = None
        self.lora_path = None
        
        # Fallback font info
        self.fallback_font_path = os.path.join("assets", "fonts", "Caveat-Regular.ttf")
        self.fallback_font_size = 32

    def load_model(self, lora_weights_path=None):
        """Loads base model and optionally merges LoRA weights."""
        print(f"Loading base model: {self.base_model} on {self.device}")
        try:
            self.pipe = StableDiffusionPipeline.from_pretrained(
                self.base_model, 
                torch_dtype=torch.float16 if self.device != "cpu" else torch.float32
            ).to(self.device)
            
            if lora_weights_path and os.path.exists(lora_weights_path):
                print(f"Loading LoRA weights from: {lora_weights_path}")
                self.pipe.load_lora_weights(lora_weights_path)
                self.lora_path = lora_weights_path
                
        except Exception as e:
            print(f"Error loading AI model: {e}. Falling back to font-based rendering.")
            self.pipe = None

    def generate_text_image(self, text: str, width: int = 1024, height: int = 128):
        """
        Generates a binarized image of the given text.
        If AI model is loaded, uses it. Otherwise falls back to font.
        """
        if self.pipe:
            # AI Inference
            prompt = f"handwritten text: {text}, sfl_handwriting style, high contrast, binary black and white"
            image = self.pipe(
                prompt, 
                num_inference_steps=20, 
                guidance_scale=7.5,
                width=width,
                height=height
            ).images[0]
            return image.convert("L")
        else:
            # Font Fallback
            img = Image.new("L", (width, height), 255)
            draw = ImageDraw.Draw(img)
            try:
                font = ImageFont.truetype(self.fallback_font_path, self.fallback_font_size)
            except:
                font = ImageFont.load_default()
            
            # Simple centering for now
            draw.text((10, 10), text, font=font, fill=0)
            return img

    def binarize_output(self, image: Image.Image):
        """Ensures the output is a sharp black and white image."""
        img_np = np.array(image)
        _, binary = cv2.threshold(img_np, 128, 255, cv2.THRESH_BINARY)
        return Image.fromarray(binary)

# Singleton instance
handwriting_ai = HandwritingAIService()
