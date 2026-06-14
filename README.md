# InvoiceFlow AI

**Intelligent invoice and receipt data extraction for finance teams.**

InvoiceFlow AI is a local-first document intelligence platform that turns PDF and image
invoices into validated, reviewable financial records. It combines OCR, deterministic
extraction, optional NVIDIA NIM analysis, confidence scoring, validation rules, a baseline
machine-learning classifier, human correction history, analytics, and business-friendly
exports in one portfolio-ready application.

## Business problem

Accounts payable and finance teams still retype vendor names, invoice numbers, dates, taxes,
totals, and line items into spreadsheets or accounting systems. Manual entry is slow, hard to
audit, and especially expensive when documents are inconsistent or low quality.

InvoiceFlow AI creates a practical human-in-the-loop workflow:

1. Upload a PDF, PNG, JPG, or JPEG document.
2. Prefer embedded PDF text and use preprocessed Tesseract OCR for scanned pages.
3. Classify the document as an invoice, receipt, or unknown.
4. Extract structured fields and line items with deterministic rules.
5. Optionally enrich structured fields with NVIDIA NIM.
6. Validate financial and date relationships.
7. Review confidence scores and warnings.
8. Correct uncertain values with a complete correction log.
9. Analyze or export the resulting records.

## Product capabilities

- Embedded PDF text extraction with OCR fallback for scanned pages
- Modular image OCR with OpenCV preprocessing and Tesseract
- Hybrid regex, keyword, normalization, and table heuristics
- Optional NVIDIA NIM field analysis with automatic local fallback
- TF-IDF plus logistic-regression document classifier with rule-based fallback
- Field-level evidence scores and weighted document confidence
- Arithmetic, date, required-field, duplicate, and OCR-quality validation
- Human review forms with original/corrected value history
- Searchable document registry and business analytics
- JSON, CSV, and multi-sheet Excel exports
- FastAPI REST API with automatic OpenAPI documentation
- Streamlit dashboard that communicates only through the API
- SQLite by default with PostgreSQL-compatible SQLAlchemy models
- Docker Compose demo with Tesseract included
- Deterministic synthetic training and demo data

## Architecture

```mermaid
flowchart LR
    U["Finance user"] --> UI["Streamlit dashboard"]
    UI --> API["FastAPI REST API"]
    API --> FS["Local upload service"]
    FS --> OCR["PDF text + OpenCV + Tesseract"]
    OCR --> EX["Rules + optional NVIDIA NIM"]
    EX --> ML["TF-IDF document classifier"]
    EX --> VA["Validation + confidence"]
    VA --> DB[("SQLite / PostgreSQL")]
    DB --> AN["Analytics service"]
    DB --> EP["JSON / CSV / Excel exports"]
    AN --> UI
    EP --> UI
```

The backend owns all persistence and document processing. The dashboard is an API client, so
the UI can be replaced without coupling business logic to Streamlit.

## Extracted fields

- Vendor or merchant name and address
- Invoice or receipt number
- Invoice and due dates
- Customer name and address when available
- Currency, subtotal, tax/VAT, discount, and total
- Payment method
- Line-item description, quantity, unit price, tax, and line total
- Field confidence, document confidence, workflow status, and validation warnings

## Technology stack

| Area | Technology |
| --- | --- |
| API | Python 3.11+, FastAPI, Pydantic |
| Persistence | SQLAlchemy 2.x, SQLite, PostgreSQL-ready database URL |
| OCR | Tesseract, pytesseract, OpenCV, PyMuPDF, Pillow |
| Extraction | Regex, keyword matching, date/currency/amount normalization |
| Machine learning | scikit-learn, TF-IDF, logistic regression, joblib |
| Analytics and exports | pandas, Plotly, openpyxl |
| Product UI | Streamlit |
| Quality and delivery | pytest, Ruff, Docker, Docker Compose |

## Project layout

