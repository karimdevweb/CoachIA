# ============================================================
# Sidebar UI
# Tkinter chat interface — always on top, right side of screen
# ============================================================

import tkinter as tk
import requests
import websocket
import threading
from dotenv import load_dotenv
from settings import open_settings
import os
from PIL import Image, ImageTk

load_dotenv()

# ============================================================
# Configuration
# ============================================================

API_URL = "http://127.0.0.1:8000"
WS_URL  = "ws://127.0.0.1:8000/ws"

COLORS = {
    "bg":           "#f5f5f5",
    "header_bg":    "#ffffff",
    "separator":    "#e0e0e0",
    "input_bg":     "#f5f5f5",
    "input_bar":    "#ffffff",
    "user_bubble":  "#0078d4",
    "coach_bubble": "#ffffff",
    "user_text":    "#ffffff",
    "coach_text":   "#1a1a1a",
    "thinking_text":"#aaaaaa",
    "send_btn":     "#0078d4",
    "send_text":    "#ffffff",
}

FONT_TITLE    = ("Segoe UI", 13, "bold")
FONT_STATUS   = ("Segoe UI", 9)
FONT_BUBBLE   = ("Segoe UI", 11)
FONT_THINKING = ("Segoe UI", 9, "italic")
FONT_INPUT    = ("Segoe UI", 11)


# ============================================================
# Window setup
# ============================================================

root = tk.Tk()
icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "coach_icon.png")
if os.path.exists(icon_path):
    icon_img = ImageTk.PhotoImage(Image.open(icon_path))
    root.iconphoto(True, icon_img)

root.title("Coach AI")
root.resizable(False, True)
root.wm_attributes("-topmost", True)

screen_w  = root.winfo_screenwidth()
screen_h  = root.winfo_screenheight()
sidebar_h = 700
taskbar_h = 80

root.geometry(f"380x{sidebar_h}+{screen_w - 380}+{screen_h - sidebar_h - taskbar_h}")
root.configure(bg=COLORS["bg"])


# ============================================================
# Header
# ============================================================

header = tk.Frame(root, bg=COLORS["header_bg"], pady=16)
header.pack(fill="x", padx=20)

tk.Label(
    header, text="●",
    fg="#00c46a", bg=COLORS["header_bg"],
    font=FONT_STATUS
).pack(side="left")

tk.Label(
    header, text="  Coach AI",
    fg="#1a1a1a", bg=COLORS["header_bg"],
    font=FONT_TITLE
).pack(side="left")

tk.Label(
    header, text="active",
    fg="#00c46a", bg=COLORS["header_bg"],
    font=FONT_STATUS
).pack(side="right")

tk.Button(
    header, text="⚙ Settings",
    bg=COLORS["header_bg"], fg="#888888",
    font=("Segoe UI", 10),
    relief="flat", bd=0,
    cursor="hand2",
    command=lambda: open_settings(root, COLORS, API_URL)
).pack(side="right", padx=(0, 8))

tk.Frame(root, bg=COLORS["separator"], height=1).pack(fill="x")


# ============================================================
# Chat area
# ============================================================

chat_frame = tk.Frame(root, bg=COLORS["bg"])
chat_frame.pack(fill="both", expand=True, padx=12, pady=12)

canvas    = tk.Canvas(chat_frame, bg=COLORS["bg"], highlightthickness=0)
scrollbar = tk.Scrollbar(chat_frame, orient="vertical", command=canvas.yview)
canvas.configure(yscrollcommand=scrollbar.set)

scrollbar.pack(side="right", fill="y")
canvas.pack(side="left", fill="both", expand=True)

messages_frame = tk.Frame(canvas, bg=COLORS["bg"])
canvas.create_window((0, 0), window=messages_frame, anchor="nw")


# ============================================================
# Message bubbles
# ============================================================

