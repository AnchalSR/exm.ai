# Backend API - PYQ Platform

FastAPI backend for question paper analysis system.

## Features

- PDF upload with text extraction
- Question frequency analysis
- SQLite database storage
- RESTful API endpoints

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Database Setup

The database is automatically created on first run. If you need to reset:

```bash
python reset_db.py
```

**⚠️ WARNING:** This will delete all existing data!

### 3. Run Development Server

```bash
uvicorn main:app --reload
```

Server runs on `http://127.0.0.1:8000`

## API Endpoints

### Health Check
- `GET /` - Basic status
- `GET /health` - Detailed health check

### Papers
- `POST /upload` - Upload PDF with metadata
- `GET /papers` - List all papers

### Analysis
- `GET /analysis?subject=<name>` - Get top 20 frequent questions for subject

## Database Schema

```sql
CREATE TABLE papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    teacher TEXT NOT NULL,
    exam_type TEXT NOT NULL,
    file TEXT NOT NULL,
    paper_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Environment Variables

No environment variables required for basic operation.

## Production Deployment

See `../DEPLOYMENT.md` for Render deployment instructions.