```text
app/
  api/                 FastAPI route modules
  core/                Settings, logging, and domain exceptions
  db/                  SQLAlchemy models, sessions, and Pydantic contracts
  ml/                  Classifier training, prediction, and artifacts
  services/            OCR, extraction, validation, persistence, analytics, export
  utils/               Text, date, amount, and currency helpers
dashboard/
  app_pages/           Upload, documents, analytics, and export pages
  api_client.py        Backend client and error translation
  components.py        Reusable review and presentation components
scripts/               Synthetic data, Kaggle helper, and demo bootstrap
sample_data/           Generated invoices, receipts, and training examples
tests/                 Unit, service, API, OCR, export, and ML tests
notebooks/             Lightweight EDA and model-training examples
```

## Local installation

### 1. Create an environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

The Streamlit PDF extra is included in the runtime requirements, so uploaded PDFs can be
previewed directly in the review screen. The component is currently pinned below version
2.0 because its 2.x package manifest is incompatible with Streamlit's PDF integration.

On macOS or Linux, activate with `source .venv/bin/activate`.

### 2. Install Tesseract

Tesseract is an operating-system dependency, not a Python package.

- Windows: install the UB Mannheim Tesseract distribution, then set
  `INVOICEFLOW_TESSERACT_CMD` in `.env` if it is not on `PATH`. Install the
  project-local English and Turkish language files with:

  ```powershell
  python scripts/install_tesseract_languages.py
  ```

- Ubuntu/Debian:
  `sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-tur`
- macOS: `brew install tesseract`

Copy `.env.example` to `.env` and adjust paths when necessary.
The default `tur+eng` OCR configuration uses Tesseract page segmentation mode `6`, which
preserves invoice labels and totals more reliably on compact Turkish e-invoices.

Optional NVIDIA analysis uses `mistralai/mistral-medium-3.5-128b` through NVIDIA NIM:

```env
INVOICEFLOW_NVIDIA_API_KEY=your_rotated_key
```

Keep the key only in the ignored `.env` file. NVIDIA analysis runs when local extraction is
below the review threshold. If no key is configured or NVIDIA is unavailable, uploads
continue through the fully local extraction pipeline.

For PostgreSQL, install `requirements-postgres.txt` and set a URL such as
`postgresql+psycopg://user:password@localhost/invoiceflow`.

### 3. Generate samples and train the classifier

```powershell
python scripts/generate_synthetic_invoices.py
python -m app.ml.train_document_classifier
```

The application still works without the model artifact by using deterministic classification
rules.

## Run the product

Start the API:

```powershell
.\scripts\run_api.ps1
```

Open:

- Health endpoint: <http://localhost:8000/>
- Interactive API docs: <http://localhost:8000/docs>

In another terminal, start the dashboard:

```powershell
.\scripts\run_dashboard.ps1
```

Open <http://localhost:8501>.

The launchers always use this repository's Python 3.11 `.venv`, even when another Python,
`uvicorn`, or `streamlit` is installed globally. If local PowerShell policy blocks scripts,
use the equivalent command wrappers:

```powershell
.\scripts\run_api.cmd
.\scripts\run_dashboard.cmd
```

You can also invoke the environment directly:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
.\.venv\Scripts\python.exe -m streamlit run dashboard/streamlit_app.py
```

## Docker

Docker is the fastest complete demo because the API image includes Tesseract:

```powershell
docker compose up --build
```

The API is available on port `8000` and the dashboard on port `8501`. Named volumes preserve
the SQLite database, uploads, and generated exports.

## REST API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | Health and version |
| `POST` | `/api/upload` | Upload, OCR, extract, validate, and store |
| `GET` | `/api/documents` | Search and filter documents |
| `GET` | `/api/documents/{id}` | Retrieve one complete record |
| `PUT` | `/api/documents/{id}` | Save human corrections |
| `POST` | `/api/documents/{id}/reprocess` | Re-run OCR and optional AI analysis |
| `DELETE` | `/api/documents/{id}` | Delete a record |
| `GET` | `/api/documents/{id}/raw-text` | Retrieve OCR text |
| `GET` | `/api/analytics/summary` | Retrieve dashboard metrics |
| `GET` | `/api/export/json` | Download JSON |
| `GET` | `/api/export/csv` | Download CSV |
| `GET` | `/api/export/excel` | Download a three-sheet workbook |

Upload from a terminal:

```powershell
curl.exe -X POST "http://localhost:8000/api/upload" `
  -H "accept: application/json" `
  -F "file=@sample_data/invoices/sample_invoice.png"
