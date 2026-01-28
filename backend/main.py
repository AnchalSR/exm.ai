"""
FastAPI backend for PYQ Platform - Production Ready with AI Features
Handles PDF/image uploads, AI extraction, analysis, and visitor tracking.
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import os
import sqlite3
import logging
import json
from contextlib import contextmanager
from typing import Optional, List, Dict, Any
from datetime import datetime

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, use system env vars

from pdf_utils import extract_text_from_pdf
from analyzer import top_frequent_questions
from gemini_client import (
    extract_subject_from_text,
    extract_slots_from_image,
    analyze_questions_with_gemini,
    extract_comprehensive_metadata,
    GEMINI_INITIALIZED
)
from ocr_utils import extract_text_from_image, extract_slots_from_text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Resolve paths relative to this file so they work from any cwd
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(_BASE_DIR, "uploads")
DB_FILE = os.path.join(_BASE_DIR, "papers.db")
SUBJECTS_JSON = os.path.join(_BASE_DIR, "subjects.json")

# Upload limits
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

app = FastAPI(
    title="PYQ Platform API",
    description="AI-powered question paper analysis system with Gemini integration",
    version="2.0.0"
)

# ============ CORS ============
# Get allowed origins from environment variable
# Format: "https://example.com,https://app.example.com" or "*" for all
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*")
if ALLOWED_ORIGINS == "*":
    cors_origins = ["*"]
else:
    cors_origins = [origin.strip() for origin in ALLOWED_ORIGINS.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ Upload Folder ============
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE, timeout=10.0)
        conn.row_factory = sqlite3.Row
        yield conn
        conn.commit()
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
        logger.error(f"Database error: {e}", exc_info=True)
        raise
    finally:
        if conn:
            conn.close()


def create_all_tables():
    """Create all required database tables."""
    try:
        with get_db() as db:
            cursor = db.cursor()

            # Papers table (enhanced)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS papers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    subject_code TEXT,
                    teacher TEXT NOT NULL,
                    exam_type TEXT NOT NULL,
                    slot TEXT,
                    file TEXT NOT NULL,
                    file_name TEXT,
                    paper_text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Subjects table (with unique constraints)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS subjects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(code),
                    UNIQUE(name)
                )
            """)
            
            # Slots table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slot_code TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Mappings table (subject × slot combinations)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mappings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject_code TEXT NOT NULL,
                    slot_code TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(subject_code, slot_code)
                )
            """)
            
            # Analysis results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analysis_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    analysis_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Visitors table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS visitors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ip_address TEXT,
                    user_agent TEXT,
                    page_path TEXT,
                    visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Topic statistics table (for analytics)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS topic_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic_name TEXT NOT NULL,
                    subject_code TEXT,
                    subject TEXT,
                    slot TEXT,
                    exam_type TEXT,
                    count INTEGER DEFAULT 1,
                    semester TEXT,
                    year INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Analytics cache table (for performance)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analytics_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cache_key TEXT UNIQUE NOT NULL,
                    cache_data TEXT NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Uploads metadata table (enhanced tracking)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS uploads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paper_id INTEGER,
                    file_size INTEGER,
                    file_type TEXT,
                    upload_duration REAL,
                    ai_extraction_time REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (paper_id) REFERENCES papers(id)
                )
            """)

            # Create indexes (only if columns exist)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_papers_subject ON papers(subject)")
            try:
                cursor.execute("SELECT subject_code FROM papers LIMIT 1")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_papers_subject_code ON papers(subject_code)")
            except sqlite3.OperationalError:
                pass  # Column doesn't exist yet, will be added by ensure_schema()
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_subjects_code ON subjects(code)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mappings_subject ON mappings(subject_code)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_analysis_subject ON analysis_results(subject)")
            try:
                cursor.execute("SELECT topic_name FROM topic_stats LIMIT 1")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_topic_stats_topic ON topic_stats(topic_name)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_topic_stats_subject ON topic_stats(subject_code)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_topic_stats_exam ON topic_stats(exam_type)")
            except sqlite3.OperationalError:
                pass  # Table doesn't exist yet
            try:
                cursor.execute("SELECT cache_key FROM analytics_cache LIMIT 1")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_analytics_cache_key ON analytics_cache(cache_key)")
            except sqlite3.OperationalError:
                pass  # Table doesn't exist yet
            try:
                cursor.execute("SELECT page_path FROM visitors LIMIT 1")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_visitors_page ON visitors(page_path)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_visitors_date ON visitors(visited_at)")
            except sqlite3.OperationalError:
                pass  # Column doesn't exist yet, will be added by ensure_schema()
            
            logger.info("All database tables and indexes created/verified")
    except Exception as e:
        logger.error(f"Failed to create tables: {e}", exc_info=True)
        raise


