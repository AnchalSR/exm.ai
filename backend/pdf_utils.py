"""
PDF text extraction utility for production use.
Uses pdfplumber for parsing. Returns empty string on non-PDF or errors.
Includes error handling, logging, and memory management.
"""

import os
import logging
from typing import Optional

# Configure logging
logger = logging.getLogger(__name__)

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    pdfplumber = None  # type: ignore
    PDFPLUMBER_AVAILABLE = False
    logger.warning("pdfplumber not installed. PDF extraction will be disabled.")


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract plain text from a PDF file.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Extracted text as string, or empty string on failure
        
    Production considerations:
    - Handles large PDFs efficiently
    - Memory-safe (processes page by page)
    - Graceful error handling
    """
    if not PDFPLUMBER_AVAILABLE:
        logger.warning("PDF extraction attempted but pdfplumber is not available")
        return ""
        
    if not file_path or not isinstance(file_path, str):
        logger.debug("Invalid file_path provided")
        return ""
        
    path = os.path.abspath(file_path)
    
    if not os.path.isfile(path):
        logger.debug(f"File not found: {path}")
        return ""
        
    if not path.lower().endswith(".pdf"):
        logger.debug(f"File is not a PDF: {path}")
        return ""
    
    try:
        text_parts: list[str] = []
        with pdfplumber.open(path) as pdf:
            total_pages = len(pdf.pages)
            logger.debug(f"Processing PDF with {total_pages} pages: {path}")
            
            for page_num, page in enumerate(pdf.pages, 1):
                try:
                    if page is not None:
                        t = page.extract_text()
                        if t and isinstance(t, str) and t.strip():
                            text_parts.append(t)
                except Exception as page_error:
                    logger.warning(f"Error extracting text from page {page_num}: {page_error}")
                    continue
        
        result = "\n".join(text_parts) if text_parts else ""
        logger.info(f"Extracted {len(result)} characters from PDF: {path}")
        return result
        
    except Exception as e:
        logger.error(f"Failed to extract text from PDF {path}: {e}", exc_info=True)
        return ""
