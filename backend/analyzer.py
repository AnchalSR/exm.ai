"""
Question frequency analyzer for production use.
Extracts question-like segments from paper text via regex, counts frequency, returns top N.
Includes improved regex patterns, normalization, and error handling.
"""

import re
import logging
from collections import Counter
from typing import Optional, List, Dict

# Configure logging
logger = logging.getLogger(__name__)

# Enhanced patterns for question detection:
# - "Q1.", "Q.1", "Q 1.", "Q1)", "Q1:"
# - "Question 1", "QUESTION 1", "Question: 1"
# - "1.", "1)", "1:", "1)"
# - Handles various formats and whitespace
_QUESTION_PATTERNS = [
    re.compile(r"(?im)(?:^|\s)(?:Q\.?\s*\d+[\.\):]?)\s*([^\n]+?)(?=\s*(?:Q\.?\s*\d+|Question\s*\d+|\d+[\.\):]|$))", re.DOTALL),
    re.compile(r"(?im)(?:^|\s)(?:Question\s*\d+[\.\):]?)\s*([^\n]+?)(?=\s*(?:Q\.?\s*\d+|Question\s*\d+|\d+[\.\):]|$))", re.DOTALL),
    re.compile(r"(?im)(?:^|\s)(\d+[\.\):])\s*([^\n]+?)(?=\s*(?:Q\.?\s*\d+|Question\s*\d+|\d+[\.\):]|$))", re.DOTALL),
]

# Pattern for standalone numbered questions (most common)
_STANDALONE_QUESTION = re.compile(
    r"(?im)(?:^|\n)\s*(\d+[\.\):])\s+([A-Z][^\n]{10,}?)(?=\s*(?:\d+[\.\):]|Q\.?\s*\d+|Question\s*\d+|$))",
    re.DOTALL
)


def _normalize(s: str) -> str:
    """
    Normalize text for grouping: strip, lower, collapse whitespace.
    Removes extra punctuation and standardizes spacing.
    """
    if not s or not isinstance(s, str):
        return ""
    # Remove extra whitespace, normalize to lowercase
    normalized = " ".join(s.lower().split()).strip()
    # Remove leading/trailing punctuation that might vary
    normalized = normalized.strip(".,;:!?")
    return normalized


def _clean_question(text: str) -> str:
    """
    Clean extracted question text:
    - Remove common prefixes/suffixes
    - Remove excessive whitespace
    - Limit length to prevent memory issues
    """
    if not text:
        return ""
    # Remove common question prefixes
    text = re.sub(r"^(?:what|how|why|when|where|who|explain|describe|define|list|state|write|solve|calculate|prove|show)\s+", "", text, flags=re.IGNORECASE)
    # Limit length (prevent extremely long questions from causing issues)
    max_length = 500
    if len(text) > max_length:
        text = text[:max_length].rsplit(" ", 1)[0] + "..."
    return text.strip()


def extract_questions(text: Optional[str]) -> List[str]:
    """
    Extract question-like segments from concatenated paper text.
    Uses multiple regex patterns for better coverage.
    
    Args:
        text: Raw text from PDF
        
    Returns:
        List of normalized question texts
    """
    if not text or not isinstance(text, str):
        return []
    
    questions: List[str] = []
    seen = set()  # Deduplicate during extraction
    
    try:
        # Try standalone pattern first (most reliable)
        for match in _STANDALONE_QUESTION.finditer(text):
            question_text = match.group(2) if match.lastindex >= 2 else match.group(0)
            if question_text:
                cleaned = _clean_question(question_text)
                normalized = _normalize(cleaned)
                if len(normalized) > 5 and normalized not in seen:  # Minimum length check
                    seen.add(normalized)
                    questions.append(normalized)
        
        # Fallback to other patterns if standalone didn't find much
        if len(questions) < 3:
            for pattern in _QUESTION_PATTERNS:
                for match in pattern.finditer(text):
                    question_text = match.group(1) if match.lastindex >= 1 else match.group(0)
                    if question_text:
                        cleaned = _clean_question(question_text)
                        normalized = _normalize(cleaned)
                        if len(normalized) > 5 and normalized not in seen:
                            seen.add(normalized)
                            questions.append(normalized)
    
    except Exception as e:
        logger.error(f"Error extracting questions from text: {e}", exc_info=True)
        return []
    
    logger.debug(f"Extracted {len(questions)} unique questions from text")
    return questions


def top_frequent_questions(
    texts: List[Optional[str]],
    top_n: int = 20,
) -> List[Dict[str, any]]:
    """
    From a list of paper texts, extract questions, count frequency, return top N.
    
    Args:
        texts: List of paper text strings (can include None/empty)
        top_n: Number of top questions to return (default 20, max 100)
        
    Returns:
        List of dicts with "question" and "frequency" keys, sorted by frequency desc
    """
    if top_n < 1:
        top_n = 20
    if top_n > 100:  # Safety limit
        top_n = 100
        logger.warning(f"top_n capped at 100 for performance")
    
    all_questions: List[str] = []
    
    try:
        for idx, t in enumerate(texts):
            if t:
                questions = extract_questions(t)
                all_questions.extend(questions)
                if idx % 10 == 0:  # Log progress for large batches
                    logger.debug(f"Processed {idx + 1}/{len(texts)} papers")
    except Exception as e:
        logger.error(f"Error processing texts: {e}", exc_info=True)
        return []
    
    if not all_questions:
        logger.info("No questions extracted from provided texts")
        return []
    
    try:
        counter = Counter(all_questions)
        results = [
            {"question": q, "frequency": c}
            for q, c in counter.most_common(top_n)
        ]
        logger.info(f"Returning top {len(results)} questions from {len(counter)} unique questions")
        return results
    except Exception as e:
        logger.error(f"Error counting questions: {e}", exc_info=True)
        return []