def ensure_schema():
    """Add missing columns to existing tables."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            
            # Check and update papers table
            cursor.execute("PRAGMA table_info(papers)")
            rows = cursor.fetchall()
            if rows:
                columns = {row[1] for row in rows}
                
                if "subject_code" not in columns:
                    cursor.execute("ALTER TABLE papers ADD COLUMN subject_code TEXT")
                    logger.info("Added 'subject_code' column to papers")
                if "slot" not in columns:
                    cursor.execute("ALTER TABLE papers ADD COLUMN slot TEXT")
                    logger.info("Added 'slot' column to papers")
                if "file_name" not in columns:
                    cursor.execute("ALTER TABLE papers ADD COLUMN file_name TEXT")
                    logger.info("Added 'file_name' column to papers")
                if "paper_text" not in columns:
                    cursor.execute("ALTER TABLE papers ADD COLUMN paper_text TEXT")
                    logger.info("Added 'paper_text' column to papers")
                if "created_at" not in columns:
                    cursor.execute("ALTER TABLE papers ADD COLUMN created_at TIMESTAMP")
                    cursor.execute("UPDATE papers SET created_at = datetime('now') WHERE created_at IS NULL")
                    logger.info("Added 'created_at' column to papers")
            
            # Check and update visitors table
            cursor.execute("PRAGMA table_info(visitors)")
            rows = cursor.fetchall()
            if rows:
                columns = {row[1] for row in rows}
                if "page_path" not in columns:
                    cursor.execute("ALTER TABLE visitors ADD COLUMN page_path TEXT")
                    logger.info("Added 'page_path' column to visitors")
            
            # Check and update visitors table
            cursor.execute("PRAGMA table_info(visitors)")
            rows = cursor.fetchall()
            if rows:
                columns = {row[1] for row in rows}
                
                if "page_path" not in columns:
                    cursor.execute("ALTER TABLE visitors ADD COLUMN page_path TEXT")
                    logger.info("Added 'page_path' column to visitors")
    except Exception as e:
        logger.error(f"Schema migration error: {e}", exc_info=True)


def filename_exists(filename: str) -> bool:
    """Check if filename already exists."""
    if not filename:
        return False
    file_path = os.path.join(UPLOAD_DIR, filename)
    if os.path.exists(file_path):
        return True
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("SELECT 1 FROM papers WHERE file = ? OR file_name = ? LIMIT 1", (filename, filename))
            return cursor.fetchone() is not None
    except Exception as e:
        logger.error(f"Error checking filename: {e}", exc_info=True)
        return False


def check_duplicate_paper(subject: str, subject_code: Optional[str], exam_type: Optional[str], slot: Optional[str], file_hash: Optional[str] = None) -> bool:
    """
    Check if a paper with same subject, code, exam_type, and slot already exists.
    Returns True if duplicate found.
    """
    try:
        with get_db() as db:
            cursor = db.cursor()
            query = "SELECT 1 FROM papers WHERE subject = ?"
            params = [subject]
            
            if subject_code:
                query += " AND subject_code = ?"
                params.append(subject_code)
            if exam_type:
                query += " AND exam_type = ?"
                params.append(exam_type)
            if slot:
                query += " AND slot = ?"
                params.append(slot)
            
            query += " LIMIT 1"
            cursor.execute(query, params)
            return cursor.fetchone() is not None
    except Exception as e:
        logger.error(f"Error checking duplicate: {e}", exc_info=True)
        return False


def check_duplicate_subject(code: str, name: str) -> bool:
    """Check if subject with same code or name already exists."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("SELECT 1 FROM subjects WHERE code = ? OR name = ? LIMIT 1", (code, name))
            return cursor.fetchone() is not None
    except Exception as e:
        logger.error(f"Error checking duplicate subject: {e}", exc_info=True)
        return False


