<div align="center">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/documind-icon.png">
  <img src="assets/documind-animated-banner.svg" alt="DocuMind AI - private local RAG pipeline" width="100%">
</picture>

# **DocuMind AI**

### *Turn documents into answers — privately, locally, and with sources.*

[![Local-first](https://img.shields.io/badge/LOCAL-FIRST-63E6C8?style=for-the-badge&labelColor=10284A)](https://ollama.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-111111?style=for-the-badge&logo=nextdotjs&logoColor=white)](https://nextjs.org)
[![Ollama](https://img.shields.io/badge/Ollama-6E9FFF?style=for-the-badge&labelColor=10284A)](https://ollama.com)

**Open the workspace:** <http://localhost:8000>

</div>

> DocuMind turns PDFs, Office files, images, text files, and public webpages into searchable knowledge. It extracts content locally, creates semantic embeddings through Ollama, and streams source-grounded answers in one chat interface.

<p align="center">
  <img src="assets/documind-icon.png" alt="DocuMind app icon" width="140">
</p>

## Why DocuMind

- **Local RAG:** Meaning-based retrieval with Ollama embeddings and SQLite-native vector search
- **Chat-first experience:** Ask questions without exposing raw extraction output
- **Live processing:** Background indexing with stage-by-stage progress
- **Document intelligence:** Native text, OCR, embedded images, and visual descriptions
- **Source citations:** Answers include the document and page used as supporting context
- **Local storage:** Documents, pages, chunks, and embeddings remain in SQLite
- **Unified deployment:** FastAPI serves both the API and the exported Next.js interface

## Safe, Private, On-Device Processing

DocuMind is designed for **on-device document processing**. Uploaded files are handled on your own computer: PDF extraction, OCR, visual understanding, embeddings, indexing, and chat context generation run locally through your FastAPI backend and Ollama.

**Your documents stay safe and on your device.** With Ollama running locally, DocuMind does not require sending your uploaded files or private chat content to an external AI service. No cloud upload is involved.

An internet connection is only needed when:

- Installing software or dependencies
- Downloading Ollama models
- Explicitly adding a public HTTPS webpage

After setup, local document chat can operate without cloud connectivity. Keep Ollama and the application running on your computer, and avoid exposing the backend to the public internet.

---

## Supported Sources

| Source | Processing |
|---|---|
| PDF | Native text, OCR, embedded images, and page raster fallback |
| DOCX | Paragraphs and tables |
| XLSX | Worksheet cells and values |
| TXT / Markdown / CSV / JSON | UTF-8 text ingestion |
| HTML / HTM | HTML text extraction |
| PNG / JPG / WEBP | Tesseract OCR and optional Ollama vision |
| Public HTTPS webpages | Main visible text without scripts or navigation |

PPTX, EPUB, audio, video, handwriting-specialized models, JavaScript-rendered webpages, DOCX image extraction, and fully reliable complex-layout reconstruction are not supported.

OCR may duplicate native text on mixed PDF pages. Vision descriptions can contain hallucinations. Treat generated answers and citations as supporting context, not guaranteed proof.

---

## Fastest Setup: One-Click Windows

### 1. Install prerequisites

Install these applications once:

1. **Python 3.14**
2. **Node.js 20 or newer**
3. **Ollama**
4. **Tesseract OCR**

Confirm the command-line tools:

```powershell
py -3.14 --version
node --version
npm --version
ollama --version
tesseract --version
```

### 2. Download the Ollama models

```powershell
ollama pull gemma3:4b
ollama pull nomic-embed-text
```

- `gemma3:4b` generates chat answers and optional image descriptions
- `nomic-embed-text` converts document chunks and questions into embeddings

### 3. Launch DocuMind

From the project folder, double-click:

```text
start-documind.bat
```

### Optional desktop launcher icon

The project includes a custom 3D-inspired document, semantic-network, and vector-database icon in `assets\documind.ico` (Windows) and `assets\documind-icon.png` / `assets\documind-icon.svg` (preview and scalable source). Running `start-documind.bat` creates or updates a desktop shortcut with this icon; the shortcut points to the launcher in the current project folder.

The launcher will:

1. Create the Python virtual environment if missing
2. Install backend and frontend dependencies if missing
3. Build the static Next.js interface
4. Pull the embedding model if Ollama is available
5. Start FastAPI
6. Open `http://localhost:8000`

No separate frontend terminal is required.

---

## Manual Setup

Use this method when you want direct control over every setup step.

### 1. Open the project

```powershell
cd C:\Users\pawan\Projects\documind-ai-complete
```

### 2. Create the backend environment

```powershell
py -3.14 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

If PowerShell blocks script activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
backend\.venv\Scripts\Activate.ps1
```

### 3. Install the models

```powershell
ollama pull gemma3:4b
ollama pull nomic-embed-text
```

### 4. Build the interface

```powershell
cd frontend
npm install
npm run build
cd ..
```

### 5. Start FastAPI

```powershell
backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

Open:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

---

## How RAG Works

<div align="center">

```text
┌──────────────┐      ┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│   1  UPLOAD  │ ───> │ 2  EXTRACT   │ ───> │ 3  EMBED     │ ───> │ 4  RETRIEVE  │
│ PDF • DOCX   │      │ Text • OCR   │      │ Ollama vectors│     │ SQLite • vec │
└──────────────┘      └──────────────┘      └──────────────┘      └──────┬───────┘
                                                                           │
                                                                           v
                                                                   ┌──────────────┐
                                                                   │ 5  ANSWER    │
                                                                   │ Chat • Cite  │
                                                                   └──────────────┘
```

</div>

1. A document or webpage enters the upload pipeline.
2. DocuMind extracts native text or OCR output and optionally describes images.
3. Text is split into overlapping chunks and converted into embeddings.
4. Chunk, document, and page metadata are indexed in SQLite.
5. A question is embedded; similar chunks are retrieved and passed to Gemma.
6. The answer streams back with the supporting document and page references.

> The raw extraction output stays behind the chat interface.

---

## First Use

1. Open `http://localhost:8000`.
2. Add a document with the **Add document** control or drag it into the upload area.
3. Wait for the processing stages to complete.
4. Ask a question in the chat composer.
5. Review the source cards attached to the answer.

To index a webpage, enter a URL such as:

```text
example.com
https://example.com/article
```

Only public HTTPS webpages are accepted.

---

## Configuration

Environment variables can be configured through PowerShell or a process environment:

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Ollama server |
| `VISION_MODEL` | `gemma3:4b` | Image description model |
| `CHAT_MODEL` | `gemma3:4b` | Chat answer model |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Semantic embedding model |

Example:

```powershell
$env:OLLAMA_URL="http://127.0.0.1:11434"
$env:CHAT_MODEL="gemma3:4b"
$env:EMBEDDING_MODEL="nomic-embed-text"
```

The chat model can be replaced with another Ollama chat model. The vision model must support image inputs.

---

## Storage and Files

| Location | Contents |
|---|---|
| `storage/documind_v2.db` | Documents, pages, chunks, JSON embeddings, and the `sqlite-vec` vector index |
| `storage/uploads` | Original uploaded files |
| `frontend/out` | Static frontend served by FastAPI |
| `backend/.venv` | Python environment |

The database is separate from older `documind.db` data. No automatic migration is performed.

For a clean restart:

1. Back up `storage/documind_v2.db`.
2. Stop the application.
3. Remove only `storage/documind_v2.db` and `storage/uploads`.
4. Restart DocuMind.

---

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/documents/upload` | Upload and index a document |
| `POST` | `/api/documents/web` | Fetch and index an HTTPS webpage |
| `GET` | `/api/documents` | List indexed documents |
| `GET` | `/api/documents/{id}` | Document metadata |
| `DELETE` | `/api/documents/{id}` | Delete a document |
| `GET` | `/api/jobs/{id}/events` | Stream indexing progress |
| `GET` | `/api/search?q=...` | Semantic retrieval |
| `POST` | `/api/chat/stream` | Stream an RAG answer |

Interactive API documentation is available at `/docs`.

---

## Troubleshooting

### Port 8000 is already in use

Stop the existing Python server:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen |
  Select-Object -ExpandProperty OwningProcess
Stop-Process -Id <PID> -Force
```

Then start DocuMind again.

### Ollama is unavailable

Confirm Ollama is running:

```powershell
ollama list
curl.exe http://127.0.0.1:11434/api/tags
```

Pull missing models:

```powershell
ollama pull gemma3:4b
ollama pull nomic-embed-text
```

### Tesseract is not recognized

Install Tesseract and verify:

```powershell
tesseract --version
```

Restart the terminal after installation so the updated `PATH` is loaded.

### Webpage returns 422

Check that the URL:

- Uses HTTPS
- Points to a public host
- Does not redirect
- Does not require authentication
- Returns HTML rather than an API or login page

### Frontend appears old

Rebuild and restart:

```powershell
cd frontend
npm run build
cd ..
backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

---

## Limits and Security

DocuMind is designed for local development, not unauthenticated public deployment.

- Upload limit: 20 MB
- PDF page limit: 1,000 pages
- Embedded PDF image limit: 8 images per page
- Webpage size limit: 2 MB
- Webpage text extraction limit: 200,000 characters
- No login or user isolation
- No malware scanning
- No production rate limiting or queue
- Web ingestion has DNS rebinding risk

Do not expose the backend directly to the internet. Use network controls and authentication if deploying beyond a trusted local environment.

---

## Technology

- **FastAPI** - API, file handling, streaming, and static UI hosting
- **Next.js** - Exported chat interface
- **SQLite + sqlite-vec** - Documents and native vector RAG index
- **SQLAlchemy** - Database models
- **Ollama** - Chat and embeddings
- **PyMuPDF** - PDF extraction
- **Tesseract** - OCR
- **Beautiful Soup** - Webpage text extraction