def add_message(text, sender="coach"):
    is_user     = sender == "user"
    is_thinking = sender == "thinking"

    bubble_frame = tk.Frame(messages_frame, bg=COLORS["bg"])
    bubble_frame.pack(fill="x", pady=4, padx=8)

    if is_thinking:
        bg_color   = COLORS["bg"]
        fg_color   = COLORS["thinking_text"]
        font_style = FONT_THINKING
    elif is_user:
        bg_color   = COLORS["user_bubble"]
        fg_color   = COLORS["user_text"]
        font_style = FONT_BUBBLE
    else:
        bg_color   = COLORS["coach_bubble"]
        fg_color   = COLORS["coach_text"]
        font_style = FONT_BUBBLE

    anchor = "e" if is_user else "w"
    lines  = len(text) // 35 + text.count("\n") + 1

    bubble = tk.Text(
        bubble_frame,
        bg=bg_color, fg=fg_color,
        font=font_style,
        wrap="word",
        relief="flat", bd=0,
        padx=12, pady=8,
        width=30, height=lines,
        cursor="arrow"
    )
    bubble.insert("1.0", text)
    bubble.config(state="disabled")
    bubble.pack(anchor=anchor)

    if not is_thinking:
        emoji = "👤" if is_user else "🤖"
        tk.Label(
            bubble_frame,
            text=emoji,
            bg=COLORS["bg"],
            font=FONT_STATUS
        ).pack(anchor=anchor)

    messages_frame.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))
    canvas.yview_moveto(1.0)

    return bubble_frame


# ============================================================
# Input area
# ============================================================

tk.Frame(root, bg=COLORS["separator"], height=1).pack(fill="x")

input_frame = tk.Frame(root, bg=COLORS["input_bar"], pady=8)
input_frame.pack(fill="x", padx=12)

input_box = tk.Text(
    input_frame,
    bg="#ffffff",
    fg="#1a1a1a",
    insertbackground="#1a1a1a",
    font=FONT_INPUT,
    relief="solid", bd=1,
    height=3,
    wrap="word"
)
input_box.pack(side="left", fill="x", expand=True, padx=(0, 8), pady=4)

# Placeholder
PLACEHOLDER = "Ask me anything... (Shift+Enter for new line)"

def on_focus_in(e):
    if input_box.get("1.0", tk.END).strip() == PLACEHOLDER:
        input_box.delete("1.0", tk.END)
        input_box.config(fg="#1a1a1a")

def on_focus_out(e):
    if not input_box.get("1.0", tk.END).strip():
        input_box.insert("1.0", PLACEHOLDER)
        input_box.config(fg="#aaaaaa")

input_box.insert("1.0", PLACEHOLDER)
input_box.config(fg="#aaaaaa")
input_box.bind("<FocusIn>", on_focus_in)
input_box.bind("<FocusOut>", on_focus_out)


# ============================================================
# Send message
# ============================================================

thinking_bubble = None

def send_message(event=None):
    global thinking_bubble
    text = input_box.get("1.0", tk.END).strip()
    if not text or text == PLACEHOLDER:
        return
    add_message(text, sender="user")
    input_box.delete("1.0", tk.END)
    thinking_bubble = add_message("● thinking...", sender="thinking")
    threading.Thread(
        target=lambda: requests.post(f"{API_URL}/chat", json={"message": text}),
        daemon=True
    ).start()


def handle_return(event):
    if event.state & 0x1:  # Shift+Enter → new line
        input_box.insert(tk.END, "\n")
        return "break"
    else:
        send_message()
        return "break"


input_box.bind("<Return>", handle_return)

send_btn = tk.Button(
    input_frame,
    text="→",
    bg=COLORS["send_btn"], fg=COLORS["send_text"],
    font=("Segoe UI", 12, "bold"),
    relief="flat", bd=0,
    padx=12, cursor="hand2",
    command=send_message
)
send_btn.pack(side="right", pady=4)


# ============================================================
# WebSocket — receives automatic coach messages
# ============================================================

def connect_websocket():
    def on_message(ws, message):
        global thinking_bubble
        bubble = thinking_bubble
        thinking_bubble = None
        if bubble is not None:
            root.after(0, lambda b=bubble: b.destroy())
        root.after(0, lambda: add_message(message, sender="coach"))

    def on_error(ws, error):
        print(f"[WebSocket] Error: {error}")

    def on_close(ws, *args):
        print("[WebSocket] Connection closed")

    ws = websocket.WebSocketApp(
        WS_URL,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    threading.Thread(target=ws.run_forever, daemon=True).start()


# ============================================================
# Startup
# ============================================================

connect_websocket()
add_message("Hello! I'm your CoachBot, let's flow together", sender="coach")

root.mainloop()

# ============================================================
# Shutdown
# ============================================================

requests.post(f"{API_URL}/session/stop")