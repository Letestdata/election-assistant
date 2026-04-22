# 🏛️ CivicGuide — Election Process Assistant

An interactive, AI-powered assistant that helps citizens understand the democratic election process — from voter registration to inauguration — using **Google Gemini AI** and deployable on **Google Cloud Run**.

---

## 🎯 Chosen Vertical

**Civic Education & Democratic Participation**

CivicGuide addresses the widespread lack of understanding around how elections actually work. Many citizens are confused by concepts like primaries, the Electoral College, vote certification, and absentee voting. This tool makes the process transparent, approachable, and non-partisan.

---

## 🏗️ Architecture & Approach

### Tech Stack

| Layer | Technology | Why |
|---|---|---|
| **Backend** | Python (Flask) | Cloud Run native, simple REST API |
| **AI** | Google Gemini 1.5 Flash | Fast, accurate, cost-effective |
| **Frontend** | Vanilla HTML/CSS/JS | Zero build step, minimal size |
| **Deployment** | Google Cloud Run | Serverless, auto-scaling, pay-per-use |

### Project Structure

```
election-assistant/
├── app.py                  # Flask backend + Gemini integration
├── templates/
│   └── index.html          # Main UI (Jinja2 template)
├── static/
│   ├── style.css           # Civic-themed design
│   └── app.js              # Frontend logic
├── requirements.txt        # Python dependencies
├── Dockerfile              # Cloud Run container spec
├── .env.example            # Environment variables template
└── README.md               # This file
```

---

## ✨ Features

### 💬 AI Chat (Powered by Google Gemini)
- Conversational Q&A on any election-related topic
- Maintains conversation history for contextual follow-ups
- Structured, step-by-step explanations
- Strictly non-partisan and factual

### 📅 Interactive Election Timeline
- 7 election phases from Registration → Inauguration
- Click each phase to expand detailed steps
- Visual timeline with gold accent indicators

### 📖 Step-by-Step Guides
- Card-based guide browser for all election phases
- One-click to ask CivicGuide about any phase

### ⚡ Quick Topics
- 8 pre-built topic shortcuts for common questions
- Covers: voter registration, Election Day, Electoral College, vote counting, and more

### 🛡️ Demo Mode
- Works without an API key (pre-written responses)
- Graceful degradation with user notification

---

## 🚀 How to Run

### Option 1: Local Development

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/election-assistant.git
cd election-assistant

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set your Gemini API key
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# Run
python app.py
```

Visit `http://localhost:8080`

### Option 2: Google Cloud Run

```bash
# Authenticate
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# Build and deploy in one command
gcloud run deploy election-assistant \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=your_key_here

# Or build container manually
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/election-assistant
gcloud run deploy election-assistant \
  --image gcr.io/YOUR_PROJECT_ID/election-assistant \
  --region us-central1 \
  --allow-unauthenticated
```

### Option 3: Docker

```bash
docker build -t election-assistant .
docker run -p 8080:8080 -e GEMINI_API_KEY=your_key election-assistant
```

---

## 🔑 Getting a Gemini API Key

1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click **Create API Key**
4. Copy the key and add it to your `.env` file as `GEMINI_API_KEY`

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `GET /` | GET | Main web interface |
| `GET /api/health` | GET | Health check (Cloud Run) |
| `GET /api/timeline` | GET | Election timeline data (JSON) |
| `GET /api/topics` | GET | Quick topic suggestions (JSON) |
| `POST /api/chat` | POST | Send message to Gemini AI |

### Chat Request Format
```json
{
  "message": "How do I register to vote?",
  "history": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ]
}
```

---

## 🔒 Security

- **Non-root Docker user**: Container runs as `appuser` (UID 1000)
- **Multi-stage Docker build**: Minimal runtime image
- **Input validation**: Server-side message validation and sanitization
- **No secrets in code**: API key via environment variable only
- **Rate limiting ready**: Conversation history capped at last 10 messages
- **Error handling**: Graceful Gemini API error handling with user-friendly messages

---

## ♿ Accessibility

- Semantic HTML (`<header>`, `<main>`, `<nav>`, `<footer>`)
- Keyboard navigation support (Enter to send message)
- Sufficient color contrast ratios (WCAG AA compliant)
- Responsive design for mobile/tablet/desktop
- Screen reader friendly labels and structure

---

## 🏗️ Google Services Integration

| Service | Usage |
|---|---|
| **Google Gemini AI** | Core AI chat functionality (non-partisan election guidance) |
| **Google Cloud Run** | Serverless container deployment |
| **Google Cloud Build** | CI/CD container building (via `gcloud run deploy --source`) |

---

## 📝 Assumptions

1. **US Election Focus**: Default responses target the US election system. Users can ask about other countries explicitly.
2. **Non-partisan stance**: The assistant intentionally avoids party preferences or candidate recommendations.
3. **Static Timeline**: The 7-phase timeline is curated content (not AI-generated) for accuracy and consistency.
4. **Conversation Scope**: History is limited to the last 10 exchanges to control API costs.
5. **Demo Mode**: Without a Gemini API key, the app falls back to pre-written responses for key topics.

---

## 🧪 Testing

```bash
# Install dev dependencies
pip install -r requirements.txt

# Run the app in development mode
FLASK_ENV=development python app.py

# Test the health endpoint
curl http://localhost:8080/api/health

# Test the chat endpoint
curl -X POST http://localhost:8080/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "How do I register to vote?", "history": []}'

# Test the timeline endpoint
curl http://localhost:8080/api/timeline
```

---

## 🔧 Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | Yes (for AI) | — | Google Gemini API key |
| `PORT` | No | `8080` | Server port |
| `FLASK_ENV` | No | `production` | `development` or `production` |

---

## 📄 License

MIT License — Free to use, modify, and distribute.

---

*Built for the Google Cloud AI Challenge · Powered by Google Gemini · Deployable on Google Cloud Run*
