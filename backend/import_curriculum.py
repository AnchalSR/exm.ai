"""
Script to parse curriculum PDF and extract subjects.
Extracts subject name and subject code, stores in database.
"""

import os
import sys
import sqlite3
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pdf_utils import extract_text_from_pdf
from gemini_client import extract_subject_from_text, GEMINI_INITIALIZED

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database path
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(_BASE_DIR, "papers.db")


def extract_subjects_from_curriculum(pdf_path: str) -> list:
    """
    Extract subjects from curriculum PDF.
    Returns list of dicts with 'name' and 'code' keys.
    """
    if not os.path.exists(pdf_path):
        logger.error(f"PDF file not found: {pdf_path}")
        return []
    
    logger.info(f"Extracting text from: {pdf_path}")
    text = extract_text_from_pdf(pdf_path)
    
    if not text or len(text) < 100:
        logger.error("Failed to extract sufficient text from PDF")
        return []
    
    logger.info(f"Extracted {len(text)} characters from PDF")
    
    subjects = []
    
    # Method 1: Use Gemini AI to extract subjects
    if GEMINI_INITIALIZED:
        logger.info("Using Gemini AI to extract subjects...")
        try:
            # Split text into chunks and process
            chunk_size = 5000
            chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
            
            seen_codes = set()
            for i, chunk in enumerate(chunks[:10]):  # Limit to first 10 chunks
                result = extract_subject_from_text(chunk)
                if result.get("subject") and result.get("subject_code"):
                    code = result["subject_code"]
                    if code not in seen_codes:
                        subjects.append({
                            "name": result["subject"],
                            "code": code
                        })
                        seen_codes.add(code)
                        logger.info(f"Extracted: {result['subject']} ({code})")
        except Exception as e:
            logger.error(f"Gemini extraction failed: {e}")
    
    # Method 2: Pattern-based extraction (fallback)
    if not subjects:
        logger.info("Using pattern-based extraction...")
        import re
        
        # Common patterns for subject codes (e.g., CS301, CSE3011, 22BAI10333)
        code_patterns = [
            r'\b([A-Z]{2,4}\d{3,6})\b',  # CS301, CSE3011
            r'\b(\d{2}[A-Z]{3}\d{5})\b',  # 22BAI10333
            r'\b([A-Z]+\d+[A-Z]*)\b',     # Generic pattern
        ]
        
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if len(line) < 5:
                continue
            
            # Look for subject code patterns
            for pattern in code_patterns:
                matches = re.findall(pattern, line)
                for match in matches:
                    # Try to find subject name near the code
                    # Usually format: "Subject Name (CODE)" or "CODE - Subject Name"
                    if '(' in line or '-' in line:
                        # Extract name
                        name_match = re.search(r'([A-Z][a-zA-Z\s&]+)', line)
                        if name_match:
                            name = name_match.group(1).strip()
                            if len(name) > 3 and len(name) < 100:
                                subjects.append({
                                    "name": name,
                                    "code": match
                                })
                                logger.info(f"Pattern match: {name} ({match})")
                                break
    
    # Deduplicate by code
    seen = {}
    unique_subjects = []
    for subj in subjects:
        code = subj.get("code", "").upper().strip()
        if code and code not in seen:
            seen[code] = True
            unique_subjects.append(subj)
    
    logger.info(f"Extracted {len(unique_subjects)} unique subjects")
    return unique_subjects


def import_to_database(subjects: list, dry_run: bool = False):
    """Import subjects to database."""
    if not subjects:
        logger.warning("No subjects to import")
        return
    
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Ensure subjects table exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        imported = 0
        skipped = 0
        errors = 0
        
        for subj in subjects:
            code = subj.get("code", "").strip().upper()
            name = subj.get("name", "").strip()
            
            if not code or not name:
                errors += 1
                logger.warning(f"Skipping invalid subject: {subj}")
                continue
            
            if dry_run:
                logger.info(f"[DRY RUN] Would import: {name} ({code})")
                imported += 1
            else:
                try:
                    cursor.execute("""
                        INSERT OR IGNORE INTO subjects (code, name)
                        VALUES (?, ?)
                    """, (code, name))
                    
                    if cursor.rowcount > 0:
                        imported += 1
                        logger.info(f"Imported: {name} ({code})")
                    else:
                        skipped += 1
                        logger.debug(f"Already exists: {name} ({code})")
                except sqlite3.Error as e:
                    errors += 1
                    logger.error(f"Error importing {name} ({code}): {e}")
        
        if not dry_run:
            conn.commit()
        
        logger.info(f"\nImport Summary:")
        logger.info(f"  Imported: {imported}")
        logger.info(f"  Skipped (duplicates): {skipped}")
        logger.info(f"  Errors: {errors}")
        
        conn.close()
        
    except Exception as e:
        logger.error(f"Database error: {e}", exc_info=True)
        raise


def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("Usage: python import_curriculum.py <pdf_path> [--dry-run]")
        print("\nExample:")
        print("  python import_curriculum.py Curriculum_Student_BTECH-BAI-2022_22BAI10333.pdf")
        print("  python import_curriculum.py path/to/curriculum.pdf --dry-run")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    dry_run = "--dry-run" in sys.argv
    
    if not os.path.exists(pdf_path):
        logger.error(f"File not found: {pdf_path}")
        sys.exit(1)
    
    logger.info(f"Processing curriculum PDF: {pdf_path}")
    if dry_run:
        logger.info("DRY RUN MODE - No changes will be made to database")
    
    # Extract subjects
    subjects = extract_subjects_from_curriculum(pdf_path)
    
    if not subjects:
        logger.error("No subjects extracted. Check PDF format and Gemini API key.")
        sys.exit(1)
    
    # Import to database
    import_to_database(subjects, dry_run=dry_run)
    
    logger.info("Done!")


if __name__ == "__main__":
    main()
