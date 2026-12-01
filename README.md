# OmniAI

OmniAI is an all-in-one AI assistant that runs locally on your Windows computer. It combines a Flask API and a responsive browser dashboard for chat, asking questions about PDFs, writing articles, and transcribing audio. Text generation uses a locally loaded model in LM Studio; document embeddings and speech recognition run locally on the CPU.

The project does not send prompts, documents, or recordings to a paid AI API. Internet access is needed for initial software and model downloads. After those downloads, the models can run offline.

## Features

| Feature | What it does | Local components |
| --- | --- | --- |
| AI Chatbot | Generates answers and saves conversations in SQLite. | LM Studio, shared Flask LLM service |
| Document Assistant | Uploads PDFs, extracts and chunks text, indexes chunks, retrieves relevant passages, and answers with page references. | PyPDF, LangChain text splitters, Sentence Transformers, ChromaDB, LM Studio |
| AI Article Generator | Generates structured English or German articles with a selected style, length, and audience; keeps article history in SQLite. | LM Studio, shared prompt and LLM service |
| Audio Transcription | Transcribes supported audio formats and detects or accepts a language. | faster-whisper on CPU using INT8 |

The Flask app serves both the dashboard and feature pages, so no separate frontend server is required. The backend binds to `127.0.0.1` and rejects non-loopback hosts and cross-origin API requests.

## Technology

- Python 3.10 (64-bit recommended; this project has been exercised in the existing Python 3.10 environment)
- Flask for the local web app and JSON API
- HTML, CSS, and JavaScript for the frontend
- LM Studio's OpenAI-compatible local API for all text generation
- Qwen instruct GGUF model, recommended below
- SQLite for chat, article, and document metadata/history
- PyPDF and LangChain text splitters for PDF extraction and chunking
- Sentence Transformers `sentence-transformers/all-MiniLM-L6-v2` for local CPU embeddings
- ChromaDB for persistent local vector search
- faster-whisper with CPU INT8 settings for transcription
- pytest for the test suite (development dependency only)

## Architecture

```text
Browser dashboard
       │ same-origin HTTP / JSON
       ▼
Flask app (127.0.0.1:5000)
  ├─ Chat ───────────────┐
  ├─ Document RAG ───────┼── shared LLM service ── LM Studio (127.0.0.1:1234/v1)
  ├─ Article generation ┘
  ├─ PDF extraction/chunking ─ Sentence Transformers (CPU) ─ ChromaDB
  ├─ Chat/article/document metadata ─ SQLite
  └─ Audio upload ─ faster-whisper (CPU, INT8)
```

Chat, RAG answers, and articles call the same LM Studio client. The embedding model and one Whisper model are cached for reuse. An inference gate serializes model-heavy work so text generation, embedding, and transcription do not compete simultaneously. Chroma vectors, SQLite data, uploaded PDFs, and temporary audio files are kept locally under `instance/` by default.

## Hardware and model guidance

The configured defaults target a computer with 16 GB RAM and AMD integrated graphics. GPU acceleration is not required or assumed: embeddings and Whisper use CPU, while LM Studio should be configured for CPU inference if its available runtime does not support the integrated GPU.

Recommended starting model: **Qwen2.5 3B Instruct GGUF, Q4_K_M**. The official Qwen Hugging Face repository lists the Q4_K_M file at about 2.1 GB. This is a practical small-model starting point, not a guarantee of a particular generation speed. Allow additional RAM for the inference runtime and context; use a 4,096-token context to start and close memory-heavy apps if needed. Keep several GB of disk space free beyond the model for the Python environment, embedding and Whisper model caches, and local data. The LM Studio model download guide explains quantization choices; check the model's license before redistribution or commercial use.

