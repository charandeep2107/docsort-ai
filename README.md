# DocSort AI

**Adaptive, local-first document management and intelligent organization**

DocSort AI is an Electron desktop application that indexes and organizes files from folders explicitly authorized by the user. It combines content extraction, OCR, document classification, semantic search and preference drift detection to reduce manual folder management while keeping file operations under user control.

![DocSort AI dashboard on synthetic demo data](docs/dashboard.png)

## Problem and solution

File names often provide little information about a document. Rule-only sorting is brittle, and a user's preferred folders may change over time. DocSort AI extracts content and metadata, proposes categories and destinations, lets the user review a plan, and adapts suggestions based on confirmed corrections. Automatic moves are disabled by default.

## Features

- Folder grants, manual indexing, file explorer and search.
- OCR and content extraction for PDF, Office documents, images and text.
- Classification using logistic regression, Naive Bayes, random forest, XGBoost and optional MiniLM embeddings.
- Semantic retrieval using FAISS or NumPy, with character TF-IDF fallback.
- Duplicate and near-duplicate suggestions, previewable organization plans, and activity history with verified undo.
- Persistent rules, preference learning and category-specific drift detection; opt-in monitored/scheduled workflows.
- Research Lab with controlled synthetic benchmark inputs and exportable CSV/JSON results.

![Research Lab benchmark screen](docs/lab.png)

## Technology stack

| Layer | Technologies |
| --- | --- |
| Desktop | Electron, sandboxed preload and allowlisted IPC |
| UI | React, TypeScript, Vite, Tailwind CSS, Recharts |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic, WebSockets |
| Storage | SQLite, FTS5, SQLAlchemy, Alembic |
| Intelligence | scikit-learn, NumPy, pandas, optional FAISS, Sentence Transformers, XGBoost and local Ollama |
| Parsing | Tesseract OCR, pypdf, PDFium, python-docx, python-pptx, openpyxl |

## Architecture

```mermaid
flowchart LR
  UI[React UI] --> IPC[Sandboxed Electron IPC]
  IPC --> API[Authenticated loopback FastAPI]
  API --> EX[Content extraction and OCR]
  EX --> ML[Classification and search]
  ML --> DB[(SQLite / FTS5)]
  API --> PLAN[Review and journal]
  PLAN --> FS[Authorized folders]
  PLAN --> DB
  DB --> DRIFT[Preference and drift learning]
```

See [architecture and safety](docs/architecture.md) for persistence, permissions, recovery and limitations.

## Local setup

Install Node.js 24 LTS (with npm) and Python 3.12. On Apple Silicon macOS, the original project recorded successful development and packaged-app checks. Windows scripts are provided but have not been validated.

**macOS**

```bash
git clone https://github.com/charandeep2107/docsort-ai.git
cd docsort-ai
./setup.sh
./run.sh
```

**Windows PowerShell**

```powershell
.\setup.ps1
.\run.ps1
```

Setup installs isolated Python and npm dependencies, builds the frontend, generates demo data and runs checks. Internet access is required for first-time dependency and optional model downloads. For a lighter setup on macOS, use `DOCSORT_LIGHT=1 ./setup.sh`. OCR requires a supported Tesseract installation or the optional wheel. Ollama is optional.

## First use

1. Add the synthetic `datasets/Demo` directory (or a disposable copy) through the folder picker.
2. Search for “Java internship” and inspect matching documents.
3. Enter an organization instruction, preview the proposed destination, and approve only the intended operations.
4. Review activity history and use verified undo where needed. Test automation only on copies.

## Development checks

```bash
.venv/bin/python -m pytest -q
npm test
npm run build
node tests/electron.mjs
.venv/bin/python -m research.run
```

The original project's [verification report](docs/verification.md) records tests on synthetic examples and limitations. Results are not evidence of real-world classification accuracy, production security or Windows compatibility. See [research protocol](docs/research.md).

## Repository scope and limitations

This is a source-only portfolio snapshot. It excludes local application data, original test folders, build outputs, environments and optional model weights. Demo documents are regenerated from authored synthetic examples. The local index is not encrypted; use non-sensitive, backed-up files. No external hosted demo is claimed.

See [third-party notices](resources/NOTICE.md) and [dataset provenance](datasets/README.md).
