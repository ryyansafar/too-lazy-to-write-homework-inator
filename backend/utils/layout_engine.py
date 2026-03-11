from PIL import Image, ImageDraw, ImageFont
import os
import textwrap
import random

# Constants for paper size (A4 at 96 DPI: 794x1123)
WIDTH, HEIGHT = 794, 1123
BACKGROUND_COLOR = (255, 255, 255)
BORDER_COLOR = (80, 80, 80) # Dark gray for pencil

from backend.services.handwriting_ai_service import handwriting_ai

class LayoutEngine:
    def __init__(self, font_path, font_size=24, line_spacing=30):
        self.font_path = font_path
        self.font_size = font_size
        self.line_spacing = line_spacing
        self.margin_left = 80
        self.margin_top = 80
        self.margin_right = 80
        self.margin_bottom = 80
        self.current_y = self.margin_top
        self.pages = []
        
        # Load AI model (will fallback to font if no LoRA found)
        lora_path = os.path.join("models", "handwriting_lora")
        handwriting_ai.load_model(lora_path if os.path.exists(lora_path) else None)
        
        self._new_page()

    def _draw_pencil_border(self, draw):
        """Draws a slightly irregular, pencil-like border on all 4 edges."""
        border_margin = 30
        points = [
            (border_margin, border_margin), 
            (WIDTH - border_margin, border_margin), 
            (WIDTH - border_margin, HEIGHT - border_margin), 
            (border_margin, HEIGHT - border_margin),
            (border_margin, border_margin)
        ]
        
        for i in range(len(points) - 1):
            p1 = points[i]
            p2 = points[i+1]
            
            # Draw 3 slightly offset lines to simulate a manual pencil stroke
            for _ in range(2):
                o1 = (random.randint(-2, 2), random.randint(-2, 2))
                o2 = (random.randint(-2, 2), random.randint(-2, 2))
                draw.line(
                    [(p1[0] + o1[0], p1[1] + o1[1]), 
                     (p2[0] + o2[0], p2[1] + o2[1])],
                    fill=BORDER_COLOR, width=1
                )

    def _new_page(self):
        img = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND_COLOR)
        draw = ImageDraw.Draw(img)
        
        # Draw pencil border instead of ruled lines
        self._draw_pencil_border(draw)
        
        self.pages.append(img)
        self.current_y = self.margin_top

    def add_paragraph(self, text, text_color=(20, 20, 20)):
        """
        Renders a paragraph using the AI handwriting service.
        Pastes word/line images onto the current page.
        """
        max_width = WIDTH - self.margin_left - self.margin_right
        
        # Wrap text into lines
        wrapped_lines = textwrap.wrap(text, width=50) 
        
        for line in wrapped_lines:
            if self.current_y + self.line_spacing > HEIGHT - self.margin_bottom:
                self._new_page()
            
            # Generate line image using AI (or font fallback)
            # We use a slightly smaller height than line_spacing for visual clarity
            line_img = handwriting_ai.generate_text_image(line, width=max_width, height=self.line_spacing)
            
            # Convert to "RGBA" so we can use it as a mask (text is dark, background is light)
            # Invert so text is white (255) for the mask if needed, but here let's just use it as L
            # and paste using transparency if it was color. 
            # For binarized output, just pasting is fine if we match background.
            self.pages[-1].paste(line_img, (self.margin_left, self.current_y))
            
            self.current_y += self.line_spacing
            
        self.current_y += self.line_spacing # Space between paragraphs

    def add_diagram(self, img_path):
        if not os.path.exists(img_path):
            return
            
        # Open the diagram image
        diagram = Image.open(img_path)
        diag_w, diag_h = diagram.size
        
        # Scale to fit page width if necessary
        max_w = WIDTH - self.margin_left - self.margin_right
        if diag_w > max_w:
            ratio = max_w / diag_w
            diag_w = int(diag_w * ratio)
            diag_h = int(diag_h * ratio)
            diagram = diagram.resize((diag_w, diag_h), Image.LANCZOS)
            
        # Check if it fits on current page
        if self.current_y + diag_h > HEIGHT - self.margin_bottom:
            self._new_page()
            
        self.pages[-1].paste(diagram, (self.margin_left, self.current_y))
        self.current_y += diag_h + self.line_spacing

    def save_pages(self, output_dir):
        os.makedirs(output_dir, exist_ok=True)
        paths = []
        for i, page in enumerate(self.pages):
            path = os.path.join(output_dir, f"page_{i+1}.png")
            page.save(path)
            paths.append(path)
        return paths
