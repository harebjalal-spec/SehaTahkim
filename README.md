# SehaTahkim - Medical Malpractice Arbitration Platform

A bilingual (Arabic/English) AI-assisted medical malpractice arbitration platform designed for Saudi Arabia. Supports two workflow paths (Legal Consultation and Formal Arbitration), 6-role access control, FAISS-based RAG retrieval with citations, and full compliance with Saudi Arbitration Law and PDPL.

## Quick Start

### 1. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set environment variables (optional for development)

Create a `.env` file or export variables:

```bash
export SECRET_KEY="your-secret-key-here"
export DEBUG=True
```

For PostgreSQL (optional, defaults to SQLite):
```bash
export DATABASE_URL="postgresql://user:pass@localhost:5432/sehatakim"
export PGDATABASE=sehatakim
export PGUSER=postgres
export PGPASSWORD=yourpassword
export PGHOST=localhost
export PGPORT=5432
```

For Google OAuth (optional):
```bash
export GOOGLE_CLIENT_ID="your-google-client-id"
export GOOGLE_CLIENT_SECRET="your-google-client-secret"
```

For AI features (optional, falls back to rule-based analysis):
```bash
export OPENAI_API_KEY="your-openai-api-key"
```

### 4. Run migrations

```bash
python manage.py migrate
```

### 5. Seed data (creates default users, workflow states, transitions)

```bash
python manage.py seed_data
```

### 6. Build the legal RAG index

```bash
python manage.py build_legal_index
```

### 7. Start the server

```bash
python manage.py runserver 0.0.0.0:8000
```

Visit http://localhost:8000

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | Dev key (change in production!) |
| `DEBUG` | Enable debug mode | `True` |
| `DATABASE_URL` | PostgreSQL connection URL | SQLite if unset |
| `PGDATABASE` | PostgreSQL database name | `postgres` |
| `PGUSER` | PostgreSQL user | `postgres` |
| `PGPASSWORD` | PostgreSQL password | (empty) |
| `PGHOST` | PostgreSQL host | `localhost` |
| `PGPORT` | PostgreSQL port | `5432` |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | (empty) |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | (empty) |
| `OPENAI_API_KEY` | OpenAI API key for LLM analysis | (empty) |
| `DATA_RETENTION_DAYS` | PDPL data retention period | `2555` (7 years) |

## Default Accounts

After running `python manage.py seed_data`:

| Role | Email | Password |
|------|-------|----------|
| System Admin | sysadmin@sehatakim.local | SysAdmin@12345 |
| Admin | admin@sehatakim.local | Admin@12345 |
| Arbitrator | arbitrator@sehatakim.local | Arbitrator@12345 |
| Lawyer | lawyer@sehatakim.local | Lawyer@12345 |
| Expert | expert@sehatakim.local | Expert@12345 |
| Client | client@sehatakim.local | Client@12345 |

## Management Commands

| Command | Description |
|---------|-------------|
| `python manage.py migrate` | Apply database migrations |
| `python manage.py seed_data` | Create default users and workflow configuration |
| `python manage.py build_legal_index` | Build the FAISS RAG index |
| `python manage.py build_legal_index --clear` | Clear and rebuild the RAG index |
| `python manage.py seed_helpful_links` | Seed helpful links for the legal library |
| `python manage.py collectstatic` | Collect static files for production |

## Running Tests

```bash
python manage.py test
```

Run specific test modules:
```bash
python manage.py test ai_module.tests.test_rag
python manage.py test cases.tests.test_state_machine
python manage.py test accounts.tests.test_google_auth
```

## Production Deployment

```bash
export DEBUG=False
export SECRET_KEY="your-production-secret-key"
python manage.py collectstatic --no-input
python manage.py migrate --no-input
gunicorn --bind=0.0.0.0:8000 --workers=4 --timeout=120 sehatakim.wsgi:application
```

## Project Structure

```
sehatakim/          # Django project settings
accounts/           # User management, authentication, RBAC
cases/              # Case management, workflow engine, evidence
legal_library/      # Legal documents, helpful links, law articles
messaging/          # Case messaging, notifications
ai_module/          # AI analysis, RAG retrieval, FAISS indexing
evaluation/         # SUS surveys, performance metrics
templates/          # HTML templates
static/             # CSS, JavaScript, images
locale/             # Translation files (Arabic/English)
```

## Key Features

- Two workflow paths: Legal Consultation (8 states) and Formal Arbitration (19 states)
- 6-role access control (System Admin, Admin, Arbitrator, Lawyer, Expert, Client)
- Saudi Arbitration Law compliant with hard blocks
- FAISS-based RAG retrieval with TF-IDF vectorization and citations
- AI-assisted legal analysis with mandatory disclaimer
- Bilingual support (English/Arabic with RTL)
- Google OAuth authentication
- Document upload with OCR scanning
- PDPL-compliant data retention
- Comprehensive audit logging

## License

All rights reserved.
