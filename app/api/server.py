# ============================================================
# API Server
# FastAPI server — bridge between backend and sidebar
# ============================================================

import threading
import queue
import os
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from dotenv import load_dotenv
from orchestrator.graph import run_loop
from agents.coach import ask_coach
from memory.session import conversation_history

load_dotenv()

app = FastAPI()

PROMPT_PATH = os.path.join(os.path.dirname(__file__), "..", "agents", "prompts", "coach_prompt.txt")

def load_system_prompt():
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()

    

# Active WebSocket connections
active_connections: list[WebSocket] = []

# Priority queue — lower number = higher priority
message_queue = queue.PriorityQueue()

# Session
session_running = False
session_thread  = None
worker_thread   = None
stop_event = threading.Event()


class UserMessage(BaseModel):
    message: str

class CoachRequest(BaseModel):
    screen_analysis: str
    window_title: str
# ============================================================
# Config — reads .env at runtime
# ============================================================

def get_config():
    load_dotenv(override=True)
    return {
        "vision_key":      os.getenv("VISION_API_KEY", ""),
        "vision_model":    os.getenv("VISION_MODEL", ""),
        "vision_url":      os.getenv("VISION_BASE_URL", ""),
        "vision_provider": os.getenv("VISION_PROVIDER", ""),
        "gen_key":         os.getenv("GENERALIST_API_KEY", ""),
        "gen_model":       os.getenv("GENERALIST_MODEL", "mistral"),
        "gen_url":         os.getenv("GENERALIST_BASE_URL", ""),
        "gen_provider":    os.getenv("GENERALIST_PROVIDER", ""),
        "interval":        int(os.getenv("SCREENSHOT_INTERVAL", "30")),
    }


# ============================================================
# Web model caller
# ============================================================

def call_web_model(base_url, api_key, model, messages, provider=""):
    """Calls any OpenAI-compatible web model or Anthropic"""
    import requests as req

    is_anthropic = "anthropic" in base_url.lower() or provider.lower() == "anthropic"
    
    # Filter system messages for models that don't support them
    if not is_anthropic:
        messages = [m for m in messages if m["role"] != "system"]

    if is_anthropic:
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        # Strip system messages into system param
        system_msgs = [m["content"] for m in messages if m["role"] == "system"]
        user_msgs   = [m for m in messages if m["role"] != "system"]
        payload = {
            "model": model,
            "max_tokens": 1024,
            "system": "\n".join(system_msgs) if system_msgs else "You are a helpful assistant.",
            "messages": user_msgs
        }
        endpoint = base_url.rstrip("/") + "/messages"
        r = req.post(endpoint, json=payload, headers=headers, timeout=30)
        r.raise_for_status()
        return r.json()["content"][0]["text"]

    else:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model,
            "max_tokens": 1024,
            "messages": messages
        }
        endpoint = base_url.rstrip("/") + "/chat/completions"
        r = req.post(endpoint, json=payload, headers=headers, timeout=30)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


# ============================================================
# Vision — local or web
# ============================================================

def run_vision(image_buffer):
    """Analyzes screenshot — local Moondream or web model"""
    cfg = get_config()

    if cfg["vision_key"] and cfg["vision_model"] and cfg["vision_url"]:
        # Web vision model
        import base64
        img_b64 = base64.b64encode(image_buffer.getvalue()).decode("utf-8")

        messages = [{
            "role": "user",
            "content": [
                {"type": "image_url",
                 "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                {"type": "text",
                 "text": "Describe precisely what you see on this screen. Focus on the application, any visible errors, and what the user is currently doing."}
            ]
        }]
        return call_web_model(
            cfg["vision_url"], cfg["vision_key"],
            cfg["vision_model"], messages, cfg["vision_provider"]
        )
    else:
        # Local Moondream
        from tools.vision import analyze_screen
        return analyze_screen(image_buffer)


# ============================================================
# Coach — local or web
# ============================================================

