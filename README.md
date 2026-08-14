# NoteWise AI ✦
> **"Transform Handwritten & Digital Notes into Structured Knowledge, Spaced Repetition, and Grounded AI Tutoring."**

NoteWise AI is an enterprise-grade, full-stack educational intelligence platform designed to digitize handwritten academic documents, fix OCR transcription noise, structure learning material into concepts and formulas, and empower students with adaptive study tools.

---

## 📑 Table of Contents
- [1. System Architecture](#1-system-architecture)
- [2. Technology Stack](#2-technology-stack)
- [3. AI Models & Execution Pipeline](#3-ai-models--execution-pipeline)
  - [AI Tutor ("Ask My Notes")](#a-ai-tutor-ask-my-notes)
  - [AI Summarizer & Structured Notes](#b-ai-summarizer--structured-notes)
  - [Adaptive OCR & Web Proofreader](#c-adaptive-ocr--web-proofreader)
  - [Spaced-Repetition Flashcards & Quiz Engine](#d-spaced-repetition-flashcards--quiz-engine)
  - [Vocabulary & Topic Explorer](#e-vocabulary--topic-explorer)
- [4. API Integrations](#4-api-integrations)
- [5. Project Directory Structure](#5-project-directory-structure)
- [6. Getting Started & Installation](#6-getting-started--installation)
- [7. Configuration & Environment Variables](#7-configuration--environment-variables)
- [8. API Reference](#8-api-reference)
- [9. Testing & Verification](#9-testing--verification)

---

## 1. System Architecture

NoteWise AI operates on a multi-tiered decoupled architecture comprising a modern single-page application (SPA), an asynchronous high-throughput REST API server, an OCR/Computer Vision pipeline, an AI orchestration layer with cascading fallbacks, and a relational persistence layer.

```mermaid
graph TD
    User([User / Browser Client]) <--> SPA[Frontend: React 19 + Vite]

    subgraph Backend_Gateway [FastAPI Backend Service]
        Router[API Gateway & Routers]
        Auth[JWT Authentication & Security]
        
        subgraph Core_Engines [Core Subsystems]
            OCREngine[Computer Vision & OCR Pipeline]
            AILayer[Centralized LLM Provider]
            QuizEngine[Adaptive Quiz & SM-2 Flashcards]
            VoiceEngine[Web Speech & Audio Processor]
        end
        
        DB[(SQLite: notewise.db)]
    end

    subgraph Cloud_AI_Services [AI Providers & Inference APIs]
        HF[Hugging Face Inference Providers<br/>Qwen 2.5 72B Instruct]
        OR[OpenRouter API<br/>Gemini 2.0 Flash / Free Tier]
        Ollama[Local Ollama Server<br/>Llama 3 Engine]
        MyMemory[MyMemory Translation API]
        Tess[Tesseract 5 & RapidOCR ONNX]
        DemoEngine[Intelligent Heuristic Fallback]
    end

    SPA <--> Router
    Router --> Auth
    Router --> OCREngine
    Router --> AILayer
    Router --> QuizEngine
    Router --> VoiceEngine
    
    OCREngine --> Tess
    OCREngine --> AILayer
    OCREngine <--> DB
    
    AILayer --> HF
    AILayer --> OR
    AILayer --> Ollama
    AILayer --> MyMemory
    AILayer --> DemoEngine
    
    QuizEngine <--> DB
    AILayer <--> DB
```

### Architectural Highlights:
1. **Frontend Client Layer**: Single-Page Application (SPA) powered by React 19 and Vite with modular tabs, dark/light theme switching, 3D flip flashcards, and celebratory confetti effects.
2. **REST API Gateway**: Built with FastAPI, validating all input/output payloads with Pydantic v2 schemas and managing DB transactions with SQLAlchemy sessions.
3. **Computer Vision & OCR Pipeline**: Multi-stage image preprocessing (CLAHE contrast enhancement, deskewing, noise filtering), dual-engine OCR (RapidOCR ONNX & Tesseract), dynamic Viterbi word segmentation, and LLM-driven post-processing.
4. **Resilient AI Routing**: Automatic cascading failover: Hugging Face $\to$ OpenRouter $\to$ Local Ollama $\to$ Intelligent Deterministic Offline Demo Engine.
5. **Persistence Layer**: Relational SQLite database (`notewise.db`) storing user accounts, uploaded/processed documents, pages, generated flashcards, quiz attempts, tutor chat sessions, vocabulary notebooks, and study analytics.

---

## 2. Technology Stack

| Layer / Domain | Technologies & Libraries | Role & Purpose |
| :--- | :--- | :--- |
| **Frontend Framework** | React 19, Vite | Fast modular UI, instant HMR, reactive state management |
| **Styling & Theming** | Vanilla CSS, CSS Variables | Dark mode (`#080B14`) & Light mode (`#F7F8FC`) design system |
| **Icons & Effects** | `lucide-react`, `canvas-confetti` | Clean iconography & gamified celebration triggers |
| **Backend API** | Python 3.10+, FastAPI, Uvicorn | Asynchronous REST API, dependency injection, routing |
| **Data Validation** | Pydantic v2, Pydantic Settings | Environment configuration and JSON contract enforcement |
| **ORM & Database** | SQLAlchemy 2.0, SQLite | ORM models, relational mapping, schema migrations |
| **Computer Vision** | OpenCV (`cv2`), Pillow (`PIL`) | Image binarization, CLAHE contrast, deskewing, crop slicing |
| **OCR Engines** | `pytesseract` (Tesseract 5), `RapidOCR` (ONNX) | Offline character extraction, bounding boxes, text recognition |
| **AI / NLP Services** | `httpx`, `urllib`, Hugging Face, OpenRouter, Ollama | LLM queries, JSON structured generation, RAG prompt pipelines |
| **Speech & Audio** | Web Speech API, Native MediaRecorder | Browser text-to-speech, lecture audio capture, voice playback |
| **Security & Auth** | JWT (`HS256`), Passlib / Bcrypt | Token authentication, password hashing, route protection |
| **Testing** | Pytest, HTTPX TestClient | Automated test suite for OCR, AI endpoints, quizzes, and auth |

---

## 3. AI Models & Execution Pipeline

NoteWise AI uses a centralized provider abstraction (`LLMAIProvider`) that routes tasks to the optimal AI model based on configuration and availability:

```
Provider Priority:
[Hugging Face Inference Providers] ──► [OpenRouter API] ──► [Local Ollama] ──► [Intelligent Offline Demo Engine]
```

### A. AI Tutor ("Ask My Notes")
- **Purpose**: Context-grounded conversational agent for studying, explaining, and clarifying notes.
- **RAG Context Scopes**:
  - `current_page`: Grounded strictly in the active scanned page text.
  - `document`: Feeds all extracted pages of the selected note.
  - `current_topic`: Aggregates all user notes matching the same subject/topic.
  - `all_notes`: Global query across the user's entire digital binder.
- **Underlying Models**: `Qwen/Qwen2.5-72B-Instruct` (Hugging Face) or `google/gemini-2.0-flash-exp:free` (OpenRouter).
- **Fallback**: Multi-sentence contextual keyword extraction engine.

### B. AI Summarizer & Structured Notes
- **Purpose**: Condenses verbose or unstructured notes into structured academic summaries.
- **Structured Schema**: Overview paragraph, key concepts with explanations, terms & definitions, mathematical/chemical formulas, important takeaways, exam points, and quick revision lists.
- **Underlying Models**: `Qwen/Qwen2.5-72B-Instruct` / Gemini 2.0 Flash with JSON schema enforcement.

### C. Adaptive OCR & Web Proofreader
- **Purpose**: Transforms raw handwritten scans into pristine digital text.
- **Stages**:
  1. **Preprocessing**: CLAHE contrast, bilateral filtering, Sauvola/Otsu thresholding, skew correction.
  2. **OCR Extraction**: RapidOCR ONNX model + Tesseract 5 engine.
  3. **Viterbi Segmentation**: Restores missing spaces (`continuousloop` $\to$ `continuous loop`) and merges split fragments (`Evaporati on` $\to$ `Evaporation`).
  4. **Web Proofreader**: LLM rectifies remaining OCR errors while strictly preserving chemical reactions (e.g. $6\text{CO}_2 + 6\text{H}_2\text{O} \to \text{C}_6\text{H}_{12}\text{O}_6 + 6\text{O}_2$) and mathematical notations.

### D. Spaced-Repetition Flashcards & Quiz Engine
- **Spaced Repetition Algorithm**: SuperMemo SM-2 algorithm calculating optimal review intervals based on user recall ratings (0–5).
- **Adaptive Quiz Engine**: Automatically adjusts question difficulty (`easy`, `medium`, `hard`) based on real-time student performance scores.
- **Execution**: Can run fully private and local via **Ollama** (`llama3`) or via Cloud APIs (**Hugging Face / OpenRouter**).

### E. Vocabulary & Topic Explorer
- **Purpose**: Extracts academic terms, provides contextual definitions, and translates words or entire sentences using the MyMemory Translation API.

---

## 4. API Integrations

| Provider | Endpoint / Base URL | Protocol | Authentication | Used For |
| :--- | :--- | :--- | :--- | :--- |
| **Hugging Face Inference Providers** | `https://router.huggingface.co/v1` | HTTP POST (OpenAI compatible) | Bearer Token (`HF_TOKEN`) | AI Summarizer, Web Proofreader, Clean Note Rectification, AI Tutor |
| **OpenRouter API** | `https://openrouter.ai/api/v1` | HTTP POST (OpenAI compatible) | Bearer Token (`OPENROUTER_API_KEY`) | Topic Detection, Quiz Generation, Flashcards, Vision OCR |
| **Local Ollama** | `http://localhost:11434/api/generate` | HTTP REST | None (Localhost) | Private offline flashcard & question generation |
| **MyMemory Translation** | `https://api.mymemory.translated.net/get` | HTTP GET | None / Public Key | Note & vocabulary multilingual translations |
| **Tesseract Engine** | CLI Executable | Local Subprocess | None | Local character recognition & bounding-box detection |

---

## 5. Project Directory Structure

```
notemadai/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI application entry point, CORS & middleware
│   │   ├── config.py                # Environment configuration & settings
│   │   ├── ai/                      # AI orchestration, providers & prompts
│   │   │   ├── base.py              # Base abstract AI provider interface
│   │   │   ├── llm_provider.py      # Centralized AI routing & fallback logic
│   │   │   ├── hf_provider.py       # Hugging Face Inference Providers integration
│   │   │   ├── openrouter_provider.py # OpenRouter API client
│   │   │   ├── ollama_provider.py   # Local Ollama client
│   │   │   ├── demo_provider.py     # Deterministic offline heuristic fallback
│   │   │   └── content_generator.py # Structured prompt generators
│   │   ├── api/                     # REST API route handlers
│   │   │   ├── notes.py             # Note creation, upload, pagination & deletion
│   │   │   ├── ocr.py               # Image upload & OCR digitization endpoints
│   │   │   ├── tutor.py             # AI Tutor chat & session history
│   │   │   ├── summary.py           # Note summarization endpoints
│   │   │   ├── flashcards.py        # Flashcard generation & SM-2 review
│   │   │   ├── quiz.py              # Adaptive quiz sessions & evaluation
│   │   │   ├── vocabulary.py        # Term explanations & word notebook
│   │   │   ├── translation.py       # Multilingual note translation
│   │   │   ├── audio.py / voice.py  # Audio note recording & voice playback
│   │   │   └── analytics.py         # Study statistics & streak tracking
│   │   ├── auth/                    # JWT authentication & password utilities
│   │   ├── database/                # SQLAlchemy models, database session & seeder
│   │   ├── ocr/                     # Image preprocessing, OCR processor & proofreader
│   │   ├── schemas/                 # Pydantic request/response schemas
│   │   └── services/                # Business logic & SRS calculations
│   ├── requirements.txt             # Python backend dependencies
│   ├── run.py                       # Server bootstrapper script
│   └── tests/                       # Comprehensive Pytest test suite
├── frontend/
│   ├── src/
│   │   ├── components/              # Reusable UI components (Sidebar, Header, StatCard, VoicePlayer, etc.)
│   │   ├── pages/                   # Page views (Dashboard, MultiPageScanner, DigitalNotes, AiTutor, Flashcards, Quiz, etc.)
│   │   ├── context/                 # Application context (ThemeContext for Dark/Light mode)
│   │   ├── services/                # API client wrapper services
│   │   └── styles/                  # Global CSS theme styles & design tokens
│   ├── package.json                 # Frontend dependencies & scripts
│   └── vite.config.js               # Vite build configuration
└── README.md                        # Master project documentation
```

---

## 6. Getting Started & Installation

### Prerequisites
- **Node.js** v18.0 or higher
- **Python** v3.10 or higher
- *(Optional)* **Tesseract OCR** installed locally (or rely on RapidOCR / OpenRouter / Demo fallback)

### Step 1: Clone Repository
```bash
git clone https://github.com/your-username/notewise-ai.git
cd notemadai
```

### Step 2: Set Up Backend
```bash
cd backend
python -m venv venv

# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
python run.py
```
- API Server runs at: `http://localhost:8000`
- Interactive Swagger API docs: `http://localhost:8000/docs`

### Step 3: Set Up Frontend
In a separate terminal window:
```bash
cd frontend
npm install
npm run dev
```
- Web Application runs at: `http://localhost:5173`

---

## 7. Configuration & Environment Variables

Create or edit `backend/.env` to configure AI providers, keys, and security settings:

```env
# Server & App Config
APP_NAME="NoteWise AI"
DEBUG=True

# Hugging Face Inference Providers (For AI Summarizer & Proofreader)
HF_TOKEN=""
HF_SUMMARY_MODEL="Qwen/Qwen2.5-72B-Instruct"
HF_SUMMARY_PROVIDER="fastest"

# OpenRouter Configuration (Optional)
OPENROUTER_API_KEY=""
OPENROUTER_MODEL="openrouter/free"
OPENROUTER_FALLBACK_MODEL="google/gemini-2.0-flash-exp:free"

# Local Ollama Configuration (Optional)
OLLAMA_BASE_URL="http://localhost:11434"
OLLAMA_FLASHCARD_MODEL="llama3"

# OCR Configuration (Optional Windows Path)
TESSERACT_PATH="C:\Program Files\Tesseract-OCR\tesseract.exe"

# Security & JWT Auth
JWT_SECRET_KEY="notewise-ai-production-secure-jwt-secret-key-2026-auth"
JWT_ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=10080
```

> **Note**: If API keys are omitted, NoteWise AI runs in **Intelligent Offline Demo Mode**, guaranteeing full functionality without external API dependencies.

---

## 8. API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register a new user account |
| `POST` | `/api/auth/login` | Login and obtain JWT access token |
| `GET` | `/api/notes/` | List all user notes with pagination & filters |
| `POST` | `/api/notes/` | Create a new digital note |
| `POST` | `/api/ocr/process` | Upload scanned note images for preprocessing & OCR extraction |
| `POST` | `/api/tutor/chat` | Send message to AI Tutor with context scope (`current_page`, `document`, `all_notes`) |
| `GET` | `/api/tutor/history/{session_id}` | Retrieve AI Tutor chat session history |
| `POST` | `/api/summary/generate` | Generate structured academic summary |
| `POST` | `/api/flashcards/generate` | Generate spaced-repetition flashcards from note text |
| `POST` | `/api/flashcards/{id}/review` | Submit SM-2 review score (0–5) to update spaced repetition intervals |
| `POST` | `/api/quiz/generate` | Generate adaptive quiz with difficulty scaling |
| `POST` | `/api/quiz/submit` | Submit quiz answers and receive instant grading & explanations |
| `POST` | `/api/vocabulary/explain` | Get in-depth term definition, etymology, and examples |
| `POST` | `/api/translation/translate` | Translate note text into target language |
| `GET` | `/api/analytics/dashboard` | Fetch user mastery scores, weak topic breakdowns, and study streak |

---

## 9. Testing & Verification

Run the comprehensive backend automated test suite with `pytest`:

```bash
cd backend
python -m pytest tests/ -v
```

To run individual component test suites:
```bash
# Test Adaptive OCR Pipeline
python -m pytest tests/test_adaptive_ocr.py -v

# Test AI Summarization (Hugging Face / OpenRouter)
python -m pytest tests/test_hf_summary.py -v

# Test Spaced Repetition & Flashcards
python -m pytest tests/test_ollama_flashcards.py -v

# Test Adaptive Quiz Difficulty Scaling
python -m pytest tests/test_adaptive_quiz_isolation.py -v

# Test Authentication & Security
python -m pytest tests/test_auth.py -v
```

---

## 📄 License & Credits
Built for **NoteWise AI** — Empowering students through computer vision, cognitive computing, and AI knowledge engineering.