def load_subjects_json() -> List[Dict[str, str]]:
    """Load subjects from JSON file."""
    if os.path.exists(SUBJECTS_JSON):
        try:
            with open(SUBJECTS_JSON, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load subjects.json: {e}", exc_info=True)
    return []


def save_subjects_json(subjects: List[Dict[str, str]]):
    """Save subjects to JSON file."""
    try:
        with open(SUBJECTS_JSON, "w") as f:
            json.dump(subjects, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save subjects.json: {e}", exc_info=True)


# Initialize database
try:
    create_all_tables()
    ensure_schema()
    # Re-create indexes after schema migration
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("PRAGMA table_info(papers)")
            columns = {row[1] for row in cursor.fetchall()}
            if "subject_code" in columns:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_papers_subject_code ON papers(subject_code)")
    except Exception:
        pass
except Exception as e:
    logger.critical(f"Database initialization failed: {e}", exc_info=True)
    raise


# ============ Routes ============

@app.get("/")
def home():
    """Health check endpoint."""
    return {"msg": "Backend running", "version": "2.0.0", "gemini_available": GEMINI_INITIALIZED}


@app.get("/health")
def health_check():
    """Detailed health check."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("SELECT COUNT(*) FROM papers")
            paper_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM visitors")
            visitor_count = cursor.fetchone()[0]
        
        return {
            "status": "healthy",
            "database": "connected",
            "papers_count": paper_count,
            "visitors_count": visitor_count,
            "upload_dir_exists": os.path.exists(UPLOAD_DIR),
            "gemini_available": GEMINI_INITIALIZED
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )


@app.post("/upload")
async def upload_paper(
    subject: Optional[str] = Form(None),
    subject_code: Optional[str] = Form(None),
    teacher: Optional[str] = Form(None),
    exam_type: Optional[str] = Form(None),
    slot: Optional[str] = Form(None),
    auto_detect: bool = Form(False),
    file: UploadFile = File(...)
):
    """
    Upload a question paper (PDF/Image) with optional AI auto-detection.
    
    If auto_detect=True and subject/subject_code not provided, uses Gemini to extract.
    """
    if not file.filename or not file.filename.strip():
        raise HTTPException(status_code=400, detail="No file selected")

    try:
        contents = await file.read()
        
        if len(contents) > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail=f"File too large. Maximum size is {MAX_FILE_SIZE / (1024*1024):.0f}MB.")
        
        if filename_exists(file.filename):
            raise HTTPException(status_code=409, detail="A file with this name already exists.")
        
        if not file.filename.lower().endswith((".pdf", ".jpg", ".jpeg", ".png")):
            raise HTTPException(status_code=400, detail="Invalid file type. Only PDF, JPG, and PNG are supported.")
        
        # Save file
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            buffer.write(contents)
        logger.info(f"File saved: {file.filename}")
        
        # Extract text based on file type
        paper_text = ""
        extracted_subject = None
        extracted_code = None
        extracted_slots = []
        extracted_metadata = {}
        
        is_pdf = file.filename.lower().endswith(".pdf")
        is_image = file.filename.lower().endswith((".jpg", ".jpeg", ".png"))
        
        if is_pdf:
            paper_text = extract_text_from_pdf(file_path) or ""
            if auto_detect and (not subject or not subject_code or not exam_type):
                # Use Gemini to extract comprehensive metadata
                if paper_text and GEMINI_INITIALIZED:
                    if not subject or not subject_code:
                        result = extract_subject_from_text(paper_text[:5000])
                        extracted_subject = result.get("subject")
                        extracted_code = result.get("subject_code") or result.get("course_code")
                    # Extract comprehensive metadata (topics, units, keywords, exam_type)
                    if len(paper_text) > 100:
                        extracted_metadata = extract_comprehensive_metadata(paper_text[:4000])
                        if not extracted_subject:
                            extracted_subject = extracted_metadata.get("subject")
                        if not extracted_code:
                            extracted_code = extracted_metadata.get("subject_code")
        elif is_image:
            # OCR for images
            ocr_text = extract_text_from_image(file_path)
            paper_text = ocr_text
            if auto_detect:
                if GEMINI_INITIALIZED:
                    # Try Gemini Vision for slots
                    extracted_slots = extract_slots_from_image(file_path)
                # Also try regex on OCR text
                if not extracted_slots:
                    extracted_slots = extract_slots_from_text(ocr_text)
                # Extract subject if not provided
                if (not subject or not subject_code) and ocr_text and GEMINI_INITIALIZED:
                    if len(ocr_text) > 100:
                        extracted_metadata = extract_comprehensive_metadata(ocr_text[:4000])
                        extracted_subject = extracted_metadata.get("subject")
                        extracted_code = extracted_metadata.get("subject_code")
                    else:
                        result = extract_subject_from_text(ocr_text[:5000])
                        extracted_subject = result.get("subject")
                        extracted_code = result.get("subject_code")
        
        # Use extracted values if manual values not provided
        final_subject = subject or extracted_subject or extracted_metadata.get("subject") or ""
        final_subject_code = subject_code or extracted_code or extracted_metadata.get("subject_code") or ""
        final_slot = slot or (extracted_slots[0] if extracted_slots else "")
        final_teacher = teacher or ""
        final_exam_type = exam_type or extracted_metadata.get("exam_type") or ""
        extracted_topics = extracted_metadata.get("topics", [])
        extracted_units = extracted_metadata.get("units", [])
        extracted_keywords = extracted_metadata.get("keywords", [])
        
        # Validate required fields
        if not final_subject:
            raise HTTPException(status_code=400, detail="Subject is required. Enable auto-detect or provide manually.")
        
        # Check for duplicate paper (same subject, code, exam_type, slot)
        if check_duplicate_paper(final_subject, final_subject_code, final_exam_type, final_slot):
            # Remove uploaded file if duplicate
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except:
                    pass
            raise HTTPException(
                status_code=409,
                detail=f"A paper with this combination already exists: {final_subject} {final_subject_code or ''} {final_exam_type or ''} {final_slot or ''}"
            )
        
        # Store in database
        try:
            with get_db() as db:
                cursor = db.cursor()
                cursor.execute("""
                    INSERT INTO papers (subject, subject_code, teacher, exam_type, slot, file, file_name, paper_text)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    final_subject.strip(),
                    final_subject_code.strip() if final_subject_code else None,
                    final_teacher.strip() if final_teacher else None,
                    final_exam_type.strip() if final_exam_type else None,
                    final_slot.strip() if final_slot else None,
                    file.filename,
                    file.filename,  # file_name same as file for now
                    paper_text
                ))
                paper_id = cursor.lastrowid
                
                # Save subject to subjects table if code provided (with duplicate check)
                if final_subject_code:
                    code_clean = final_subject_code.strip().upper()
                    name_clean = final_subject.strip()
                    if not check_duplicate_subject(code_clean, name_clean):
                        cursor.execute("""
                            INSERT OR IGNORE INTO subjects (code, name) VALUES (?, ?)
                        """, (code_clean, name_clean))
                        logger.info(f"Added new subject: {name_clean} ({code_clean})")
                    else:
                        logger.debug(f"Subject already exists: {name_clean} ({code_clean})")
                
                # Save slots
                for slot_code in extracted_slots:
                    if slot_code:
                        cursor.execute("""
                            INSERT OR IGNORE INTO slots (slot_code) VALUES (?)
                        """, (slot_code.strip().upper(),))
                
                # Store topics in topic_stats
                if extracted_topics:
                    for topic in extracted_topics:
                        if topic and topic.strip():
                            cursor.execute("""
                                INSERT INTO topic_stats (topic_name, subject_code, subject, slot, exam_type, count)
                                VALUES (?, ?, ?, ?, ?, 1)
                                ON CONFLICT DO UPDATE SET 
                                    count = count + 1,
                                    updated_at = CURRENT_TIMESTAMP
                            """, (
                                topic.strip(),
                                final_subject_code if final_subject_code else None,
                                final_subject if final_subject else None,
                                final_slot if final_slot else None,
                                final_exam_type if final_exam_type else None
                            ))
                
                logger.info(f"Paper saved: ID={paper_id}, subject={final_subject}, topics={len(extracted_topics)}")
        except sqlite3.Error as e:
            logger.error(f"Database error: {e}", exc_info=True)
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except:
                    pass
            raise HTTPException(status_code=500, detail="Database error. File not saved.")
        
        return {
            "status": "success",
            "filename": file.filename,
            "id": paper_id,
            "subject": final_subject,
            "subject_code": final_subject_code,
            "slot": final_slot,
            "text_extracted": len(paper_text) > 0,
            "auto_detected": {
                "subject": extracted_subject is not None,
                "subject_code": extracted_code is not None,
                "slots": extracted_slots
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error during upload.")


@app.get("/papers")
def get_papers():
    """Get all papers with metadata."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT id, subject, subject_code, teacher, exam_type, slot, file, file_name, created_at
                FROM papers
                ORDER BY created_at DESC
            """)
            rows = cursor.fetchall()
        
        return [
            {
                "id": row["id"],
                "subject": row["subject"],
                "subject_code": row["subject_code"],
                "teacher": row["teacher"],
                "exam_type": row["exam_type"],
                "slot": row["slot"],
                "file": row["file"],
                "file_name": row["file_name"] or row["file"],
                "created_at": row["created_at"]
            }
            for row in rows
        ]
    except Exception as e:
        logger.error(f"Error fetching papers: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch papers.")


@app.get("/subjects")
def get_subjects():
    """Get all subjects from database and JSON file."""
    try:
        subjects_list = []
        
        # From database
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("SELECT code, name FROM subjects ORDER BY name")
            rows = cursor.fetchall()
            for row in rows:
                subjects_list.append({"code": row["code"], "name": row["name"]})
        
        # From JSON file
        json_subjects = load_subjects_json()
        for subj in json_subjects:
            if not any(s["code"] == subj.get("code") for s in subjects_list):
                subjects_list.append(subj)
        
        return {"subjects": subjects_list}
    except Exception as e:
        logger.error(f"Error fetching subjects: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch subjects.")


@app.post("/subjects")
def add_subject(code: str = Form(...), name: str = Form(...)):
    """Add a subject to the database (DB only, no JSON)."""
    try:
        code_clean = code.strip().upper()
        name_clean = name.strip()
        
        # Check for duplicates
        if check_duplicate_subject(code_clean, name_clean):
            raise HTTPException(
                status_code=409,
                detail=f"Subject with code '{code_clean}' or name '{name_clean}' already exists."
            )
        
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                INSERT INTO subjects (code, name) VALUES (?, ?)
            """, (code_clean, name_clean))
        
        return {"status": "success", "code": code_clean, "name": name_clean}
    except HTTPException:
        raise
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Subject with this code already exists.")
    except Exception as e:
        logger.error(f"Error adding subject: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to add subject.")


@app.get("/slots")
def get_slots():
    """Get all unique slots."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("SELECT slot_code FROM slots ORDER BY slot_code")
            rows = cursor.fetchall()
        
        return {"slots": [row["slot_code"] for row in rows]}
    except Exception as e:
        logger.error(f"Error fetching slots: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch slots.")


@app.post("/auto-map")
def create_auto_mappings():
    """Generate all possible subject × slot combinations."""
    try:
        with get_db() as db:
            cursor = db.cursor()

            # Get all subjects and slots
            cursor.execute("SELECT code FROM subjects")
            subjects = [row["code"] for row in cursor.fetchall()]
            
            cursor.execute("SELECT slot_code FROM slots")
            slots = [row["slot_code"] for row in cursor.fetchall()]
            
            # Create all combinations
            mappings_created = 0
            for subj_code in subjects:
                for slot_code in slots:
                    try:
                        cursor.execute("""
                            INSERT OR IGNORE INTO mappings (subject_code, slot_code) VALUES (?, ?)
                        """, (subj_code, slot_code))
                        if cursor.rowcount > 0:
                            mappings_created += 1
                    except:
                        pass
            
            return {
                "status": "success",
                "subjects_count": len(subjects),
                "slots_count": len(slots),
                "mappings_created": mappings_created,
                "total_possible": len(subjects) * len(slots)
            }
    except Exception as e:
        logger.error(f"Error creating mappings: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create mappings.")


@app.get("/analyze")
def analyze_with_gemini(subject: str = Query(..., description="Subject name to analyze")):
    """Use Gemini AI to analyze questions and return insights."""
    if not subject or not subject.strip():
        raise HTTPException(status_code=400, detail="subject parameter is required")
    
    subject_clean = subject.strip()
    
    try:
        # Check if we have cached analysis
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT analysis_data, updated_at FROM analysis_results 
                WHERE subject = ? 
                ORDER BY updated_at DESC LIMIT 1
            """, (subject_clean,))
            row = cursor.fetchone()
            
            if row and row["analysis_data"]:
                # Check if cache is recent (less than 24 hours old)
                try:
                    from datetime import datetime, timedelta
                    updated = datetime.fromisoformat(row["updated_at"].replace("Z", "+00:00"))
                    if datetime.now(updated.tzinfo) - updated < timedelta(hours=24):
                        return json.loads(row["analysis_data"])
                except:
                    pass
        
        # Get paper texts
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT paper_text FROM papers 
                WHERE subject = ? 
                  AND paper_text IS NOT NULL 
                  AND paper_text != ''
                  AND LENGTH(paper_text) > 10
            """, (subject_clean,))
            rows = cursor.fetchall()
        
        if not rows:
            return {
                "subject": subject_clean,
                "most_frequent_questions": [],
                "repeated_topics": [],
                "important_units": [],
                "summary": "No papers found for analysis"
            }
        
        texts = [row["paper_text"] for row in rows]
        
        # Use Gemini for analysis
        if GEMINI_INITIALIZED:
            gemini_result = analyze_questions_with_gemini(texts, subject_clean)
        else:
            # Fallback to regex-based analysis
            gemini_result = {
                "most_frequent_questions": top_frequent_questions(texts, top_n=10),
                "repeated_topics": [],
                "important_units": [],
                "summary": "Using regex analysis (Gemini not available)"
            }
        
        result = {
            "subject": subject_clean,
            **gemini_result,
            "total_papers": len(texts)
        }
        
        # Cache the result
        try:
            with get_db() as db:
                cursor = db.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO analysis_results (subject, analysis_data, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                """, (subject_clean, json.dumps(result)))
        except:
            pass
        
        return result
        
    except Exception as e:
        logger.error(f"Analysis error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to perform analysis.")


@app.get("/analysis")
def get_analysis(subject: Optional[str] = Query(None, description="Subject name to analyze")):
    """Return top 20 most frequent questions (regex-based, faster)."""
    if not subject or not isinstance(subject, str):
        return {
            "subject": "",
            "questions": [],
            "total_papers": 0,
            "total_questions": 0,
            "message": "Please select a subject to analyze."
        }
    
    subject_clean = subject.strip()
    if not subject_clean:
        return {
            "subject": "",
            "questions": [],
            "total_papers": 0,
            "total_questions": 0,
            "message": "Please select a subject to analyze."
        }
    
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT paper_text 
                FROM papers 
                WHERE subject = ? 
                  AND paper_text IS NOT NULL 
                  AND paper_text != ''
                  AND LENGTH(paper_text) > 10
            """, (subject_clean,))
            rows = cursor.fetchall()
        
        if not rows:
            return {
                "subject": subject_clean,
                "questions": [],
                "total_papers": 0,
                "message": "No papers with extracted text found for this subject."
            }
        
        texts = [row["paper_text"] for row in rows if row["paper_text"]]
        results = top_frequent_questions(texts, top_n=20)
        
        return {
            "subject": subject_clean,
            "questions": results,
            "total_papers": len(texts),
            "total_questions": sum(q["frequency"] for q in results)
        }
        
    except Exception as e:
        logger.error(f"Error in analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to perform analysis.")


