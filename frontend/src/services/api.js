const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';
const BACKEND_HOST = API_BASE.replace(/\/api\/?$/, '');

async function handleResponse(response) {
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: `HTTP ${response.status}: ${response.statusText}` }));
    let userMsg = err.detail;
    if (response.status === 401 && !response.url.includes('/auth/login')) {
      userMsg = err.detail || 'Your session has expired. Please sign in again.';
      // Trigger session expired event if needed
      window.dispatchEvent(new CustomEvent('notewise_unauthorized'));
    } else if (response.status === 429) {
      userMsg = 'AI rate limit reached. Please wait a few moments and try again.';
    } else if (response.status === 504) {
      userMsg = 'AI service request timed out. Please try again.';
    } else if (response.status === 404) {
      userMsg = 'Requested resource or note endpoint was not found on the server.';
    } else if (response.status === 422) {
      userMsg = 'Request payload format is invalid (422 Unprocessable Entity).';
    } else if (response.status === 500) {
      userMsg = 'Something went wrong on the server. Please try again.';
    }
    throw new Error(userMsg || `API Error ${response.status}`);
  }
  return response.json();
}

async function safeFetch(url, options = {}) {
  const method = options.method || 'GET';
  const token = localStorage.getItem('notewise_token');

  const headers = {
    ...(options.headers || {})
  };

  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const fetchOptions = {
    ...options,
    headers,
    credentials: 'include'
  };

  console.log(`[NoteWise API Log] ${method} -> ${url}`);
  try {
    const response = await fetch(url, fetchOptions);
    return await handleResponse(response);
  } catch (err) {
    if (err.name === 'TypeError' || (err.message && err.message.toLowerCase().includes('fetch'))) {
      console.error(`[NoteWise Network Failure] Failed to reach backend at ${url}:`, err);
      throw new Error(`Cannot connect to NoteWise AI backend at ${BACKEND_HOST}. Please ensure FastAPI server is running.`);
    }
    throw err;
  }
}

