# 🎙️ NovaVoice — AI Voice Assistant for Google Calendar

> Talk to your calendar. Book meetings, check availability, and manage your schedule — all with your voice, powered by **Gemini Live API**.


<img width="750" alt="NovaVoice dashboard" src="https://github.com/user-attachments/assets/26ac678e-2337-48a2-acc0-ff19a80c2d94" />


---

## ✨ What is NovaVoice?

NovaVoice is a **real-time AI voice assistant** that connects directly to your Google Calendar. Just tap the mic and speak naturally — the AI handles the rest.

No typing. No clicking through menus. Just say:
> *"Book a call with the team Thursday at 4"*

...and within seconds, it's on your Google Calendar. ✅

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 🎙️ **Voice-First Interface** | Tap the mic orb and talk naturally — powered by Gemini Live API's bidirectional WebSocket streaming |
| 📅 **Google Calendar Integration** | Book meetings, check availability, view upcoming events, and delete events — all by voice |
| ⚡ **Pre-Connected Architecture** | AI model connects instantly when you enter your API key — zero wait time when you tap the mic |
| 🔊 **Real-Time Audio** | Full-duplex audio streaming with barge-in support — interrupt the AI anytime |
| 🛠️ **Live Tool Execution** | Watch tool calls execute in real-time with visual cards showing what the AI is doing |
| 🌙 **Smart Greetings** | Time-aware greetings — Good Morning, Good Afternoon, Good Evening, or Hello Night Owl |
| 🔑 **User-Provided Keys** | Enter your own Gemini API Key and Google Calendar credentials directly from the UI — nothing hardcoded |
| 🎨 **Premium Dark UI** | Glassmorphic design with animated orb, smooth transitions, and a responsive layout |

---

## 🗺️ Architecture

```
🗣️ User (Voice/Mic)
       │
       ▼ (16kHz PCM Mono)
🖥️ Browser UI (index.html : Port 8000) ───[WebSocket WSS]───► 🤖 Gemini Live API
       │                                                            │
       ▼ (Intercepts tool call JSON)                                 ▼ (Emits toolCall)
🐍 Python API Server (api_server.py : Port 5000) ◄──────────────────┘
       │
       ▼ (Google API Call with token.json)
📅 Google Calendar
```

---

## 📦 Tech Stack

- **Frontend:** HTML, CSS, JavaScript (single-file `index.html`)
- **AI Model:** Google Gemini 3.1 Flash Live (via `BidiGenerateContent` WebSocket)
- **Backend:** Python, Flask, Flask-CORS
- **Calendar API:** Google Calendar API v3 with OAuth 2.0
- **Audio:** Web Audio API (16kHz PCM capture + 24kHz PCM playback)

---

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.8+
- A Google Cloud Project with Calendar API enabled
- A Gemini API Key from [Google AI Studio](https://aistudio.google.com/apikey)

### Step 1: Clone & Install

```bash
git clone https://github.com/swapnil-bansal-07/NovaVoice.git
cd NovaVoice
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

### Step 2: Google Calendar OAuth Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/marketplace/product/google/calendar-json.googleapis.com) → Enable **Google Calendar API**
2. Create **OAuth 2.0 Client ID** (Web Application) with:
   - **Authorized JavaScript origins:** `http://localhost:5000`
   - **Authorized redirect URIs:** `http://localhost:5000/auth/callback`
3. Add your email as a **Test User** in the OAuth consent screen

### Step 3: Run the App

**Terminal 1** — Start the Python API bridge:
```bash
python api_server.py
```

**Terminal 2** — Serve the frontend:
```bash
python -m http.server 8000
```

### Step 4: Configure & Connect

1. Open **http://localhost:8000** in Chrome
2. Click **Api Key** in the sidebar → paste your Gemini API Key → Save
3. Click **Calender Key** in the sidebar → paste your Google Client ID & Client Secret → Save
4. Authorize your Google Calendar in the popup window
5. **Tap the mic orb and start talking!** 🎤

---

## 💬 Example Voice Commands

| Say This | NovaVoice Does This |
|----------|-------------------|
| *"What's on my calendar tomorrow?"* | Checks availability and lists all events |
| *"Book a call with the team Thursday at 4"* | Creates a calendar event with the title and time |
| *"Delete the team standup meeting"* | Finds and removes the matching event |
| *"Am I free on Friday afternoon?"* | Checks for open slots and suggests available times |
| *"What's my next event?"* | Fetches and reads out your upcoming schedule |

---

## 📁 Project Structure

```
NovaVoice/
├── index.html          — Frontend UI + voice session + WebSocket logic
├── api_server.py       — Flask backend (Calendar API bridge + OAuth)
├── calendar_tool.py    — Google Calendar functions (book, delete, check)
├── auth_server.py      — Standalone OAuth authorization server
├── requirements.txt    — Python dependencies
├── .env                — Google Client ID & Secret (git-ignored)
├── token.json          — OAuth token (auto-generated, git-ignored)
└── .gitignore          — Git ignore rules
```

---

## 🔒 Security

- API keys and Calendar credentials are entered by the user at runtime — **nothing is hardcoded**
- `.env` and `token.json` are **git-ignored** and never pushed to GitHub
- OAuth tokens are stored locally on your machine only

---

## Acknowledgments

This project builds on [coder-irwin/voice_ai_agents_using-Gemini_live_api](https://github.com/coder-irwin/voice_ai_agents_using-Gemini_live_api), which provided the Gemini Live WebSocket integration, the browser audio pipeline with barge-in, and the Flask calendar bridge. I extended it during the **Google Bootcamp at IIIT Delhi** and afterwards, adding:
- Pre-connection architecture for instant mic activation
- Dynamic user-provided API keys & Calendar credentials from the UI
- OAuth flow integration directly from the frontend
- Time-aware smart greetings
- UI/UX refinements and polish

- [Google Gemini Live API](https://ai.google.dev/) — Real-time bidirectional voice streaming
- [Google Calendar API](https://developers.google.com/calendar) — Calendar event management
- [IIIT Delhi Google Bootcamp](https://www.iiitd.ac.in/) — Original project foundation