@app.get("/stats")
def get_stats():
    """Get platform statistics."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM papers")
            papers_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT subject) FROM papers")
            subjects_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM visitors")
            visitors_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM slots")
            slots_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM mappings")
            mappings_count = cursor.fetchone()[0]
        
        return {
            "papers": papers_count,
            "subjects": subjects_count,
            "visitors": visitors_count,
            "slots": slots_count,
            "mappings": mappings_count
        }
    except Exception as e:
        logger.error(f"Error fetching stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch statistics.")


@app.post("/visitors")
def track_visitor(
    ip_address: Optional[str] = Query(None),
    user_agent: Optional[str] = Query(None),
    page_path: Optional[str] = Query(None)
):
    """Track a visitor with page path."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                INSERT INTO visitors (ip_address, user_agent, page_path) VALUES (?, ?, ?)
            """, (ip_address or "unknown", user_agent or "unknown", page_path or "/"))
        
        # Get current counts
        cursor.execute("SELECT COUNT(*) FROM visitors")
        total = cursor.fetchone()[0]
        
        # Get unique visitors today
        cursor.execute("""
            SELECT COUNT(DISTINCT ip_address) FROM visitors 
            WHERE DATE(visited_at) = DATE('now')
        """)
        today_unique = cursor.fetchone()[0]
        
        return {
            "status": "tracked",
            "total_visitors": total,
            "today_unique": today_unique
        }
    except Exception as e:
        logger.error(f"Error tracking visitor: {e}", exc_info=True)
        # Don't fail the request if tracking fails
        return {"status": "error", "message": "Tracking failed but request succeeded"}


@app.get("/visitors")
def get_visitors():
    """Get visitor statistics."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM visitors")
            total = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT COUNT(DISTINCT ip_address) FROM visitors 
                WHERE DATE(visited_at) = DATE('now')
            """)
            today_unique = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT COUNT(*) FROM visitors 
                WHERE DATE(visited_at) = DATE('now')
            """)
            today_total = cursor.fetchone()[0]
        
        return {
            "total_visitors": total,
            "today_unique": today_unique,
            "today_total": today_total
        }
    except Exception as e:
        logger.error(f"Error fetching visitors: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch visitor stats.")


