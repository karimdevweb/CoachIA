# 🤖 Agent Coach AI

An intelligent local AI agent that monitors your screen in real time and provides contextual coaching — without sending your data anywhere.

---

## 📖 Overview

Agent Coach AI runs silently in the background, captures your screen at regular intervals, analyzes what you're doing, and proactively suggests tips and guidance — without you having to ask.

The agent uses a two-model pipeline:
- **Vision model** — analyzes screenshots and describes what's on screen
- **Generalist model** — takes that description and generates a short, actionable coaching tip

By default everything runs **100% locally** via Ollama. You can optionally connect external API models via the settings panel.

---

## 🧠 Architecture

```
Screenshot (every 30s)
    │
    ▼
Vision Model (Moondream local / or web)
    │  "User is editing a DAX formula in Power BI..."
    ▼
Generalist Model (Mistral local / or web)
    │  "Try using CALCULATE with a FILTER instead..."
    ▼
WebSocket → Sidebar
    │
    ▼
User sees the tip in real time
```

The user can also type messages manually in the sidebar — those are processed with higher priority than automatic screenshot messages.

---

## 🗂️ Project Structure

```
COACH_BOT/
├── start.bat                   ← double-click to launch everything
└── app/
    ├── agents/
    │   ├── prompts/            ← system prompts (coach behavior)
    │   └── coach.py            ← coaching agent (local Mistral)
    ├── api/
    │   └── server.py           ← FastAPI server + WebSocket + routing
    ├── app/
    │   └── main.py             ← single entry point
    ├── capture/
    │   ├── screenshots/        ← temp folder, cleaned on shutdown
    │   ├── screenshot.py       ← screen capture + compression
    │   └── window_detector.py  ← detects active window
    ├── memory/
    │   ├── chroma_store.py     ← vector memory (ChromaDB)
    │   └── session.py          ← conversation history management
    ├── orchestrator/
    │   ├── graph.py            ← main loop (capture → analyze → coach)
    │   └── router.py           ← routes to the right agent
    ├── sidebar/
    │   ├── ui.py               ← Tkinter chat sidebar (always on top)
    │   └── settings.py         ← settings window (API keys, models)
    ├── tools/
    │   └── vision.py           ← Moondream vision client
    ├── .env                    ← API keys and preferences (auto-generated)
    ├── requirements.txt
    └── README.md
```

---

## ⚙️ How It Works

### Screenshot pipeline
Every X seconds (default 30s, configurable), the agent:
1. Captures the screen with `Pillow`
2. Compresses it to JPEG (max 1280px wide, quality 60) to reduce size
3. Detects the active window title with `pygetwindow`
4. Sends the image to the vision model

### Two-model pipeline
- **Vision** → describes what's on screen in natural language
- **Generalist** → receives that description + window context and generates a coaching tip in max 3 sentences

### Local vs Web routing
The server checks at runtime whether API keys are configured:

| Vision key | Generalist key | Behavior |
|------------|----------------|----------|
| ❌ | ❌ | 100% local (Moondream + Mistral via Ollama) |
| ✅ | ❌ | Web vision + local Mistral |
| ❌ | ✅ | Local Moondream + web generalist |
| ✅ | ✅ | 100% web |

### Memory
Conversation history is kept in memory (last 5 exchanges). Older exchanges are automatically stored in **ChromaDB** (vector database) and retrieved when relevant context is needed.

### WebSocket
The sidebar connects to the FastAPI server via WebSocket. All coaching messages — whether triggered by screenshots or user chat — are pushed in real time to the sidebar.

### Priority queue
Messages are processed via a priority queue:
- **Priority 0** → user manual messages (processed first)
- **Priority 1** → automatic screenshot messages

---

## 🚀 Getting Started

### Requirements
- Windows 10/11
- Python 3.10+
- ~8GB RAM recommended (for local models)

### Launch
1. Extract the `COACH_BOT` folder
2. Double-click `start.bat`
3. On first run: accept the UAC prompt (needed to install Ollama)
4. Wait for models to download (first time only)
5. The sidebar appears automatically

### First run checklist
`start.bat` handles everything automatically:
- ✅ Creates Python virtual environment
- ✅ Installs all dependencies
- ✅ Installs Ollama if not present
- ✅ Downloads `moondream` and `mistral` models
- ✅ Launches the app

---

## ⚙️ Settings

Click the **⚙ Settings** button in the sidebar to configure:

- **Vision model** — API key + model for screenshot analysis
- **Generalist model** — API key + model for coaching responses
- **Web search** — Tavily API key for internet search
- **Screenshot interval** — how often the screen is captured (seconds)

Supported providers: OpenAI, Anthropic, Groq, OpenRouter, or any custom OpenAI-compatible endpoint.

> *You are responsible for any data shared with external services. We are not liable for privacy or security issues.*

---

## 🔒 Privacy

By default, **no data leaves your machine**. Screenshots, conversation history, and vector memory all stay local. External models are only used if you explicitly configure an API key in settings.

---

## 🛣️ Roadmap

- [ ] Web search via Tavily
- [ ] Multi-agent support (specialized agents per app)
- [ ] Voice output
- [ ] Windows installer (.exe)
