# ============================================================
# Session Module
# Manages conversation history
# ============================================================

from memory.chroma_store import store_in_memory

conversation_history = []


def trim_history(history, max_recent=5):
    """Keeps only the last 5 exchanges, stores older ones in ChromaDB"""
    system = [m for m in history if m["role"] == "system"]
    exchanges = [m for m in history if m["role"] != "system"]

    if len(exchanges) > max_recent * 2:
        old_exchanges = exchanges[:-(max_recent * 2)]
        for i in range(0, len(old_exchanges) - 1, 2):
            if old_exchanges[i]["role"] == "user" and old_exchanges[i+1]["role"] == "assistant":
                store_in_memory(
                    user_message=old_exchanges[i]["content"],
                    assistant_message=old_exchanges[i+1]["content"]
                )
        recent = exchanges[-(max_recent * 2):]
        return system + recent

    return history