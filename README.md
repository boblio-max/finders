WHS | FINDERS - LOST AND FOUND

This package contains the core files for the FINDERS Lost & Found System built using FastAPI (Python), React (HTML/JS), and PostgreSQL/pgvector (SQL).

Files Included

main.py: The Python FastAPI Backend.

index.html: The single-file React/Tailwind Frontend.

schema.sql: The PostgreSQL Database Schema.

1. Prerequisites

Python 3.9+

PostgreSQL 15+ (with pgvector extension installed for AI features)

2. Backend Setup (main.py)

Dependencies: You would typically install the following libraries:

pip install fastapi uvicorn pydantic
# For full AI feature, you'd also need:
# pip install sentence-transformers


Run Server:

python main.py


(The server runs on http://localhost:8000).

3. Frontend (index.html)

For a standalone demo, simply open index.html in any web browser.

The React code communicates with the backend API running at http://localhost:8000 for searching and reporting.

4. Database Setup (schema.sql)

Run the commands in this file in your PostgreSQL tool (like pgAdmin or psql) to create the necessary tables and enable the vector extension.

Note on AI: The main.py file uses mocked data and mocked AI logic to ensure the application runs smoothly without needing to download large deep learning models like CLIP or Sentence-Transformers. The structure is ready for you to integrate the real AI features!
