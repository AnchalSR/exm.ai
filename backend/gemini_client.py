"""
Gemini API client for AI-powered text and vision analysis.
Supports both text and vision models for subject/slot extraction and question analysis.
"""

import os
import logging
from typing import Optional, Dict, Any, List
import base64
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    genai = None  # type: ignore
    GEMINI_AVAILABLE = False
    logger.warning("google-generativeai not installed. Gemini features will be disabled.")


def get_gemini_api_key() -> Optional[str]:
    """Get Gemini API key from environment variable."""
    return os.getenv("GEMINI_API_KEY")


def initialize_gemini():
    """Initialize Gemini API if key is available."""
    if not GEMINI_AVAILABLE:
        return False
    
    api_key = get_gemini_api_key()
    if not api_key:
        logger.warning("GEMINI_API_KEY not set. Gemini features disabled.")
        return False
    
    try:
        genai.configure(api_key=api_key)
        logger.info("Gemini API initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize Gemini: {e}", exc_info=True)
        return False


# Initialize on import if key is available
GEMINI_INITIALIZED = initialize_gemini() if GEMINI_AVAILABLE else False


def extract_subject_from_text(text: str) -> Dict[str, Optional[str]]:
    """
    Extract subject name and subject code from text using Gemini.
    
    Args:
        text: Text content from PDF or OCR
        
    Returns:
        Dict with 'subject', 'subject_code', 'course_code' keys
    """
    if not GEMINI_INITIALIZED:
        return {"subject": None, "subject_code": None, "course_code": None}
    
    try:
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""Extract the subject information from this text. Return ONLY a JSON object with these keys:
- subject: the full subject name (e.g., "Data Structures and Algorithms")
- subject_code: the subject code (e.g., "CS301", "CSE3011")
- course_code: the course code if different from subject code

Text:
{text[:2000]}

Return JSON only, no other text."""
        
        response = model.generate_content(prompt)
        result_text = response.text.strip()
        
        # Try to parse JSON from response
        import json
        # Remove markdown code blocks if present
        if result_text.startswith("```"):
            result_text = result_text.split("```")[1]
            if result_text.startswith("json"):
                result_text = result_text[4:]
        result_text = result_text.strip()
        
        data = json.loads(result_text)
        return {
            "subject": data.get("subject"),
            "subject_code": data.get("subject_code") or data.get("course_code"),
            "course_code": data.get("course_code")
        }
    except Exception as e:
        logger.error(f"Gemini subject extraction failed: {e}", exc_info=True)
        return {"subject": None, "subject_code": None, "course_code": None}


def extract_comprehensive_metadata(text: str) -> Dict[str, Any]:
    """
    Extract comprehensive metadata from paper text using Gemini.
    Extracts: subject, subject_code, course_code, exam_type, topics, units, keywords.
    
    Args:
        text: Text content from PDF or OCR
        
    Returns:
        Dict with all extracted metadata
    """
    if not GEMINI_INITIALIZED:
        return {
            "subject": None,
            "subject_code": None,
            "course_code": None,
            "exam_type": None,
            "topics": [],
            "units": [],
            "keywords": []
        }
    
    try:
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""Analyze this question paper text and extract comprehensive metadata. Return ONLY a JSON object with these keys:
- subject: the full subject name
- subject_code: the subject code (e.g., "CS301", "CSE3011")
- course_code: the course code if different from subject code
- exam_type: the exam type (CAT-1, CAT-2, FAT, Quiz, Supplementary, Mid-term, Final, etc.)
- topics: array of main topics covered (e.g., ["Arrays", "Linked Lists", "Trees"])
- units: array of unit/chapter names (e.g., ["Unit 1: Introduction", "Unit 2: Data Structures"])
- keywords: array of important keywords (e.g., ["algorithm", "complexity", "sorting"])

Text:
{text[:4000]}

Return ONLY valid JSON, no markdown, no explanations."""
        
        response = model.generate_content(prompt)
        result_text = response.text.strip()
        
        import json
        # Clean response
        if result_text.startswith("```"):
            parts = result_text.split("```")
            for part in parts:
                if "json" in part.lower() or "{" in part:
                    result_text = part
                    if result_text.lower().startswith("json"):
                        result_text = result_text[4:].strip()
                    break
        
        data = json.loads(result_text)
        return {
            "subject": data.get("subject"),
            "subject_code": data.get("subject_code") or data.get("course_code"),
            "course_code": data.get("course_code"),
            "exam_type": data.get("exam_type"),
            "topics": data.get("topics", []),
            "units": data.get("units", []),
            "keywords": data.get("keywords", [])
        }
    except Exception as e:
        logger.error(f"Gemini comprehensive extraction failed: {e}", exc_info=True)
        return {
            "subject": None,
            "subject_code": None,
            "course_code": None,
            "exam_type": None,
            "topics": [],
            "units": [],
            "keywords": []
        }


