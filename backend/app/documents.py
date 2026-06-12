import os
import re
from io import BytesIO
from bs4 import BeautifulSoup
import requests
from pypdf import PdfReader
from docx import Document

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF file bytes using pypdf."""
    pdf_file = BytesIO(file_bytes)
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text

def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from Word Document (.docx) file bytes using python-docx."""
    docx_file = BytesIO(file_bytes)
    doc = Document(docx_file)
    text = []
    for para in doc.paragraphs:
        text.append(para.text)
    return "\n".join(text)

def extract_text_from_url(url: str) -> str:
    """Fetch and scrape text from a web URL using requests and BeautifulSoup4."""
    try:
        # User-agent header to avoid getting blocked by standard websites
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Remove script, style, and metadata elements
        for element in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            element.decompose()
            
        # Get raw text and clean it up
        raw_text = soup.get_text()
        lines = (line.strip() for line in raw_text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        clean_text = "\n".join(chunk for chunk in chunks if chunk)
        
        return clean_text
    except Exception as e:
        raise Exception(f"Failed to ingest website: {str(e)}")

def split_text(text: str, chunk_size: int = 800, chunk_overlap: int = 100) -> list[str]:
    """
    Split text into chunks of maximum length chunk_size with overlap of chunk_overlap.
    Attempts to break text at natural boundaries (paragraphs, lines, sentences).
    """
    if not text:
        return []
    
    text = re.sub(r'\n{3,}', '\n\n', text) # Normalize excessive newlines
    chunks = []
    start = 0
    text_len = len(text)
    
    if text_len <= chunk_size:
        return [text.strip()]
        
    while start < text_len:
        # Approximate end index
        end = min(start + chunk_size, text_len)
        
        # If we are not at the end of the string, find a good breakpoint
        if end < text_len:
            # Search backwards within the overlap window
            search_start = max(start, end - chunk_overlap)
            break_idx = -1
            
            # 1. Paragraph breaks
            p_break = text.rfind("\n\n", search_start, end)
            if p_break != -1:
                break_idx = p_break + 2
            else:
                # 2. Line breaks
                l_break = text.rfind("\n", search_start, end)
                if l_break != -1:
                    break_idx = l_break + 1
                else:
                    # 3. Sentence boundaries
                    s_break = text.rfind(". ", search_start, end)
                    if s_break != -1:
                        break_idx = s_break + 2
                    else:
                        # 4. Words
                        w_break = text.rfind(" ", search_start, end)
                        if w_break != -1:
                            break_idx = w_break + 1
                            
            if break_idx != -1:
                end = break_idx
                
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
            
        # Move the sliding window
        start = end
        
        # If the overlap window would exceed remaining length, just grab the rest
        if start >= text_len:
            break
            
        start = max(0, start - chunk_overlap)
        # Prevent infinite loops
        if start >= text_len - chunk_overlap:
            remainder = text[start:].strip()
            if remainder and (not chunks or remainder != chunks[-1]):
                chunks.append(remainder)
            break
            
    return chunks
