from capture.screenshot import capture_screen, compress_screenshot_jpeg
from capture.window_detector import get_active_app
from tools.vision import analyze_screen
import requests
import time
import os
from dotenv import load_dotenv


def run_once():
    img = capture_screen()
    _, buffer = compress_screenshot_jpeg(img)
    window_title = get_active_app()
    screen_analysis = analyze_screen(buffer)
    
    try:
        r = requests.post(
            "http://127.0.0.1:8000/coach/direct",
            json={"screen_analysis": screen_analysis, "window_title": window_title}
        )
        response = r.json().get("response", "")
        requests.post(
            "http://127.0.0.1:8000/coach/message",
            json={"message": response}
        )
    except Exception as e:
        print(f"[Orchestrator] Failed to send to API: {e}")
    
    return response


def run_loop(stop_flag=None):
    load_dotenv(override=True)
    interval = int(os.getenv("SCREENSHOT_INTERVAL", "30"))
    print("[Orchestrator] Starting session...")
    try:
        while True:
            if stop_flag and stop_flag.is_set():
                print("[Orchestrator] Session stopped.")
                break
            run_once()
            load_dotenv(override=True)
            interval = int(os.getenv("SCREENSHOT_INTERVAL", "30"))
            print(f"[Orchestrator] Next capture in {interval}s")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("[Orchestrator] Session ended.")