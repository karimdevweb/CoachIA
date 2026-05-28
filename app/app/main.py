# ============================================================
# Main Entry Point
# Setup + System tray + server + sidebar
# ============================================================

import threading
import time
import subprocess
import sys
import os
import requests
from PIL import Image


import ctypes
hwnd = ctypes.windll.kernel32.GetConsoleWindow()
if hwnd:
    ctypes.windll.user32.ShowWindow(hwnd, 0)

# ============================================================
# Paths
# ============================================================

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))  # COACH_BOT/app/app/
APP_DIR   = os.path.dirname(BASE_DIR)                   # COACH_BOT/app/
ROOT_DIR  = os.path.dirname(APP_DIR)                    # COACH_BOT/
ICON_PATH = os.path.join(APP_DIR, "assets", "coach_icon.png")
API_URL   = "http://127.0.0.1:8000"


# ============================================================
# Setup — Ollama + models
# ============================================================

def is_ollama_installed():
    try:
        subprocess.run(["ollama", "--version"],
                      capture_output=True, check=True)
        return True
    except Exception:
        return False


def install_ollama():
    print("[Setup] Downloading Ollama...")
    installer = os.path.join(os.environ.get("TEMP", "/tmp"), "OllamaSetup.exe")
    subprocess.run([
        "powershell", "-Command",
        f"Invoke-WebRequest -Uri 'https://ollama.com/download/OllamaSetup.exe' -OutFile '{installer}'"
    ], check=True)
    print("[Setup] Installing Ollama...")
    subprocess.run([installer, "/S"], check=True)
    time.sleep(3)


def ensure_ollama_running():
    try:
        subprocess.run(["ollama", "list"], capture_output=True, check=True)
    except Exception:
        print("[Setup] Starting Ollama service...")
        subprocess.Popen(["ollama", "serve"],
                        creationflags=subprocess.CREATE_NO_WINDOW)
        time.sleep(3)


def pull_model(model):
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True, text=True
        )
        if model in result.stdout:
            print(f"[Setup] {model} already installed")
            return
        print(f"[Setup] Downloading {model}...")
        subprocess.run(["ollama", "pull", model], check=True)
    except Exception as e:
        print(f"[Setup] Failed to pull {model}: {e}")



def run_setup():
    bat_path = os.path.join(ROOT_DIR, "setup.bat")
    if os.path.exists(bat_path):
        print("[Setup] Running setup...")
        subprocess.run(["cmd", "/c", bat_path], check=False)
        print("[Setup] Done!")


# ============================================================
# Server
# ============================================================

def start_server():
    sys.path.insert(0, APP_DIR)
    from api.server import app
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")

def wait_for_server(retries=15, delay=1):
    for _ in range(retries):
        try:
            r = requests.get(f"{API_URL}/health")
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(delay)
    return False


# ============================================================
# Sidebar
# ============================================================

sidebar_process = None

def open_sidebar():
    global sidebar_process
    if sidebar_process and sidebar_process.poll() is None:
        return
    sidebar_process = subprocess.Popen(
        [sys.executable, os.path.join(APP_DIR, "sidebar", "ui.py")]
    )
    time.sleep(2)  # whait for sidebar
    requests.post(f"{API_URL}/session/start")

    # Wait for sidebar to close then stop session
    threading.Thread(target=watch_sidebar, daemon=True).start()



def watch_sidebar():
    global sidebar_process
    if sidebar_process:
        sidebar_process.wait()
        try:
            requests.post(f"{API_URL}/session/stop")
        except Exception:
            pass
    


def close_sidebar():
    global sidebar_process
    if sidebar_process and sidebar_process.poll() is None:
        sidebar_process.terminate()
        sidebar_process = None


# ============================================================
# Cleanup
# ============================================================

def cleanup_screenshots():
    folder = os.path.join(ROOT_DIR, "capture", "screenshots")
    if os.path.exists(folder):
        for f in os.listdir(folder):
            if f.endswith(".png") or f.endswith(".jpg"):
                try:
                    os.remove(os.path.join(folder, f))
                except Exception:
                    pass




# ============================================================
# Main
# ============================================================

def main():
    # 1. Setup Ollama + models
    setup_thread = threading.Thread(target=run_setup, daemon=True)
    setup_thread.start()
    setup_thread.join()

    # 2. Start server
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    print("[Main] Starting server...")
    if not wait_for_server():
        print("[Main] Server failed to start.")
        sys.exit(1)
    print("[Main] Server ready.")

    # 3. Open sidebar
    open_sidebar()

   
    if sidebar_process:
        sidebar_process.wait()
    
    # Cleanup on exit
    try:
        requests.post(f"{API_URL}/session/stop")
    except Exception:
        pass
    cleanup_screenshots()


if __name__ == "__main__":
    main()
