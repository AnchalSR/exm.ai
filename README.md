# PYQ Platform - AI-Powered Question Paper Analysis

Production-ready full-stack application for uploading, storing, and analyzing previous year question papers using AI.

## 🚀 Features

- **PDF Upload & Storage**: Upload question papers with metadata (subject, teacher, exam type)
- **AI Text Extraction**: Automatic text extraction from PDFs using pdfplumber
- **Question Analysis**: AI-powered frequency analysis of recurring questions
- **Dashboard**: Browse and download uploaded papers
- **Analytics**: View most/least frequent topics and questions
- **Production Ready**: Optimized for 500+ concurrent users

## 🏗️ Architecture

- **Backend**: FastAPI + SQLite + pdfplumber
- **Frontend**: React + Vite + TypeScript + TailwindCSS
- **Deployment**: Render (backend) + Netlify (frontend)

## 📋 Prerequisites

- Python 3.11+
- Node.js 18+
- Git

## 🛠️ Local Development Setup

### Backend Setup

```bash
# Navigate to backend
cd backend

# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn main:app --reload
```

Backend runs on: `http://127.0.0.1:8000`

### Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Create .env file
echo "VITE_API_URL=http://127.0.0.1:8000" > .env

# Run development server
npm run dev
```

Frontend runs on: `http://localhost:8080`

## 📁 Project Structure

```
exm.ai/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── pdf_utils.py         # PDF text extraction
│   ├── analyzer.py          # Question frequency analysis
│   ├── models.py            # SQLAlchemy models
│   ├── database.py          # Database configuration
│   ├── requirements.txt     # Python dependencies
│   ├── reset_db.py          # Database reset script
│   └── uploads/             # Uploaded files (gitignored)
├── frontend/
│   ├── src/
│   │   ├── pages/           # Page components
│   │   ├── components/       # Reusable components
│   │   └── ...
│   ├── package.json
│   └── vite.config.ts
├── render.yaml              # Render deployment config
├── .gitignore
└── DEPLOYMENT.md            # Deployment guide
```

## 🗄️ Database

### Schema

```sql
CREATE TABLE papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    teacher TEXT NOT NULL,
    exam_type TEXT NOT NULL,
    file TEXT NOT NULL,
    paper_text TEXT,              -- Extracted PDF text
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Reset Database (Development Only)

```bash
cd backend
python reset_db.py
```

**⚠️ WARNING:** This deletes all data!

## 🔌 API Endpoints

### Health
- `GET /` - Basic status
- `GET /health` - Detailed health check

### Papers
- `POST /upload` - Upload PDF with metadata
  - Body: `multipart/form-data` (subject, teacher, exam_type, file)
  - Returns: `{status, filename, text_extracted, id}`
- `GET /papers` - List all papers
  - Returns: `[{id, subject, teacher, exam_type, file, created_at}]`

### Analysis
- `GET /analysis?subject=<name>` - Get top 20 frequent questions
  - Returns: `{subject, questions: [{question, frequency}], total_papers, total_questions}`

## 🧪 Testing

### Backend

```bash
cd backend
# Test upload
curl -X POST http://127.0.0.1:8000/upload \
  -F "subject=Data Structures" \
  -F "teacher=Dr. Smith" \
  -F "exam_type=CAT1" \
  -F "file=@test.pdf"

# Test analysis
curl "http://127.0.0.1:8000/analysis?subject=Data%20Structures"
```

### Frontend

```bash
cd frontend
npm run build  # Verify production build
```

## 🚀 Production Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for detailed deployment instructions.

**Quick Summary:**
1. Backend → Render (uses `render.yaml`)
2. Frontend → Netlify (set `VITE_API_URL` env var)

## 📚 Documentation

- [SETUP.md](./SETUP.md) - Quick setup guide
- [DEPLOYMENT.md](./DEPLOYMENT.md) - Deployment instructions

## 🔒 Security Considerations

- File size limit: 10MB
- Duplicate filename prevention
- CORS configured (update `allow_origins` in production)
- Input validation on all endpoints
- SQL injection protection (parameterized queries)

## 📊 Performance

- Database indexes on `subject` column
- Efficient PDF processing (page-by-page)
- Connection pooling via context managers
- Frontend code splitting and optimization

## 🐛 Troubleshooting

### Backend Issues

**PDF extraction fails:**
- Ensure `pdfplumber` is installed: `pip install pdfplumber`
- Check file is valid PDF
- Check logs for detailed errors

**Database errors:**
- Run `python backend/reset_db.py` to reset (⚠️ deletes data)
- Check file permissions on `papers.db`

### Frontend Issues

**API calls fail:**
- Verify `VITE_API_URL` in `.env` matches backend URL
- Check CORS settings on backend
- Verify backend is running

**Build fails:**
- Run `npm install` to ensure dependencies
- Check Node.js version (18+)

## 📝 Environment Variables

### Backend
None required for basic operation.

### Frontend
- `VITE_API_URL` - Backend API URL (required for production)

## 🤝 Contributing

1. Follow existing code structure
2. Maintain error handling standards
3. Add logging for production debugging
4. Test locally before deployment

## 📄 License

MIT

---

**Built with ❤️ for students preparing for exams**
