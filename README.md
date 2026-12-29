# DocuMind AI v2 - local-first document intelligence

Standalone replacement project, not an in-place migration. **Back up your original project and SQLite database before switching.** Uses `storage/documind_v2.db` so existing `documind.db` is not modified.

## Supported inputs
- PDF (native text, scanned pages, embedded images, Tesseract OCR and Ollama vision)
- DOCX paragraphs and tables; XLSX cell values
- TXT, MD, CSV, JSON, HTML
- PNG, JPG, WEBP (OCR + visual description)
- Public HTTPS HTML webpages (main article text approximation)

Not included: PPTX, EPUB, audio, video, handwriting-specialized models, JavaScript-rendered pages, image extraction from DOCX, vector diagram interpretation beyond page raster fallback, or fully reliable layout reconstruction. Visual captions may hallucinate. OCR may duplicate native text on mixed pages. RAG uses Ollama embeddings and cosine similarity over document chunks.

## Setup on Windows PowerShell

## One-click launch on Windows

Double-click `start-documind.bat` from the project folder. It builds the static Next.js UI, starts FastAPI on port 8000, and opens the complete application at `http://localhost:8000`.

```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd ..
ollama pull gemma3:4b
ollama pull nomic-embed-text
# Ensure Tesseract is installed and tesseract --version works
python -m uvicorn backend.app.main:app --reload --port 8000
```

Second terminal:
```powershell
cd frontend
Copy-Item .env.local.example .env.local
npm install
npm run dev
```

Open http://localhost:3000 or http://localhost:8000/docs.

Environment variables: `OLLAMA_URL`, `VISION_MODEL`, `CHAT_MODEL`. Model must support images for vision. Ollama runs natively on Windows, not Docker.

## Important limitations / safety
- Development-only: no login, rate limits, queue, malware scanning or production hardening.
- Upload limit 20 MB; page cap 1000; embedded images capped at 8 per PDF page. Large PDFs can take substantial CPU/GPU time; OCR and vision run synchronously.
- Web URLs: HTTPS only, no redirects, public DNS precheck, 2 MB HTML limit. **Not fully SSRF-safe**: DNS rebinding remains possible; do not expose URL ingestion to untrusted users or public internet without network-level egress controls / DNS pinning.
- Never expose the backend publicly as-is. Review any document before trusting generated descriptions.
- DB schema differs from previous DocuMind; no automatic migration of old `documind.db` or its PDF records.
- PDF text, OCR, and visual descriptions persist separately per page; images themselves persist only in original uploaded file.
- Search uses Ollama embeddings and cosine similarity over stored document chunks. Citations refer to the source document and page.

## API
`POST /api/documents/upload`, `POST /api/documents/web`, `GET /api/documents`, `GET /api/documents/{id}`, `GET /api/documents/{id}/pages`, `DELETE /api/documents/{id}`, `GET /api/search?q=...`, `POST /api/chat`.

## References
- https://docs.ollama.com/capabilities/vision
- https://pymupdf.readthedocs.io/en/latest/app1.html
- https://fastapi.tiangolo.com/tutorial/request-files/