# ============ Analytics API Endpoints ============

def get_cache_key(endpoint: str, params: Dict[str, Any]) -> str:
    """Generate cache key for analytics endpoint."""
    import hashlib
    key_str = f"{endpoint}:{json.dumps(params, sort_keys=True)}"
    return hashlib.md5(key_str.encode()).hexdigest()


def get_cached_result(cache_key: str) -> Optional[Dict[str, Any]]:
    """Get cached analytics result if not expired."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT cache_data FROM analytics_cache 
                WHERE cache_key = ? AND expires_at > datetime('now')
            """, (cache_key,))
            row = cursor.fetchone()
            if row:
                return json.loads(row["cache_data"])
    except Exception as e:
        logger.error(f"Cache read error: {e}", exc_info=True)
    return None


def set_cached_result(cache_key: str, data: Dict[str, Any], ttl_hours: int = 24):
    """Cache analytics result."""
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO analytics_cache (cache_key, cache_data, expires_at)
                VALUES (?, ?, datetime('now', '+' || ? || ' hours'))
            """, (cache_key, json.dumps(data), ttl_hours))
    except Exception as e:
        logger.error(f"Cache write error: {e}", exc_info=True)


@app.get("/analytics/topics")
def get_topic_analytics(
    subject: Optional[str] = Query(None),
    subject_code: Optional[str] = Query(None),
    exam_type: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100)
):
    """Get most and least asked topics with frequency."""
    cache_key = get_cache_key("topics", {"subject": subject, "subject_code": subject_code, "exam_type": exam_type, "limit": limit})
    cached = get_cached_result(cache_key)
    if cached:
        return cached
    
    try:
        with get_db() as db:
            cursor = db.cursor()
            
            # Build query
            query = "SELECT topic_name, SUM(count) as total_count FROM topic_stats WHERE 1=1"
            params = []
            
            if subject:
                query += " AND subject = ?"
                params.append(subject)
            if subject_code:
                query += " AND subject_code = ?"
                params.append(subject_code)
            if exam_type:
                query += " AND exam_type = ?"
                params.append(exam_type)
            
            query += " GROUP BY topic_name ORDER BY total_count DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            most_asked = [{"topic": row["topic_name"], "frequency": row["total_count"]} for row in cursor.fetchall()]
            
            # Least asked
            query_least = query.replace("DESC", "ASC")
            cursor.execute(query_least, params)
            least_asked = [{"topic": row["topic_name"], "frequency": row["total_count"]} for row in cursor.fetchall()]
        
        result = {
            "most_asked": most_asked,
            "least_asked": least_asked,
            "total_topics": len(most_asked)
        }
        set_cached_result(cache_key, result, ttl_hours=12)
        return result
    except Exception as e:
        logger.error(f"Topic analytics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch topic analytics.")


@app.get("/analytics/subjects")
def get_subject_analytics(limit: int = Query(10, ge=1, le=50)):
    """Get subject-wise statistics."""
    cache_key = get_cache_key("subjects", {"limit": limit})
    cached = get_cached_result(cache_key)
    if cached:
        return cached
    
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT 
                    subject,
                    subject_code,
                    COUNT(*) as paper_count,
                    COUNT(DISTINCT exam_type) as exam_types,
                    COUNT(DISTINCT slot) as slots
                FROM papers
                GROUP BY subject, subject_code
                ORDER BY paper_count DESC
                LIMIT ?
            """, (limit,))
            
            subjects = []
            for row in cursor.fetchall():
                subjects.append({
                    "subject": row["subject"],
                    "subject_code": row["subject_code"],
                    "paper_count": row["paper_count"],
                    "exam_types": row["exam_types"],
                    "slots": row["slots"]
                })
        
        result = {"subjects": subjects, "total": len(subjects)}
        set_cached_result(cache_key, result)
        return result
    except Exception as e:
        logger.error(f"Subject analytics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch subject analytics.")


