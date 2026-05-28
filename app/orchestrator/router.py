# ============================================================
# Router Module
# Routes to the right agent based on the active window
# ============================================================

from agents.coach import ask_coach


def route(screen_analysis, window_title, user_message=None):
    """
    Routes to the appropriate agent based on the active window
    For now all windows go to the same coach agent
    Can be extended to add specialized agents later
    """
    return ask_coach(screen_analysis, window_title, user_message)