```

Example response:

```json
{
  "id": 1,
  "document_type": "invoice",
  "vendor_name": "Acme Business Systems",
  "invoice_number": "INV-2025-0001",
  "currency": "USD",
  "subtotal": "1200.00",
  "tax": "240.00",
  "total": "1440.00",
  "confidence_score": 0.89,
  "status": "needs_review",
  "warnings": ["Due date is earlier than invoice date"],
  "line_items": []
}
```

List filters include `search`, `document_type`, `status`, `min_confidence`,
`max_confidence`, `date_from`, `date_to`, `offset`, and `limit`. Export endpoints accept
repeated `document_id` query parameters.

## Confidence and validation

Field confidence reflects extraction evidence: explicit labels and strong regex matches score
higher than inferred or missing values. Document confidence is a weighted aggregate that
emphasizes identity, date, and financial total fields and penalizes short OCR output.

Validation checks:

- `total ~= subtotal + tax - discount` with a `0.02` tolerance
- Positive monetary amounts
- Valid date ordering
- Required total and invoice number
- Currency detection
- OCR text quality
- Duplicate vendor and invoice-number pairs
- Configurable confidence threshold, default `0.75`

Documents remain visible when OCR output is short, but receive the `failed` status. Missing
Tesseract produces an explicit `503` response rather than fabricated extraction data.

## Model

The baseline classifier uses word and bigram TF-IDF features with balanced logistic
regression. It predicts `invoice`, `receipt`, or `unknown`; predictions below `0.55`
confidence become `unknown`. Train it with:

```powershell
python -m app.ml.train_document_classifier `
  --data sample_data/training_examples.json `
  --output app/ml/model_artifacts/document_classifier.joblib
```

Synthetic records deliberately include English and Turkish invoices and receipts with varied
vendors, identifiers, currencies, date layouts, taxes, payment methods, and totals. They make
the demo reproducible, but a production model should be evaluated on real, permissioned
documents.

## Optional Kaggle data

The normal application has no Kaggle dependency or credential requirement. To experiment:

```powershell
python -m pip install -r requirements-kaggle.txt
python scripts/download_kaggle_data.py owner/dataset-name
```

Follow the selected dataset's license and redact sensitive invoice data before training.

## Quality checks

```powershell
python -m pytest -q
python -m ruff check app dashboard scripts tests
```

Tests cover parsing, extraction, validation, confidence, classifier fallback and training,
file/OCR behavior, database workflows, correction logs, analytics, exports, and API flows.

## Screenshots

Add portfolio screenshots here after running the dashboard:

- Upload and document preview
- Extraction summary and human review form
- Document registry
- Analytics dashboard
- Export center

## Portfolio value

InvoiceFlow AI demonstrates an end-to-end applied ML product rather than an isolated notebook:
data generation, OCR, feature extraction, baseline modeling, confidence and validation,
human-in-the-loop design, API engineering, relational persistence, analytics, testing,
containerization, and business-facing product communication.

## Future improvements

- Background jobs and progress events for multi-page document batches
- Alembic migrations and production PostgreSQL deployment
- Layout-aware OCR and learned line-item table extraction
- Vendor-specific extraction templates with measurable feedback loops
- Authentication, organizations, roles, and audit retention policies
- Object storage, malware scanning, encryption, and data lifecycle controls
- Active learning from accepted corrections
- Accounting integrations such as QuickBooks, Xero, and SAP
- Precision/recall evaluation on a versioned, privacy-reviewed benchmark