@app.get("/analytics/slots")
def get_slot_analytics(limit: int = Query(20, ge=1, le=100)):
    """Get slot-wise statistics."""
    cache_key = get_cache_key("slots", {"limit": limit})
    cached = get_cached_result(cache_key)
    if cached:
        return cached
    
    try:
        with get_db() as db:
            cursor = db.cursor()
            cursor.execute("""
                SELECT 
                    slot,
                    COUNT(*) as paper_count,
                    COUNT(DISTINCT subject) as subjects
                FROM papers
                WHERE slot IS NOT NULL AND slot != ''
                GROUP BY slot
                ORDER BY paper_count DESC
                LIMIT ?
            """, (limit,))
            
            slots = []
            for row in cursor.fetchall():
                slots.append({
                    "slot": row["slot"],
                    "paper_count": row["paper_count"],
                    "subjects": row["subjects"]
                })
        
        result = {"slots": slots, "total": len(slots)}
        set_cached_result(cache_key, result)
        return result
    except Exception as e:
        logger.error(f"Slot analytics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch slot analytics.")


@app.get("/analytics/trends")
def get_trends_analytics(
    subject: Optional[str] = Query(None),
    exam_type: Optional[str] = Query(None),
    days: int = Query(30, ge=7, le=365)
):
    """Get trends over time."""
    cache_key = get_cache_key("trends", {"subject": subject, "exam_type": exam_type, "days": days})
    cached = get_cached_result(cache_key)
    if cached:
        return cached
    
    try:
        with get_db() as db:
            cursor = db.cursor()
            
            query = """
                SELECT 
                    DATE(created_at) as date,
                    COUNT(*) as count
                FROM papers
                WHERE created_at >= datetime('now', '-' || ? || ' days')
            """
            params = [days]
            
            if subject:
                query += " AND subject = ?"
                params.append(subject)
            if exam_type:
                query += " AND exam_type = ?"
                params.append(exam_type)
            
            query += " GROUP BY DATE(created_at) ORDER BY date ASC"
            
            cursor.execute(query, params)
            trends = [{"date": row["date"], "count": row["count"]} for row in cursor.fetchall()]
        
        result = {"trends": trends, "period_days": days}
        set_cached_result(cache_key, result, ttl_hours=6)
        return result
    except Exception as e:
        logger.error(f"Trends analytics error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to fetch trends.")