- [Official Qwen2.5 3B Instruct GGUF files](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF)
- [LM Studio: download a model](https://lmstudio.ai/docs/app/basics/download-model)
- [LM Studio: run a local API server](https://lmstudio.ai/docs/developer/core/server)
- [LM Studio: offline operation](https://lmstudio.ai/docs/app/offline)

## Project structure

```text
OmniAI/
├── backend/
│   ├── run.py                    # Loads .env and starts Flask on loopback
│   └── app/
│       ├── __init__.py            # App factory, shared clients, error handling
│       ├── config.py              # Environment-based settings
│       ├── routes/                # Chat, documents, articles, audio, health, frontend
│       ├── ai_services/           # LM Studio, embeddings, shared inference gate
│       ├── database/              # SQLite repository
│       ├── document_processing/   # PDF extraction and chunking
│       └── audio_processing/      # Local faster-whisper pipeline
├── frontend/
│   ├── index.html                 # Home/dashboard
│   ├── workspace.html             # Feature workspace shell
│   └── assets/                    # Shared JavaScript and CSS
├── instance/                      # Local SQLite, Chroma, uploaded/temp files and caches
├── tests/                         # pytest and local model integration tests
├── .env.example                   # Safe configuration template
├── requirements.txt               # Runtime dependencies
├── requirements-dev.txt           # Runtime dependencies plus pytest
└── README.md
```

`instance/`, `.env`, model files, and uploaded data are excluded from Git. Do not commit credentials, private documents, recordings, local databases, or downloaded model weights.

## Install on Windows

### 1. Install prerequisites

Install 64-bit Python 3.10, Git, and [Visual Studio Code](https://code.visualstudio.com/). Install [LM Studio for Windows](https://lmstudio.ai/download) separately. No Node.js, GPU-specific packages, or cloud API account is needed for this Flask-served frontend.

### 2. Get the project and create a virtual environment

If you are cloning from GitHub, replace the URL with the repository URL:

```powershell
git clone https://github.com/<your-account>/OmniAI.git
cd OmniAI
py -3.10 -m venv .venv
```

If the project is already on your computer, open its existing folder in VS Code and run the virtual environment commands from that folder; do not clone a second copy into it.

Activate the environment in PowerShell:

```powershell
& .\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, allow scripts for the current terminal only, then retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
& .\.venv\Scripts\Activate.ps1
```

Install the runtime dependencies:

```powershell
python -m pip install -r requirements.txt
```

Select the interpreter in VS Code with **Ctrl+Shift+P → Python: Select Interpreter → `.venv\Scripts\python.exe`**.

### 3. Configure `.env`

Create your local settings file from the template:

```powershell
Copy-Item .env.example .env
```

Edit `.env` in VS Code. The example uses project-relative model cache paths under `instance/`, which are suitable for a typical checkout and are ignored by Git. Change them if you want the model files on another drive. `backend/run.py` loads the root `.env` before it reads the Flask configuration.

Important settings:

| Variable | Default | Purpose |
| --- | --- | --- |
| `OMNIAI_LM_STUDIO_BASE_URL` | `http://127.0.0.1:1234/v1` | Local LM Studio API base URL |
| `OMNIAI_LM_STUDIO_MODEL` | blank | Optional model ID; blank selects the first model reported by LM Studio |
| `OMNIAI_LM_STUDIO_API_KEY` | blank | Optional LM Studio local-server key; `lm-studio` is a placeholder only if authentication is enabled |
| `OMNIAI_LM_STUDIO_TIMEOUT` | `120` | Generation request timeout in seconds |
| `OMNIAI_PORT` | `5000` | Flask port; bind remains `127.0.0.1` |
| `OMNIAI_INFERENCE_WAIT_SECONDS` | `2` | Wait before returning a busy response when another model task is running |
| `OMNIAI_EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model ID |
| `OMNIAI_EMBEDDING_MODEL_CACHE` | `instance/models/embeddings` | Sentence Transformers download/cache directory |
| `OMNIAI_EMBEDDING_CPU_THREADS` | `4` | CPU threads for embeddings |
| `OMNIAI_CHROMA_DIR` | blank (`instance/chroma`) | Persistent Chroma database directory |
| `OMNIAI_DATABASE_PATH` | blank (`instance/omniai.sqlite3`) | SQLite database file |
| `OMNIAI_DOCUMENT_STORAGE_DIR` | blank (`instance/documents`) | Uploaded PDF storage directory |
| `OMNIAI_MAX_UPLOAD_BYTES` | `26214400` (25 MiB) | PDF upload limit |
| `OMNIAI_MAX_AUDIO_UPLOAD_BYTES` | `26214400` (25 MiB) | Audio upload limit |
| `OMNIAI_MAX_PDF_PAGES` | `500` | Maximum PDF page count |
| `OMNIAI_MAX_PDF_EXTRACTED_CHARS` | `1000000` | Maximum extracted PDF characters |
| `OMNIAI_PDF_CHUNK_SIZE` / `OMNIAI_PDF_CHUNK_OVERLAP` | `1000` / `150` | PDF chunking parameters |
| `OMNIAI_RAG_TOP_K` / `OMNIAI_RAG_MAX_DISTANCE` | `5` / `0.9` | RAG result count and relevance cutoff |
| `OMNIAI_WHISPER_MODEL_SIZE` | `tiny` | faster-whisper model (`tiny`, `base`, or `small`) |
| `OMNIAI_WHISPER_CACHE_DIR` | `instance/models/whisper` | Whisper model download/cache directory |
| `OMNIAI_WHISPER_CPU_THREADS` | `4` | CPU threads for Whisper |
| `OMNIAI_WHISPER_CHUNK_SECONDS` | `300` | Audio processing chunk duration |
| `OMNIAI_MAX_AUDIO_DURATION_SECONDS` | `14400` | Maximum audio duration (four hours) |
| `OMNIAI_AUDIO_TEMP_DIR` | blank (`instance/audio-tmp`) | Temporary audio upload directory |
| `OMNIAI_MAX_CHAT_CHARS` / `OMNIAI_MAX_DOCUMENT_CHARS` | `12000` / `30000` | Input text limits |

Blank path values use the app's local defaults. Keep the LM Studio URL on loopback; the Flask app intentionally does not bind to the LAN.

## Set up LM Studio and Qwen

1. Open LM Studio and go to **Discover**.
2. Search for `Qwen/Qwen2.5-3B-Instruct-GGUF`.
3. Choose the **Q4_K_M** quantization and download it. The model weights are about 2.1 GB; LM Studio may also download its inference runtime.
4. Open the **Chat** or **Developer** tab, select the downloaded Qwen model, and load it.
5. In model load settings, begin with a **4,096-token context**, **CPU inference**, and **0 GPU offload** if GPU acceleration is unavailable or unstable. Integrated AMD graphics are not assumed to be supported as a compute accelerator.
6. Open **Developer** and start the local server on port `1234`. Keep the server on localhost/loopback.
7. Check the models endpoint in PowerShell:

```powershell
Invoke-RestMethod http://127.0.0.1:1234/v1/models
```

You should see a JSON response with the loaded model ID. If `OMNIAI_LM_STUDIO_MODEL` is blank, OmniAI automatically uses the first ID returned. Otherwise, copy the exact ID into `.env`.

To send a basic test prompt directly to LM Studio:

```powershell
$body = @{
  model = "<model-id-from-v1-models>"
  messages = @(@{ role = "user"; content = "What is 2 + 2?" })
  stream = $false
} | ConvertTo-Json -Depth 5
Invoke-RestMethod -Uri http://127.0.0.1:1234/v1/chat/completions -Method Post -ContentType "application/json" -Body $body
```

Model discovery and initial downloads need an internet connection. Once downloaded, LM Studio can serve the model locally without sending prompts to an external provider.

## Sentence Transformers and document indexing

The Document Assistant uses `sentence-transformers/all-MiniLM-L6-v2` on CPU to encode PDF chunks and search queries. It does not use a remote embedding API. On the first PDF upload, the app downloads the embedding model into `OMNIAI_EMBEDDING_MODEL_CACHE`; it reuses that local cache for later documents. Allow internet access for this one-time download, then the embedding model can run offline. ChromaDB stores vectors under `OMNIAI_CHROMA_DIR` (default `instance/chroma`). SQLite stores extracted page text, chunk metadata, and document records.

Scanned/image-only PDFs need OCR; OCR is not currently included. The assistant cites document names and page numbers for retrieved text and abstains when it cannot find relevant passages.

## Run OmniAI locally

Open a PowerShell terminal in the project root, activate `.venv` if it is not already active, and start Flask:

```powershell
& .\.venv\Scripts\Activate.ps1
python -m backend.run
```

Open **http://127.0.0.1:5000**. Start LM Studio and load a model before using chat, document answers, or article generation. Audio transcription is independent of LM Studio. The first transcription downloads the configured faster-whisper model if it is not cached.

Pages:

- `/` — OmniAI home and dashboard
- `/chat` — AI Chatbot
- `/documents` — Document Assistant
- `/articles` — AI Article Generator
- `/audio` — Audio Transcription
- `/api/health` — local backend health check

The app's data and models are local, but those directories can grow as documents and models are added. Back up `instance/` if you want to preserve conversations, articles, uploaded PDFs, and Chroma data. Do not share that directory publicly.

## Run tests

The default test suite uses a fake text-generation client, a deterministic fake embedding encoder, temporary SQLite, and a real temporary Chroma collection. It does not load Whisper or download model weights. Install the development dependency and run:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

To verify the cached Sentence Transformers weights without permitting network access:

```powershell
$env:OMNIAI_RUN_LOCAL_MODEL_TESTS = '1'
$env:HF_HUB_OFFLINE = '1'
python -m pytest -q -m local_model
Remove-Item Env:OMNIAI_RUN_LOCAL_MODEL_TESTS, Env:HF_HUB_OFFLINE
```

See [tests/README.md](tests/README.md) for details.

## Troubleshooting

### OmniAI says it cannot reach LM Studio

- Open LM Studio, load a model, and start the Developer server.
- Confirm the server is listening on port `1234` and that `.env` has `OMNIAI_LM_STUDIO_BASE_URL=http://127.0.0.1:1234/v1`.
- Run `Invoke-RestMethod http://127.0.0.1:1234/v1/models`. If this fails, fix the LM Studio server before starting OmniAI.
- Restart OmniAI after changing `.env`; configuration is read when the Flask process starts.
- Do not use the LM Studio desktop chat as proof that the API server is running; start the Developer server separately.

### LM Studio reports no model or generation fails

- Check the model is loaded, not just downloaded.
- Keep `OMNIAI_LM_STUDIO_MODEL` blank for automatic discovery, or set it to the exact model ID shown by `/v1/models`.
- If memory is tight, close other model apps, use Q4_K_M or a smaller quantization, reduce context to 4,096, and use CPU inference with no GPU offload.
- OmniAI serializes model-heavy work. If it returns an `inference_busy` response, wait briefly and retry.

### Sentence Transformers cannot load or download

- The first document indexing requires internet access to download the embedding model. Retry the upload after network access is available.
- Check the directory in `OMNIAI_EMBEDDING_MODEL_CACHE` exists and has several hundred MB available; use a writable local folder.
- Do not delete the cache while OmniAI is running. Restart the app after changing its cache path.
- If an offline test is requested, ensure the model was downloaded beforehand.

### Windows dependency or installation errors

- Confirm 64-bit Python 3.10 is selected: `python --version` and `python -c "import struct; print(struct.calcsize('P') * 8)"` should show the expected version and `64`.
- Confirm the project interpreter is active: `python -c "import sys; print(sys.executable)"` should point into `.venv`.
- Install using `python -m pip install -r requirements.txt` from that activated environment. Avoid installing packages into a different global Python.
- If faster-whisper or PyAV fails to install, upgrade pip in the active environment with `python -m pip install --upgrade pip`, then retry. The project pins PyAV below 19 because newer PyAV releases removed an argument used by the specified faster-whisper range.
- Sentence Transformers and ChromaDB install large dependencies. Allow several GB of free storage for the virtual environment and model caches; do not install CUDA or AMD-specific packages for this CPU configuration.
- If model caches fail with a missing-drive error, replace the cache paths in `.env` with writable folders on a drive that exists.

## API overview

- `POST /api/chat` — chat completion and conversation persistence
- `GET /api/chat/conversations` and `/api/chat/conversations/<id>` — list/open saved chats
- `DELETE /api/chat/conversations/<id>` — delete a chat
- `POST /api/documents/upload` — upload, extract, chunk, embed, and store a PDF
- `GET /api/documents` and `/api/documents/<id>` — list/open saved documents
- `POST /api/documents/search` — retrieve relevant chunks
- `POST /api/documents/ask` — answer from retrieved document context
- `DELETE /api/documents/<id>` — remove a document and its vectors
- `POST /api/articles/generate` — generate and save an English or German article
- `GET /api/articles`, `/api/articles/<id>`, `DELETE /api/articles/<id>` — article history
- `POST /api/audio/transcribe` — transcribe an uploaded recording

All API and data services are intended for local use. The Flask development server is not a production deployment server and should not be exposed to a network.
