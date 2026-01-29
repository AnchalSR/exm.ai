from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from supabase import create_client
import os
import uuid
import shutil
import tempfile
import pdfplumber
import json
from datetime import datetime

# ----------------------------
# Supabase Config
# ----------------------------

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise Exception("❌ Supabase credentials missing in environment")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ----------------------------
# App Config
# ----------------------------

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------
# Health Check
# ----------------------------

@app.get("/health")
def health():
    try:
        supabase.table("papers").select("id").limit(1).execute()
        return {"status": "ok", "database": "connected"}
    except:
        return {"status": "error", "database": "disconnected"}


# ----------------------------
# PDF Text Extract
# ----------------------------

def extract_text(pdf_path):
    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            if page.extract_text():
                text += page.extract_text()
    return text


# ----------------------------
# Upload Paper API
# ----------------------------

@app.post("/upload")
async def upload_paper(
    file: UploadFile = File(...),
    subject: str = "",
    subject_code: str = "",
    teacher: str = "",
    slot: str = "",
    exam_type: str = "",
):

    try:

        # Save temp file
        temp_dir = tempfile.mkdtemp()
        temp_path = os.path.join(temp_dir, file.filename)

        with open(temp_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # Extract PDF text
        paper_text = extract_text(temp_path)

        # Insert into Supabase
        data = {
            "subject": subject,
            "subject_code": subject_code,
            "teacher": teacher,
            "slot": slot,
            "exam_type": exam_type,
            "file_name": file.filename,
            "paper_text": paper_text,
            "created_at": datetime.utcnow().isoformat()
        }

        res = supabase.table("papers").insert(data).execute()

        if not res.data:
            raise Exception("Supabase insert failed")

        return {
            "message": "✅ Paper uploaded successfully",
            "id": res.data[0]["id"]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ----------------------------
# Get All Papers
# ----------------------------

@app.get("/papers")
def get_papers():

    res = supabase.table("papers").select("*").order("id", desc=True).execute()

    return res.data


# ----------------------------
# Analyze Paper
# ----------------------------

@app.post("/analyze/{paper_id}")
def analyze_paper(paper_id: int):

    try:

        paper = supabase.table("papers").select("*").eq("id", paper_id).single().execute()

        if not paper.data:
            raise Exception("Paper not found")

        text = paper.data["paper_text"]

        # Simple Analysis (Demo)
        result = {
            "total_words": len(text.split()),
            "total_chars": len(text),
            "generated_at": datetime.utcnow().isoformat()
        }

        supabase.table("analysis").insert({
            "paper_id": paper_id,
            "result": result
        }).execute()

        return {
            "message": "✅ Analysis done",
            "result": result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