export const api = {
  // Health API
  checkHealth: () => safeFetch(`${API_BASE}/health`),

  // Notes API
  getNotes: (subject = '', favorite_only = false) => {
    let url = `${API_BASE}/notes?favorite_only=${favorite_only}`;
    if (subject) url += `&subject=${encodeURIComponent(subject)}`;
    return safeFetch(url);
  },

  getSubjects: () => safeFetch(`${API_BASE}/notes/subjects`),

  getNoteById: (id) => safeFetch(`${API_BASE}/notes/${id}`),

  uploadNotes: (formData, options = {}) => safeFetch(`${API_BASE}/notes/upload`, {
    method: 'POST',
    body: formData,
    signal: options.signal
  }),

  updateNote: (id, data) => safeFetch(`${API_BASE}/notes/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  deleteNote: (id) => safeFetch(`${API_BASE}/notes/${id}`, { method: 'DELETE' }),

  // OCR API
  processOcrPage: (pageId, settings) => safeFetch(`${API_BASE}/ocr/process-page/${pageId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings)
  }),

  // Summary API
  getSummary: (noteId) => safeFetch(`${API_BASE}/summary/${noteId}`),
  generateSummary: (noteId) => safeFetch(`${API_BASE}/summary/generate/${noteId}`, { method: 'POST' }),
  regenerateSummary: (noteId) => safeFetch(`${API_BASE}/summary/regenerate/${noteId}`, { method: 'POST' }),

  // Ollama AI Status API
  getOllamaStatus: () => safeFetch(`${API_BASE}/ai/ollama/status`),

  // Flashcards API
  getFlashcards: (topic = '', due_only = false, note_id = '') => {
    let url = `${API_BASE}/flashcards?due_only=${due_only}`;
    if (topic) url += `&topic=${encodeURIComponent(topic)}`;
    if (note_id) url += `&note_id=${note_id}`;
    return safeFetch(url);
  },

  reviewFlashcard: (cardId, rating, timeTaken = 5) => safeFetch(`${API_BASE}/flashcards/review/${cardId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rating, time_taken_seconds: timeTaken })
  }),

  generateFlashcards: (data) => safeFetch(`${API_BASE}/flashcards/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  generateMoreFlashcards: (noteId, count = 10, difficulty = 'mixed') => safeFetch(`${API_BASE}/flashcards/generate/${noteId}?count=${count}&difficulty=${difficulty}`, {
    method: 'POST'
  }),

  editFlashcard: (cardId, updates) => safeFetch(`${API_BASE}/flashcards/${cardId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(updates)
  }),

  deleteFlashcard: (cardId) => safeFetch(`${API_BASE}/flashcards/${cardId}`, { method: 'DELETE' }),

  // Adaptive Quiz API
  generateQuiz: (noteId, count = 5, difficulty = 'medium') => safeFetch(`${API_BASE}/quiz/generate/${noteId}?count=${count}&difficulty=${difficulty}`, {
    method: 'POST'
  }),

  startQuiz: (data) => safeFetch(`${API_BASE}/quiz/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  submitQuizAnswer: (data) => safeFetch(`${API_BASE}/quiz/answer`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  completeQuiz: (sessionId) => safeFetch(`${API_BASE}/quiz/complete/${sessionId}`, { method: 'POST' }),

  // AI Tutor API
  sendTutorMessage: (data) => safeFetch(`${API_BASE}/tutor/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  getTutorHistory: (sessionId) => safeFetch(`${API_BASE}/tutor/history/${sessionId}`),

  // Voice API
  getVoicePayload: (noteId, mode = 'summary') => safeFetch(`${API_BASE}/voice/payload/${noteId}?mode=${mode}`),

  // Analytics API
  getAnalytics: () => safeFetch(`${API_BASE}/analytics`),

  // Global Search API
  search: (query) => safeFetch(`${API_BASE}/search?q=${encodeURIComponent(query)}`),

  // Export API
  exportNoteUrl: (noteId, format = 'markdown') => `${API_BASE}/export/note/${noteId}?format=${format}`,

  // Word Meaning & Vocabulary API
  explainWord: (data) => safeFetch(`${API_BASE}/vocabulary/explain`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  saveVocabulary: (data) => safeFetch(`${API_BASE}/vocabulary`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  getVocabulary: (subject = '', topic = '', q = '') => {
    let url = `${API_BASE}/vocabulary?`;
    if (subject) url += `subject=${encodeURIComponent(subject)}&`;
    if (topic) url += `topic=${encodeURIComponent(topic)}&`;
    if (q) url += `q=${encodeURIComponent(q)}&`;
    return safeFetch(url);
  },

  deleteVocabulary: (id) => safeFetch(`${API_BASE}/vocabulary/${id}`, { method: 'DELETE' }),

  getVocabularyQuiz: (subject = '') => {
    let url = `${API_BASE}/vocabulary/quiz`;
    if (subject) url += `?subject=${encodeURIComponent(subject)}`;
    return safeFetch(url);
  },

  // Topic Exploration API
  exploreTopic: (data) => safeFetch(`${API_BASE}/tutor/explore-topic`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  getWeakTopics: () => safeFetch(`${API_BASE}/tutor/weak-topics`),

  // Audio / Speech-to-Text API
  transcribeAudio: (formData) => safeFetch(`${API_BASE}/audio/transcribe`, {
    method: 'POST',
    body: formData
  }),

  createNoteFromAudio: (payload) => safeFetch(`${API_BASE}/audio/create-note`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  }),

  // Translation API
  getTranslationStatus: () => safeFetch(`${API_BASE}/translation/status`),
  getTranslationLanguages: () => safeFetch(`${API_BASE}/translate/languages`),
  translateText: (data) => safeFetch(`${API_BASE}/translate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }),

  // Processing History API
  getHistory: () => safeFetch(`${API_BASE}/history`),

  // Authentication API
  login: (email, password, remember_me = false) => safeFetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, remember_me })
  }),

  register: (payload) => safeFetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  }),

  logout: () => safeFetch(`${API_BASE}/auth/logout`, { method: 'POST' }),

  getMe: () => safeFetch(`${API_BASE}/auth/me`),

  forgotPassword: (email) => safeFetch(`${API_BASE}/auth/forgot-password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email })
  }),

  resetPassword: (payload) => safeFetch(`${API_BASE}/auth/reset-password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
};
