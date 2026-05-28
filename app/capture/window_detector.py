# %% [markdown]
# # 1 - Imports 

# %%
# ============================================================
# Window Detector Module
# Detects the active application on screen
# ============================================================

# Imports
import pygetwindow as gw
import time

# %% [markdown]
# # 2 - Récupérer la fenêtre active

# %%
# ============================================================
# Window Detector Module
# Detects the active application running in the foreground
# ============================================================


def get_active_app():
    """
    Returns the title of the currently active window in lowercase
    Ready to be called by the orchestrator
    """
    window = gw.getActiveWindow()
    
    if window is None:
        return "unknown"
    
    title = window.title.lower()
    print(f"[WindowDetector] {title}")
    return title

# Test
get_active_app()


