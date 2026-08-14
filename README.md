# NoteWise AI ✦
> **"Transform Handwritten & Digital Notes into Structured Knowledge, Spaced Repetition, and Grounded AI Tutoring."**

NoteWise AI is a full-stack educational intelligence web application that digitizes handwritten academic notes, cleans OCR noise, organizes study material into concepts and formulas, and provides students with adaptive spaced-repetition flashcards, interactive quizzes, an AI Tutor, and audio study tools.

---

## 📑 Table of Contents
- [1. Technology Stack](#1-technology-stack)
- [2. System Architecture & AI Pipeline](#2-system-architecture--ai-pipeline)
- [3. Project Directory Structure](#3-project-directory-structure)
- [4. Getting Started & Installation](#4-getting-started--installation)
- [5. Configuration & Environment Variables](#5-configuration--environment-variables)
- [6. Core Features & Pages](#6-core-features--pages)
- [7. API Reference](#7-api-reference)
- [8. Testing & Verification](#8-testing--verification)

---

## 1. Technology Stack

### Backend
- **Framework**: Python 3.10+, FastAPI, Uvicorn
- **Database & ORM**: SQLite (`notewise.db`), SQLAlchemy 2.0
- **Data Validation**: Pydantic v2, Pydantic Settings
- **Computer Vision & OCR**: OpenCV (`cv2`), Pillow (`PIL`), PyTesseract (Tesseract 5), RapidOCR ONNX Runtime
- **AI & NLP Providers**: OpenRouter API (`google/gemini-2.0-flash-exp:free`, `openrouter/free`), Local Ollama (`llama3`), Hugging Face Inference (`Qwen/Qwen2.5-72B-Instruct`), MyMemory Translation API, Intelligent Deterministic Demo Fallback
- **Security**: JWT (`HS256`), Passlib / Bcrypt password hashing
- **Testing**: Pytest, HTTPX TestClient

### Frontend
- **Framework**: React 19, Vite
- **Styling**: Vanilla CSS with CSS Variables (Dark `#080B14` & Light `#F7F8FC` Modes)
- **Icons & Animation**: `lucide-react`, `canvas-confetti`
- **Audio & Speech**: Web Speech API (TTS), MediaRecorder API

---

## 2. System Architecture & AI Pipeline

```mermaid
graph TD
    User([User / Browser]) <--> SPA[Frontend: React 19 + Vite]

    subgraph Backend [FastAPI Backend Service]
        Router[API Gateway & Routers]
        Auth[JWT Authentication]
        
        subgraph Subsystems [Core Modules]
            OCREngine[Computer Vision & OCR Pipeline]
            AILayer[Centralized LLM Router]
            QuizEngine[Adaptive Quiz & SM-2 Engine]
            AudioEngine[Web Speech & Audio Processor]
        end
        
        DB[(SQLite: notewise.db)]
    end

    subgraph Providers [AI & Inference Providers]
        HF[Hugging Face Providers<br/>Qwen 2.5 72B]
        OR[OpenRouter API<br/>Gemini 2.0 Flash / Free Tier]
        Ollama[Local Ollama Server<br/>Llama 3 / Mistral]
        MyMemory[MyMemory Translation]
        Tess[Tesseract 5 / RapidOCR]
        Demo[Offline Deterministic Engine]
    end

    SPA <--> Router
    Router --> Auth
    Router --> OCREngine
    Router --> AILayer
    Router --> QuizEngine
    Router --> AudioEngine
    
    OCREngine --> Tess
    OCREngine --> OR
    OCREngine <--> DB
    
    AILayer --> HF
    AILayer --> OR
    AILayer --> Ollama
    AILayer --> MyMemory
    AILayer --> Demo
    
    QuizEngine <--> DB
    AILayer <--> DB
```

### AI Provider Routing & Cascading Fallback
1. **OpenRouter API**: Used for cloud-powered summaries, topic classification, quiz generation, and Vision OCR fallback on illegible handwriting crops.
2. **Local Ollama**: Used for 100% private, offline flashcard and practice question generation via local daemon (`http://localhost:11434`).
3. **Hugging Face Inference**: Text summarization & clean note rectification.
4. **MyMemory Translation API**: Automatic sentence and vocabulary term translation.
5. **Intelligent Offline Demo Engine**: If external API keys are omitted and Ollama is not running, the application seamlessly runs in deterministic demo mode with zero downtime.

---

## 3. Project Directory Structure

```
NOTEWISEAI/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI application entry point, CORS, routers
│   │   ├── config.py                # Pydantic environment configuration
│   │   ├── ai/                      # AI orchestration, providers & prompts
│   │   │   ├── base.py              # Base abstract AI provider interface
│   │   │   ├── llm_provider.py      # AI routing & fallback logic
│   │   │   ├── openrouter_provider.py # OpenRouter API client (Text LLMs)
│   │   │   ├── openrouter_vision.py # OpenRouter Vision OCR provider
│   │   │   ├── ollama_provider.py   # Local Ollama client (Private/Offline)
│   │   │   ├── hf_provider.py       # Hugging Face Inference client
│   │   │   ├── demo_provider.py     # Deterministic offline heuristic engine
│   │   │   ├── flashcard_service.py # Flashcard generator service
│   │   │   ├── flashcard_prompts.py # Spaced-repetition card generation prompts
│   │   │   ├── flashcard_schemas.py # Flashcard Pydantic response models
│   │   │   ├── adaptive_engine.py   # Adaptive quiz difficulty scaling
│   │   │   ├── content_generator.py # Structured prompt generators
│   │   │   └── prompts.py           # Centralized prompt templates
│   │   ├── api/                     # REST API route handlers
│   │   │   ├── notes.py             # Note CRUD, uploads, pagination
│   │   │   ├── ocr.py               # OCR digitization endpoints
│   │   │   ├── tutor.py             # AI Tutor chat & context history
│   │   │   ├── summary.py           # Note summarization endpoints
│   │   │   ├── flashcards.py        # Flashcard generation & SM-2 review
│   │   │   ├── quiz.py              # Adaptive quiz sessions & evaluation
│   │   │   ├── questions.py         # Practice question generation
│   │   │   ├── vocabulary.py        # Vocabulary explanations & term notebook
│   │   │   ├── translation.py       # Multilingual note translation
│   │   │   ├── audio.py / voice.py  # Audio note recording & voice playback
│   │   │   ├── analytics.py         # Study statistics & streak tracking
│   │   │   ├── export.py            # PDF/Text note export
│   │   │   └── search.py            # Global note search
│   │   ├── auth/                    # JWT authentication & password utilities
│   │   ├── database/                # SQLAlchemy models, session & demo seeder
│   │   ├── ocr/                     # Preprocessing, OCR processor, Char verifier & Proofreader
│   │   ├── schemas/                 # Pydantic request/response models
│   │   └── services/                # Business logic & SRS calculations
│   ├── requirements.txt             # Python dependencies
│   ├── run.py                       # Server bootstrapper script
│   └── tests/                       # Pytest test suite (18 test files)
├── frontend/
│   ├── src/
│   │   ├── components/              # Reusable UI components (Sidebar, Header, StatCard, VoicePlayer, etc.)
│   │   ├── pages/                   # Application pages (Dashboard, Scanner, Notes, Flashcards, Tutor, etc.)
│   │   ├── context/                 # Application context (ThemeContext for Dark/Light mode)
│   │   ├── services/                # API client wrapper services (`api.js`)
│   │   └── styles/                  # Global CSS theme variables & design tokens
│   ├── package.json                 # Frontend dependencies & scripts
│   └── vite.config.js               # Vite build configuration
└── README.md                        # Project documentation
```

---

## 4. Getting Started & Installation

### Prerequisites
- **Node.js** (v18.0 or higher)
- **Python** (v3.10 or higher)
- *(Optional)* **Ollama** installed locally (`ollama run llama3`) for local offline AI
- *(Optional)* **Tesseract OCR** installed locally

### Step 1: Set Up Backend
```bash
cd backend
python -m venv venv

# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On Windows (CMD):
.\venv\Scripts\activate.bat
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
python run.py
```
- API Server: `http://localhost:8000`
- Swagger API Docs: `http://localhost:8000/docs`

### Step 2: Set Up Frontend
In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```
- Web Application: `http://localhost:5173`

---

## 5. Configuration & Environment Variables

Create or edit `backend/.env`:

```env
# Server & App Config
APP_NAME="NoteWise AI"
DEBUG=True

# OpenRouter Configuration (Optional - Recommended for Cloud AI & Vision Fallback)
OPENROUTER_API_KEY=""
OPENROUTER_MODEL="openrouter/free"
OPENROUTER_FALLBACK_MODEL="google/gemini-2.0-flash-exp:free"

# Local Ollama Configuration (Optional - For Private Offline Flashcards)
OLLAMA_BASE_URL="http://localhost:11434"
OLLAMA_FLASHCARD_MODEL="llama3"

# Hugging Face Inference Providers (Optional)
HF_TOKEN=""
HF_SUMMARY_MODEL="Qwen/Qwen2.5-72B-Instruct"

# OCR Configuration (Optional Windows Path for Tesseract)
TESSERACT_PATH="C:\Program Files\Tesseract-OCR\tesseract.exe"

# Security & JWT Authentication
JWT_SECRET_KEY="notewise-ai-production-secure-jwt-secret-key-2026-auth"
JWT_ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=10080
```

---

## 6. Core Features & Pages

| Page / Feature | Component | Description |
| :--- | :--- | :--- |
| **Dashboard** | `Dashboard.jsx` | Overview analytics, study streak, weak topics, and quick action tiles |
| **Multi-Page Scanner** | `MultiPageScanner.jsx` | Upload handwritten notes/PDFs, perform image binarization, deskewing & OCR extraction |
| **Digital Notes** | `DigitalNotes.jsx` | Clean digital notes with Viterbi spacing restoration and formula preservation |
| **AI Summarizer** | `SummaryWorkspace.jsx` | Structured academic summary with overview, terms, formulas, and exam takeaways |
| **AI Tutor ("Ask My Notes")** | `AiTutor.jsx` | Grounded RAG conversational study companion scoped to current page, document, or topic |
| **Flashcard Mastery** | `FlashcardsPage.jsx` | SM-2 Spaced Repetition flashcards with 3D flip, bookmarks, difficulty filtering & card editor |
| **Adaptive Quiz** | `AdaptiveQuiz.jsx` | Dynamic difficulty scaling (`easy`, `medium`, `hard`) based on real-time performance |
| **Vocabulary Notebook** | `MyVocabulary.jsx` | Academic term definitions, example usage, and multilingual translations |
| **Audio Recorder** | `AudioRecorderPage.jsx` | Record lecture audio notes with real-time waveform and transcript logs |
| **Voice Reader** | `VoiceReader.jsx` | Listen to digitized notes with Web Speech Text-To-Speech playback |
| **Study Analytics** | `Analytics.jsx` | Visual topic mastery scores, accuracy rates, and revision forecasts |
| **Scan History** | `HistoryPage.jsx` | Complete chronological audit log of processed notes and OCR jobs |

---

## 7. API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register a new user account |
| `POST` | `/api/auth/login` | Login and obtain JWT access token |
| `GET` | `/api/notes/` | List all user notes with pagination & filters |
| `POST` | `/api/notes/` | Create a new digital note |
| `POST` | `/api/ocr/process` | Upload scanned note images for preprocessing & OCR extraction |
| `GET` | `/api/ai/ollama/status` | Check local Ollama daemon connection status and model availability |
| `POST` | `/api/tutor/chat` | Send message to AI Tutor with context scope (`current_page`, `document`, `all_notes`) |
| `GET` | `/api/tutor/history/{session_id}` | Retrieve AI Tutor chat session history |
| `POST` | `/api/summary/generate` | Generate structured academic summary |
| `POST` | `/api/flashcards/generate` | Generate spaced-repetition flashcards |
| `POST` | `/api/flashcards/{id}/review` | Submit SM-2 review score (0–5) to update spaced repetition intervals |
| `POST` | `/api/quiz/generate` | Generate adaptive quiz with difficulty scaling |
| `POST` | `/api/quiz/submit` | Submit quiz answers and receive instant grading & explanations |
| `POST` | `/api/vocabulary/explain` | Get in-depth term definition, etymology, and examples |
| `POST` | `/api/translation/translate` | Translate note text into target language |
| `GET` | `/api/analytics/dashboard` | Fetch user mastery scores, weak topic breakdowns, and study streak |

---

## 8. Testing & Verification

Run the full automated test suite with `pytest`:

```bash
cd backend
python -m pytest tests/ -v
```

To run individual test suites:
```bash
# Test OpenRouter Provider & Routing
python -m pytest tests/test_openrouter_integration.py -v

# Test Local Ollama Flashcard Generation
python -m pytest tests/test_ollama_flashcards.py -v

# Test Adaptive OCR Pipeline
python -m pytest tests/test_adaptive_ocr.py -v

# Test AI Summarization
python -m pytest tests/test_hf_summary.py -v

# Test Adaptive Quiz Scaling
python -m pytest tests/test_adaptive_quiz_isolation.py -v

# Test Authentication & Security
python -m pytest tests/test_auth.py -v
```

---

## 📄 License & Credits
Built for **NoteWise AI** — Empowering students through computer vision, cognitive computing, and AI knowledge engineering.