@app.get("/analytics/predict")
def get_predictions(subject: Optional[str] = Query(None)):
    """Get AI-powered predictions for likely topics."""
    if not GEMINI_INITIALIZED:
        return {"predictions": [], "message": "Gemini API not available"}
    
    cache_key = get_cache_key("predict", {"subject": subject})
    cached = get_cached_result(cache_key)
    if cached:
        return cached
    
    try:
        with get_db() as db:
            cursor = db.cursor()
            
            query = "SELECT paper_text FROM papers WHERE paper_text IS NOT NULL AND paper_text != ''"
            params = []
            if subject:
                query += " AND subject = ?"
                params.append(subject)
            
            query += " LIMIT 10"
            cursor.execute(query, params)
            texts = [row["paper_text"] for row in cursor.fetchall()]
        
        if not texts:
            return {"predictions": [], "message": "No papers available for prediction"}
        
        # Use Gemini for predictions
        analysis = analyze_questions_with_gemini(texts, subject or "General")
        
        predictions = {
            "likely_topics": analysis.get("repeated_topics", [])[:10],
            "important_units": analysis.get("important_units", [])[:10],
            "frequent_questions": analysis.get("most_frequent_questions", [])[:5]
        }
        
        set_cached_result(cache_key, predictions, ttl_hours=12)
        return predictions
    except Exception as e:
        logger.error(f"Prediction error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate predictions.")


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."}
    )
