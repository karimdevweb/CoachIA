# ============================================================
# Coach Agent Module
# Receives screen analysis and guides the user
# ============================================================

from ollama import chat
from memory.chroma_store import retrieve_from_memory
from memory.session import conversation_history, trim_history
import os

PROMPT_PATH = os.path.join(os.path.dirname(__file__), "prompts", "coach_prompt.txt")

def load_system_prompt():
    with open(PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()

def ask_coach(screen_analysis, window_title, user_message=None):
    """
    Receives screen analysis + context and returns coaching response
    """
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

    past_context = retrieve_from_memory(context)
    if past_context:
        conversation_history.append({
            "role": "system",
            "content": f"Relevant past context:\n" + "\n".join(past_context)
        })

    conversation_history.append({
        "role": "user",
        "content": context if not user_message else f"{context}\n\nUser question: {user_message}"
    })

    trimmed = trim_history(conversation_history)

    response = chat(
        model="mistral",
        messages=trimmed
    )

    conversation_history.append({
        "role": "assistant",
        "content": response.message.content
    })

    conversation_history[:] = trim_history(conversation_history)

    return response.message.content