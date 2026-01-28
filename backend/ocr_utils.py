"""
OCR utilities for extracting text from images.
Supports EasyOCR (preferred) and Tesseract (fallback).
"""

import os
import logging
from typing import Optional, List
from PIL import Image

logger = logging.getLogger(__name__)

# Try EasyOCR first
try:
    import easyocr
    EASYOCR_AVAILABLE = True
    reader = None  # Initialize on first use
except ImportError:
    easyocr = None  # type: ignore
    EASYOCR_AVAILABLE = False
    reader = None

# Fallback to Tesseract
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    pytesseract = None  # type: ignore
    TESSERACT_AVAILABLE = False


def initialize_easyocr():
    """Initialize EasyOCR reader (lazy loading)."""
    global reader
    if not EASYOCR_AVAILABLE:
        return False
    if reader is None:
        try:
            reader = easyocr.Reader(['en'], gpu=False)  # Use CPU for compatibility
            logger.info("EasyOCR initialized")
            return True
        except Exception as e:
            logger.warning(f"EasyOCR initialization failed: {e}")
            return False
    return True


def extract_text_from_image_easyocr(image_path: str) -> str:
    """Extract text using EasyOCR."""
    if not initialize_easyocr() or reader is None:
        return ""
    
    try:
        results = reader.readtext(image_path)
        text_parts = [result[1] for result in results]  # result[1] is the text
        return "\n".join(text_parts)
    except Exception as e:
        logger.error(f"EasyOCR extraction failed: {e}", exc_info=True)
        return ""


def extract_text_from_image_tesseract(image_path: str) -> str:
    """Extract text using Tesseract OCR (fallback)."""
    if not TESSERACT_AVAILABLE:
        return ""
    
    try:
        image = Image.open(image_path)
        text = pytesseract.image_to_string(image)
        return text.strip()
    except Exception as e:
        logger.error(f"Tesseract extraction failed: {e}", exc_info=True)
        return ""


def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from image using OCR.
    Tries EasyOCR first, falls back to Tesseract.
    
    Args:
        image_path: Path to image file
        
    Returns:
        Extracted text as string
    """
    if not image_path or not os.path.isfile(image_path):
        return ""
    
    # Try EasyOCR first
    if EASYOCR_AVAILABLE:
        text = extract_text_from_image_easyocr(image_path)
        if text and len(text.strip()) > 10:
            logger.info(f"Extracted {len(text)} characters using EasyOCR")
            return text
    
    # Fallback to Tesseract
    if TESSERACT_AVAILABLE:
        text = extract_text_from_image_tesseract(image_path)
        if text and len(text.strip()) > 10:
            logger.info(f"Extracted {len(text)} characters using Tesseract")
            return text
    
    logger.warning(f"No OCR text extracted from {image_path}")
    return ""


def extract_slots_from_text(text: str) -> List[str]:
    """
    Extract slot patterns from text using regex.
    Looks for patterns like A11, A12, B21, C14, etc.
    
    Args:
        text: Text content from OCR or PDF
        
    Returns:
        List of unique slot strings
    """
    import re
    
    # Pattern: Letter(s) followed by 1-3 digits
    # Examples: A11, A12, B21, C14, CS301, etc.
    pattern = r'\b([A-Z]{1,3}\d{1,3})\b'
    matches = re.findall(pattern, text.upper())
    
    # Filter and deduplicate
    slots = list(set([m for m in matches if len(m) >= 2 and len(m) <= 6]))
    slots.sort()
    
    logger.debug(f"Extracted {len(slots)} slots from text: {slots}")
    return slots
