import re

def parse_answer(answer: str):
    """
    Parses an answer string to separate text paragraphs and diagram placeholders.
    Returns a list of tuples: [('text', 'paragraph content'), ('diagram', 'diagram description')]
    """
    # Regex to find [DIAGRAM: description]
    diagram_pattern = r'\[DIAGRAM:\s*(.*?)\]'
    
    parts = []
    last_idx = 0
    
    for match in re.finditer(diagram_pattern, answer):
        # Text before the diagram
        text_before = answer[last_idx:match.start()].strip()
        if text_before:
            parts.append(('text', text_before))
        
        # The diagram description
        parts.append(('diagram', match.group(1).strip()))
        
        last_idx = match.end()
    
    # Remaining text after the last diagram
    text_after = answer[last_idx:].strip()
    if text_after:
        parts.append(('text', text_after))
        
    return parts

def format_paragraphs(text: str, max_chars_per_line: int = 60):
    """
    Clean and format text into paragraphs.
    """
    paragraphs = text.split('\n\n')
    return [p.strip() for p in paragraphs if p.strip()]