def extract_slots_from_image(image_path: str) -> List[str]:
    """
    Extract slot patterns (A11, B21, C14, etc.) from timetable image using Gemini Vision.
    
    Args:
        image_path: Path to image file
        
    Returns:
        List of unique slot strings
    """
    if not GEMINI_INITIALIZED:
        return []
    
    try:
        # Read image file
        image_file = Path(image_path)
        if not image_file.exists():
            logger.warning(f"Image file not found: {image_path}")
            return []
        
        # Use Gemini 1.5 Pro Vision (supports images directly)
        model = genai.GenerativeModel('gemini-1.5-pro')
        
        prompt = """Analyze this timetable image and extract all unique slot codes.
Slots are typically in formats like: A11, A12, B21, B22, C14, etc.
Return ONLY a JSON array of unique slot strings, no other text.
Example: ["A11", "A12", "B21", "C14"]"""
        
        # Read image as bytes
        with open(image_path, "rb") as img_file:
            image_data = img_file.read()
        
        # Generate content with image
        response = model.generate_content([
            prompt,
            {
                "mime_type": "image/jpeg" if image_path.lower().endswith((".jpg", ".jpeg")) else "image/png",
                "data": image_data
            }
        ])
        
        result_text = response.text.strip()
        import json
        
        # Clean response
        if result_text.startswith("```"):
            parts = result_text.split("```")
            for part in parts:
                if "json" in part.lower() or "[" in part:
                    result_text = part
                    if result_text.lower().startswith("json"):
                        result_text = result_text[4:].strip()
                    break
        
        slots = json.loads(result_text)
        if isinstance(slots, list):
            return [str(s).strip().upper() for s in slots if s]
        return []
    except Exception as e:
        logger.error(f"Gemini slot extraction failed: {e}", exc_info=True)
        # Fallback to OCR if available
        try:
            from ocr_utils import extract_text_from_image, extract_slots_from_text
            ocr_text = extract_text_from_image(image_path)
            if ocr_text:
                return extract_slots_from_text(ocr_text)
        except:
            pass
        return []


def analyze_questions_with_gemini(texts: List[str], subject: str) -> Dict[str, Any]:
    """
    Use Gemini to analyze questions and find patterns.
    
    Args:
        texts: List of paper text contents
        subject: Subject name for context
        
    Returns:
        Dict with analysis results
    """
    if not GEMINI_INITIALIZED:
        return {
            "most_frequent_questions": [],
            "repeated_topics": [],
            "important_units": [],
            "summary": "Gemini API not available"
        }
    
    try:
        combined_text = "\n\n---\n\n".join(texts[:5])  # Limit to 5 papers for token efficiency
        if len(combined_text) > 30000:
            combined_text = combined_text[:30000]
        
        model = genai.GenerativeModel('gemini-pro')
        prompt = f"""Analyze these question papers for the subject "{subject}".

Extract and return a JSON object with:
1. most_frequent_questions: Array of {{"question": string, "frequency": number}} for top 10 most repeated questions
2. repeated_topics: Array of topic names that appear frequently
3. important_units: Array of unit/chapter names that are most important based on question frequency

Text content:
{combined_text}

Return ONLY valid JSON, no markdown, no explanations."""
        
        response = model.generate_content(prompt)
        result_text = response.text.strip()
        
        # Clean response
        import json
        if result_text.startswith("```"):
            parts = result_text.split("```")
            for part in parts:
                if "json" in part.lower() or "{" in part:
                    result_text = part
                    if result_text.lower().startswith("json"):
                        result_text = result_text[4:].strip()
                    break
        
        data = json.loads(result_text)
        return {
            "most_frequent_questions": data.get("most_frequent_questions", []),
            "repeated_topics": data.get("repeated_topics", []),
            "important_units": data.get("important_units", []),
            "summary": f"Analysis complete for {subject}"
        }
    except Exception as e:
        logger.error(f"Gemini question analysis failed: {e}", exc_info=True)
        return {
            "most_frequent_questions": [],
            "repeated_topics": [],
            "important_units": [],
            "summary": f"Analysis failed: {str(e)}"
        }
