"""
Database reset script for development/testing.
WARNING: This will DELETE all data in the database.

Usage:
    python reset_db.py

For production, use proper migrations instead.
"""

import os
import sqlite3
import sys

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(_BASE_DIR, "papers.db")
UPLOAD_DIR = os.path.join(_BASE_DIR, "uploads")

def reset_database():
    """Delete database file and recreate with schema."""
    print("⚠️  WARNING: This will delete all data in the database!")
    response = input("Type 'yes' to continue: ")
    
    if response.lower() != 'yes':
        print("Cancelled.")
        return
    
    # Delete existing database
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
        print(f"✓ Deleted {DB_FILE}")
    
    # Recreate database with schema
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            teacher TEXT NOT NULL,
            exam_type TEXT NOT NULL,
            file TEXT NOT NULL,
            paper_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE INDEX idx_subject ON papers(subject)
    """)
    
    conn.commit()
    conn.close()
    
    print(f"✓ Created new database: {DB_FILE}")
    print("✓ Schema initialized")
    print("\nDatabase reset complete!")

if __name__ == "__main__":
    try:
        reset_database()
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
