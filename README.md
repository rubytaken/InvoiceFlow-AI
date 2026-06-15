# InvoiceFlow AI

[![CI](https://github.com/rubytaken/InvoiceFlow-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/rubytaken/InvoiceFlow-AI/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Türkçe README](README.tr.md)

InvoiceFlow AI turns PDF and image invoices into reviewable financial records. It combines
PDF text extraction, OpenCV preprocessing, Tesseract OCR, deterministic field extraction,
optional NVIDIA NIM analysis, validation, confidence scoring, analytics, and exports in a
bilingual Streamlit dashboard.

## Highlights

- English and Turkish dashboard
- PDF, PNG, JPG, and JPEG uploads
- Embedded PDF text extraction with OCR fallback
- Turkish and English Tesseract language support
- Invoice, receipt, and unknown document classification
- Vendor, number, date, tax, total, currency, and line-item extraction
- Human review and correction history
- Validation warnings, confidence scores, and anomaly detection
- JSON, CSV, and multi-sheet Excel exports
- FastAPI backend with OpenAPI documentation
- One-command local Streamlit launch with an embedded API
- Docker Compose and Streamlit Community Cloud support

## Architecture

```mermaid
flowchart LR
    U["User"] --> UI["Streamlit dashboard"]
    UI --> API["FastAPI API"]
    API --> OCR["PDF text + OpenCV + Tesseract"]
    OCR --> EX["Rules + optional NVIDIA NIM"]
    EX --> VA["Validation + confidence"]
    VA --> DB[("SQLite / PostgreSQL")]
    DB --> UI
```

When `INVOICEFLOW_API_URL` is empty, Streamlit starts the FastAPI application inside the
same process. Docker Compose can still run the dashboard and API as separate services.

## Quick Start

### Requirements

- Python 3.11
- Tesseract OCR
- Git

### 1. Clone and install

```bash
git clone https://github.com/rubytaken/InvoiceFlow-AI.git
cd InvoiceFlow-AI
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS or Linux
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For development, install `requirements-dev.txt` instead.

### 2. Install Tesseract

**Windows**

Install the [UB Mannheim Tesseract build](https://github.com/UB-Mannheim/tesseract/wiki).
If Tesseract is not on `PATH`, set its executable in `.env`. To install project-local
English and Turkish language files:

```powershell
python scripts/install_tesseract_languages.py
```

Then uncomment `INVOICEFLOW_TESSDATA_DIR=data/tessdata` in `.env`.

**Ubuntu or Debian**

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-tur
```

**macOS**

```bash
brew install tesseract tesseract-lang
```

### 3. Configure

Configuration is optional for the local SQLite setup:

```powershell
# Windows
Copy-Item .env.example .env
```

```bash
# macOS or Linux
cp .env.example .env
```

Keep `INVOICEFLOW_API_URL` empty for the bundled API. NVIDIA analysis is optional:

```env
INVOICEFLOW_NVIDIA_API_KEY=your_key
```

Never commit `.env` or real invoice data.

### 4. Run

```bash
python -m streamlit run dashboard/streamlit_app.py
```

Open <http://localhost:8501>. The API starts automatically, normally at
<http://localhost:8000>, and its docs are available at <http://localhost:8000/docs>.

Windows shortcuts are also available:

```powershell
.\scripts\run_dashboard.ps1
```

## Docker

Docker includes Tesseract and runs the dashboard and API as separate services:

```bash
docker compose up --build
```

- Dashboard: <http://localhost:8501>
- API docs: <http://localhost:8000/docs>

Named volumes preserve the database, uploaded files, and exports.

## Streamlit Community Cloud

This repository is ready for a single-app Community Cloud deployment.

1. Fork or push this repository to GitHub.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/).
3. Create an app from `rubytaken/InvoiceFlow-AI`.
4. Select branch `main`.
5. Set the entrypoint to `dashboard/streamlit_app.py`.
6. In advanced settings, choose Python `3.11`.
7. Leave `INVOICEFLOW_API_URL` unset.
8. Deploy.

Community Cloud reads `requirements.txt` and installs the Tesseract packages from
`packages.txt`. Optional secrets can be added in the app settings:

```toml
INVOICEFLOW_NVIDIA_API_KEY = "your_key"
INVOICEFLOW_DATABASE_URL = "postgresql+psycopg://user:password@host/database"
```

The free Community Cloud filesystem is ephemeral. The application is fully usable as a
demo, but SQLite records and uploaded files can be reset when the app restarts or redeploys.
Use PostgreSQL for durable records; durable original files require object storage, which is
not bundled in this repository.

Detailed instructions: [Cloud deployment guide](docs/DEPLOYMENT.md)

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | Health and version |
| `POST` | `/api/upload` | Upload and process a document |
| `POST` | `/api/upload/batch` | Process multiple documents |
| `GET` | `/api/documents` | Search and filter documents |
| `GET` | `/api/documents/{id}` | Retrieve one document |
| `PUT` | `/api/documents/{id}` | Save corrections |
| `POST` | `/api/documents/{id}/reprocess` | Re-run processing |
| `DELETE` | `/api/documents/{id}` | Delete a document |
| `GET` | `/api/analytics/summary` | Dashboard metrics |
| `GET` | `/api/analytics/anomalies` | Anomaly list |
| `GET` | `/api/export/{format}` | JSON, CSV, or Excel export |

## Quality

```bash
python -m ruff check app dashboard scripts tests
python -m pytest -q
```

GitHub Actions runs both checks for pushes and pull requests.

## Project Structure

```text
app/                    FastAPI, OCR, extraction, validation, persistence
dashboard/              Streamlit application, pages, theme, translations
scripts/                Local launchers, sample generation, OCR language setup
sample_data/            Synthetic demo and training data
tests/                  Unit, integration, API, and dashboard tests
.github/                CI, issue templates, pull request template, Dependabot
```

## Security and Contributing

- [Contributing guide](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [MIT license](LICENSE)

Use synthetic or properly authorized documents only. Do not upload confidential financial
documents to a public demo.