def run_coach(screen_analysis, window_title, user_message=None):
    """Generates coaching response — local Mistral or web model"""
    cfg = get_config()

    if cfg["gen_key"] and cfg["gen_model"] and cfg["gen_url"]:
        # Web generalist model
        from memory.chroma_store import retrieve_from_memory
        from memory.session import conversation_history, trim_history

        context = f"""
                ACTIVE WINDOW
                {window_title}

                SCREEN ANALYSIS
                {screen_analysis}

                TASK
                Provide ONE proactive coaching insight.

                RULES
                - Be concise
                - Max 3 sentences
                - Avoid repeating prior advice
                - Prioritize bugs, blockers, mistakes, inefficiencies
                - Do not narrate the screen
                - Give practical advice immediately
                - If nothing notable, give one useful next-step suggestion
                - Never ask questions back. Never offer further help. Just give the tip and stop.
                """

        if not conversation_history:
            conversation_history.append({
                "role": "system",
                "content": load_system_prompt()
            })

        past = retrieve_from_memory(context)
        if past:
            conversation_history.append({
                "role": "system",
                "content": "Relevant past context:\n" + "\n".join(past)
            })

        conversation_history.append({
            "role": "user",
            "content": context if not user_message else f"{context}\n\nUser question: {user_message}"
        })

        trimmed = trim_history(conversation_history)
        try:
            response = call_web_model(
                cfg["gen_url"], cfg["gen_key"],
                cfg["gen_model"], trimmed, cfg["gen_provider"]
            )
        except Exception as e:
            print(f"[Coach] Web model failed: {e}")
            response = ask_coach(screen_analysis, window_title, user_message)
            response = f"⚠️ Web model unavailable, using local model.\n\n{response}"

        conversation_history.append({"role": "assistant", "content": response})
        conversation_history[:] = trim_history(conversation_history)
        return response

    else:
        # Local Mistral via coach agent
        return ask_coach(screen_analysis, window_title, user_message)


# ============================================================
# Broadcast
# ============================================================

async def broadcast(message: str):
    for connection in active_connections:
        await connection.send_text(message)


# ============================================================
# Queue worker
# ============================================================

def process_queue():
    while True:
        priority, task_type, content = message_queue.get()
        try:
            if task_type == "user":
                response = run_coach(
                    screen_analysis="User sent a manual message",
                    window_title="chat",
                    user_message=content
                )
            else:
                response = content

            loop = asyncio.new_event_loop()
            loop.run_until_complete(broadcast(response))
            loop.close()

        except Exception as e:
            print(f"[Queue] Error: {e}")

        message_queue.task_done()


# ============================================================
# Startup
# ============================================================

@app.on_event("startup")
def startup():
    global worker_thread
    worker_thread = threading.Thread(target=process_queue, daemon=True)
    worker_thread.start()


# ============================================================
# Routes
# ============================================================

@app.get("/health")
def health():
    return {"status": "ok"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        active_connections.remove(websocket)


@app.post("/session/start")
def start_session():
    global session_running, session_thread
    if session_running:
        return {"status": "already running"}
    session_running = True
    cfg = get_config()

    def loop():
        run_loop()

    session_thread = threading.Thread(target=loop, daemon=True)
    session_thread.start()
    return {"status": "session started"}


@app.post("/session/stop")
def stop_session():
    global session_running
    session_running = False
    conversation_history.clear()
    return {"status": "session stopped"}


@app.post("/coach/message")
def receive_coach_message(msg: UserMessage):
    message_queue.put((1, "screenshot", msg.message))
    return {"status": "queued"}


@app.post("/chat")
def chat(user_input: UserMessage):
    message_queue.put((0, "user", user_input.message))
    return {"status": "queued"}


@app.post("/settings/reload")
def reload_settings():
    global session_thread, stop_event
    
    stop_event.set()  # stoppe le loop
    if session_thread and session_thread.is_alive():
        session_thread.join(timeout=5)
    
    load_dotenv(override=True)
    
    stop_event = threading.Event()  # reset le flag
    session_thread = threading.Thread(
        target=lambda: run_loop(stop_event), daemon=True
    )
    session_thread.start()
    
    return {"status": "reloaded"}


@app.post("/coach/direct")
def coach_direct(req: CoachRequest):
    response = run_coach(req.screen_analysis, req.window_title)
    return {"response": response}

