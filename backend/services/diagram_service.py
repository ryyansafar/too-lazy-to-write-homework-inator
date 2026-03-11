import matplotlib.pyplot as plt
import numpy as np
import io
import os
import random
from PIL import Image, ImageDraw, ImageFilter

def apply_pencil_effect(image: Image.Image):
    """
    Applies jitter, grain, and slight graphite-like smudging 
    to make a diagram look pencil-drawn.
    """
    # 1. Convert to grayscale
    image = image.convert("L")
    
    # 2. Add graphite grain/noise
    np_img = np.array(image).astype(float)
    noise = np.random.normal(0, 15, np_img.shape)
    np_img = np.clip(np_img + noise, 0, 255).astype(np.uint8)
    image = Image.fromarray(np_img)
    
    # 3. Slight random rotation to simulate manual drawing tilt
    angle = random.uniform(-0.8, 0.8)
    image = image.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=255)
    
    # 4. Subtle smudge effect (very light blur)
    image = image.filter(ImageFilter.GaussianBlur(radius=0.3))
    
    return image.convert("RGB")

def generate_diagram(description: str, output_path: str):
    """
    Generates a pencil-style diagram based on the description.
    """
    # Use XKCD mode for sketchy, hand-drawn lines
    with plt.xkcd():
        plt.figure(figsize=(6, 4))
        
        # Determine content (black/gray only)
        color = 'black'
        
        if "Maxwell" in description:
            plt.text(0.5, 0.5, "∇ · E = ρ/ε₀\n∇ · B = 0\n∇ × E = -∂B/∂t\n∇ × B = μ₀J + μ₀ε₀∂E/∂t", 
                     ha='center', va='center', fontsize=18, color=color)
        elif "antenna" in description or "array" in description:
            x = np.linspace(0, 5, 5)
            plt.scatter(x, [0.5]*5, s=150, marker='^', color=color, alpha=0.7)
            plt.plot(x, [0.5, 0.6, 0.7, 0.6, 0.5], color='gray', linestyle='--', linewidth=1)
        else:
            x = np.linspace(0, 10, 50)
            y = np.sin(x) * np.exp(-x/5) # Damped sine for "organic" look
            plt.plot(x, y, color=color, linewidth=1.5)
            
        plt.axis('off')
        
        # Save to buffer
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=120, bbox_inches='tight', transparent=False, facecolor='white')
        plt.close()
    
    buf.seek(0)
    img = Image.open(buf)
    
    # Apply pencil stylization
    styled_img = apply_pencil_effect(img)
    
    # Save to disk
    styled_img.save(output_path)
    return output_path
