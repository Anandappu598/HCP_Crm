# AI-First CRM - HCP Log Interaction Portal

This project is a working, non-hardcoded, LLM-driven application implementing the **"Log Interaction Screen"** for Healthcare Professional (HCP) sales representatives.

The screen contains two primary panels:
1. **Left Panel (Structured Form)**: Populated dynamically in real-time via Redux state when the rep chats with the AI Assistant. It contains autocomplete search inputs, radio emojis, tags for shared materials, and lists for distributed samples, as well as AI-suggested follow-ups.
2. **Right Panel (AI Assistant)**: A professional chat interface that parses visitor text or transcribed voice notes using a LangGraph workflow powered by Groq's LLM (`gemma2-9b-it` and `llama-3.3-70b-versatile`).

---

## 🛠️ Project Structure

```
c:\AIVOA/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py        # FastAPI routes & endpoints
│   │   ├── config.py      # Configures database & API keys
│   │   ├── database.py    # SQLAlchemy interaction schemas
│   │   └── agent.py       # LangGraph routing & 5 Agent tools
│   ├── requirements.txt   # Backend dependencies
│   ├── test_agent.py      # Local script to verify graph flow
│   └── .env               # Environment configuration file
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── InteractionForm.jsx   # Left-side form inputs
│   │   │   └── ChatAssistant.jsx     # Right-side AI Chat box
│   │   ├── store/
│   │   │   ├── index.js              # Redux store
│   │   │   └── interactionSlice.js   # Actions/Reducers mapping
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css                 # Sleek custom stylesheet
│   ├── package.json       # React & Redux Toolkit dependencies
│   ├── vite.config.js     # Dev server & proxy settings
│   └── index.html         # HTML mounting root
└── README.md              # Installation and run instructions
```

---

## ⚡ Tech Stack

- **Frontend**: React, Redux Toolkit, React-Redux, Lucide React (for premium icons). Styles are built with Vanilla CSS for full control over aesthetics.
- **Backend**: FastAPI, Python 3.13, SQLAlchemy, Pydantic.
- **AI Agent Framework**: LangGraph (for router nodes, edge flows, and tool chaining).
- **LLM Engine**: Groq API using `llama-3.1-8b-instant` for tool processing and `llama-3.3-70b-versatile` for heavier routing/reasoning. Groq Whisper (`whisper-large-v3`) is used for audio translations.
- **Database**: SQLite (`interactions.db` created dynamically).

---

## 🚀 Setup & Installation

### 1. Environment Configuration

Before running, rename or edit the `/backend/.env` file and insert your Groq API key:

```ini
GROQ_API_KEY=gsk_your_groq_api_key_here
DATABASE_URL=sqlite:///c:/AIVOA/backend/interactions.db
```

### 2. Backend Setup

1. Open a terminal, go to the `backend/` directory, and verify you have Python 3.13:
   ```bash
   cd backend
   python --version
   ```
2. Create a virtual environment and activate it:
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **macOS/Linux**:
     ```bash
     python -m venv venv
     source venv/bin/activate
     ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Verify database creation and agent setup by running the test script:
   ```bash
   python test_agent.py
   ```
5. Run the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   *The backend will start listening at `http://localhost:8000`.*

### 3. Frontend Setup

1. Open a separate terminal, navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```
3. Run the React Vite development server:
   ```bash
   npm run dev
   ```
   *The React UI will run at `http://localhost:5173/`.*

---

## 🤖 The 5 LangGraph Tools

Our `backend/app/agent.py` contains a StateGraph implementing these 5 distinct tools:

1. **`log_interaction`**: Extracts fields from natural language text and saves the record in SQLite, auto-filling the form.
2. **`edit_interaction`**: Applies diff changes (e.g., "change sentiment to Neutral") to the active database interaction.
3. **`check_compliance_guidelines`**: Audits Topics Discussed and Outcomes against FDA off-label and anti-bribery regulations.
4. **`schedule_sample_delivery_task`**: Scans user inputs for promised starter kits/drug samples and schedules warehouse delivery tasks.
5. **`recommend_scientific_literature`**: Analyzes visit topics and suggests 2-3 peer-reviewed clinical articles (JAMA, Lancet, NEJM) as pills in the form.
