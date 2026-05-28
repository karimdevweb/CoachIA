# ============================================================
# Settings Window
# API keys, models, and preferences
# ============================================================

import tkinter as tk
from tkinter import ttk, messagebox
import os
import requests
import threading
from dotenv import load_dotenv

load_dotenv()

PROVIDERS = {
    "OpenAI":     {"url": "https://api.openai.com/v1",      "model": "gpt-4o"},
    "Anthropic":  {"url": "https://api.anthropic.com",      "model": "claude-sonnet-4-5"},
    "Groq":       {"url": "https://api.groq.com/openai/v1", "model": "llama3-70b-8192"},
    "OpenRouter": {"url": "https://openrouter.ai/api/v1",   "model": "openai/gpt-4o"},
    "Custom":     {"url": "",                                "model": ""},
}
PROVIDER_NAMES = list(PROVIDERS.keys())


def open_settings(root, COLORS, API_URL):

    win = tk.Toplevel(root)
    win.title("Settings")
    win.resizable(False, False)
    win.configure(bg=COLORS["bg"])
    win.wm_attributes("-topmost", True)

    x = root.winfo_x() - 380
    y = root.winfo_y()
    win.geometry(f"380x580+{x}+{y}")

    FONT_SECTION = ("Segoe UI", 9, "bold")
    FONT_LABEL   = ("Segoe UI", 8)
    FONT_ENTRY   = ("Segoe UI", 9)
    FONT_ITALIC  = ("Segoe UI", 8, "italic")
    FONT_BTN     = ("Segoe UI", 9, "bold")
    FONT_STATUS  = ("Segoe UI", 8, "italic")

    # ── Scrollable container ──────────────────────────────
    canvas    = tk.Canvas(win, bg=COLORS["bg"], highlightthickness=0)
    scrollbar = tk.Scrollbar(win, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    frame = tk.Frame(canvas, bg=COLORS["bg"])
    canvas.create_window((0, 0), window=frame, anchor="nw")

    def update_scroll(e=None):
        canvas.configure(scrollregion=canvas.bbox("all"))
    frame.bind("<Configure>", update_scroll)

    def on_mousewheel(e):
        canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
    win.bind("<MouseWheel>", on_mousewheel)

    # ── Helpers ───────────────────────────────────────────
    def section_label(text):
        tk.Label(frame, text=text, bg=COLORS["bg"], fg="#1a1a1a",
                 font=FONT_SECTION).pack(anchor="w", padx=20, pady=(12, 2))

    def small_label(text):
        tk.Label(frame, text=text, bg=COLORS["bg"], fg="#777777",
                 font=FONT_LABEL).pack(anchor="w", padx=20)

    # ── Model block ───────────────────────────────────────
    def build_block(prefix, title):
        section_label(title)

        # Provider
        small_label("Provider")
        saved_provider = os.getenv(f"{prefix}_PROVIDER", "OpenRouter")
        provider_var = tk.StringVar(value=saved_provider)
        dd = ttk.Combobox(frame, textvariable=provider_var, values=PROVIDER_NAMES,
                          font=FONT_ENTRY, state="readonly", width=16)
        dd.pack(anchor="w", padx=20, pady=(2, 0))

        # API Key + clear button
        small_label("API Key")
        key_frame = tk.Frame(frame, bg=COLORS["bg"])
        key_frame.pack(fill="x", padx=20, pady=(2, 0))

        key_entry = tk.Entry(key_frame, bg="#ffffff", fg="#1a1a1a",
                             font=FONT_ENTRY, relief="flat", bd=1, show="•")
        key_entry.pack(side="left", fill="x", expand=True, ipady=5)
        key_entry.insert(0, os.getenv(f"{prefix}_API_KEY", ""))

        # Status
        status_var = tk.StringVar(value="")
        status_lbl = tk.Label(frame, textvariable=status_var,
                              bg=COLORS["bg"], font=FONT_STATUS)
        
        # If key already saved, mark as tested
        if os.getenv(f"{prefix}_API_KEY", ""):
            status_var.set("✅ Connected successfully")
            status_lbl.config(fg="#00c46a")

        def clear_key():
            key_entry.delete(0, tk.END)
            status_var.set("🗑 Key cleared — will use local model on Save")
            status_lbl.config(fg="#aaaaaa")

        tk.Button(key_frame, text="✕", bg="#f0f0f0", fg="#e05252",
                  font=("Segoe UI", 9, "bold"), relief="flat", bd=0,
                  padx=6, cursor="hand2",
                  command=clear_key).pack(side="left", padx=(4, 0))

        # Model
        small_label("Model")
        model_entry = tk.Entry(frame, bg="#ffffff", fg="#1a1a1a",
                               font=FONT_ENTRY, relief="flat", bd=1)
        model_entry.pack(fill="x", padx=20, pady=(2, 0), ipady=5)
        saved_model = os.getenv(f"{prefix}_MODEL", PROVIDERS[saved_provider]["model"])
        model_entry.insert(0, saved_model)

        # Custom URL
        url_label = tk.Label(frame, text="Base URL", bg=COLORS["bg"],
                             fg="#777777", font=FONT_LABEL)
        placeholder = "e.g. https://your-provider.com/v1"
        url_entry = tk.Entry(frame, bg="#ffffff", fg="#aaaaaa",
                             font=FONT_ENTRY, relief="flat", bd=1)
        saved_url = os.getenv(f"{prefix}_BASE_URL", "")
        url_entry.insert(0, saved_url if saved_url else placeholder)
        if not saved_url:
            url_entry.config(fg="#aaaaaa")

        def on_focus_in(e):
            if url_entry.get() == placeholder:
                url_entry.delete(0, tk.END)
                url_entry.config(fg="#1a1a1a")

        def on_focus_out(e):
            if not url_entry.get():
                url_entry.insert(0, placeholder)
                url_entry.config(fg="#aaaaaa")

        url_entry.bind("<FocusIn>", on_focus_in)
        url_entry.bind("<FocusOut>", on_focus_out)

        status_lbl.pack(anchor="w", padx=20)

        def toggle_url(*args):
            p = provider_var.get()
            if p == "Custom":
                url_label.pack(anchor="w", padx=20, pady=(6, 0))
                url_entry.pack(fill="x", padx=20, pady=(2, 0), ipady=5)
            else:
                url_label.pack_forget()
                url_entry.pack_forget()
                # Only auto-fill model if user changed provider
                if p != saved_provider:
                    model_entry.delete(0, tk.END)
                    model_entry.insert(0, PROVIDERS[p]["model"])
            if not key_entry.get().strip():
                status_var.set("")

        provider_var.trace("w", toggle_url)
        toggle_url()

        # Test connection button
        def test_connection():
            key   = key_entry.get().strip()
            model = model_entry.get().strip()
            p     = provider_var.get()
            url   = PROVIDERS[p]["url"] if p != "Custom" else url_entry.get().strip()

            if not key:
                status_var.set("⚠️ Enter an API key first")
                status_lbl.config(fg="#e8a000")
                return
            if not model:
                status_var.set("⚠️ Enter a model name first")
                status_lbl.config(fg="#e8a000")
                return

            status_var.set("⏳ Testing...")
            status_lbl.config(fg="#aaaaaa")
            win.update_idletasks()

            def _test():
                try:
                    is_anthropic = "anthropic" in url.lower()
                    headers = (
                        {"x-api-key": key,
                         "anthropic-version": "2023-06-01",
                         "Content-Type": "application/json"}
                        if is_anthropic else
                        {"Authorization": f"Bearer {key}",
                         "Content-Type": "application/json"}
                    )
                    payload = {
                        "model": model,
                        "max_tokens": 10,
                        "messages": [{"role": "user", "content": "hi"}]
                    }
                    endpoint = (url.rstrip("/") + "/messages" if is_anthropic
                                else url.rstrip("/") + "/chat/completions")

                    r = requests.post(endpoint, json=payload,
                                      headers=headers, timeout=8)
                    if r.status_code in (200, 201):
                        status_var.set("✅ Connected successfully")
                        status_lbl.config(fg="#00c46a")
                    else:
                        msg = r.json().get("error", {}).get("message", r.text)[:60]
                        status_var.set(f"❌ {msg}")
                        status_lbl.config(fg="#e05252")
                except Exception as ex:
                    status_var.set(f"❌ {str(ex)[:60]}")
                    status_lbl.config(fg="#e05252")

            threading.Thread(target=_test, daemon=True).start()

        tk.Button(frame, text="Test connection",
                  bg="#f0f0f0", fg="#1a1a1a",
                  font=FONT_BTN, relief="flat", bd=0,
                  padx=10, pady=4, cursor="hand2",
                  command=test_connection).pack(anchor="w", padx=20, pady=(6, 0))

        return provider_var, key_entry, model_entry, url_entry, status_var

    # ── Blocks ────────────────────────────────────────────
    vision_provider, vision_key, vision_model, vision_url, vision_status = build_block(
        "VISION", "👁  Vision model (screenshots)"
    )
    tk.Frame(frame, bg="#e0e0e0", height=1).pack(fill="x", padx=20, pady=(14, 0))

    gen_provider, gen_key, gen_model, gen_url, gen_status = build_block(
        "GENERALIST", "🧠  Generalist model (coaching)"
    )
    tk.Frame(frame, bg="#e0e0e0", height=1).pack(fill="x", padx=20, pady=(14, 0))

    # ── Interval ──────────────────────────────────────────
    section_label("⏱  Screenshot interval")
    small_label("Seconds (default: 30)")
    interval_entry = tk.Entry(frame, bg="#ffffff", fg="#1a1a1a",
                              font=FONT_ENTRY, relief="flat", bd=1, width=6)
    interval_entry.pack(anchor="w", padx=20, pady=(2, 0), ipady=5)
    interval_entry.insert(0, os.getenv("SCREENSHOT_INTERVAL", "30"))

    # ── Disclaimer ────────────────────────────────────────
    tk.Label(
        frame,
        text="You are responsible for any data shared with external services.\n"
             "We are not liable for privacy or security issues.",
        bg=COLORS["bg"], fg="#bbbbbb",
        font=FONT_ITALIC, justify="center"
    ).pack(pady=(16, 4))

    # ── Save ──────────────────────────────────────────────
    def save():
        vision_key_val = vision_key.get().strip()
        gen_key_val    = gen_key.get().strip()

        # Test required only if key is filled
        if vision_key_val and "✅" not in vision_status.get():
            messagebox.showwarning("Test required",
                "Please test your Vision API connection before saving.")
            return

        if gen_key_val and "✅" not in gen_status.get():
            messagebox.showwarning("Test required",
                "Please test your Generalist API connection before saving.")
            return

        def get_url(pvar, uentry):
            p = pvar.get()
            if p == "Custom":
                v = uentry.get().strip()
                return "" if v == "e.g. https://your-provider.com/v1" else v
            return PROVIDERS[p]["url"]

        env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
        data = {
            "VISION_PROVIDER":     vision_provider.get(),
            "VISION_API_KEY":      vision_key_val,
            "VISION_MODEL":        vision_model.get().strip(),
            "VISION_BASE_URL":     get_url(vision_provider, vision_url),
            "GENERALIST_PROVIDER": gen_provider.get(),
            "GENERALIST_API_KEY":  gen_key_val,
            "GENERALIST_MODEL":    gen_model.get().strip(),
            "GENERALIST_BASE_URL": get_url(gen_provider, gen_url),
            "SCREENSHOT_INTERVAL": interval_entry.get().strip() or "30",
        }

        existing = {}
        if os.path.exists(env_path):
            with open(env_path, "r") as f:
                for line in f:
                    line = line.strip()
                    if line and "=" in line and not line.startswith("#"):
                        k, v = line.split("=", 1)
                        existing[k] = v

        existing.update(data)

        with open(env_path, "w") as f:
            for k, v in existing.items():
                f.write(f"{k}={v}\n")

        # Reload + restart session with new settings
        try:
            requests.post(f"{API_URL}/settings/reload")
            requests.post(f"{API_URL}/session/stop")
            requests.post(f"{API_URL}/session/start")
        except Exception:
            pass

        win.destroy()

    tk.Button(
        frame, text="💾  Save settings",
        bg=COLORS["send_btn"], fg=COLORS["send_text"],
        font=FONT_BTN, relief="flat", bd=0,
        padx=16, pady=8, cursor="hand2",
        command=save
    ).pack(pady=(4, 20))
    

