# ============================================================
# Chroma Store Module
# Handles vector storage and retrieval
# ============================================================

import uuid
import chromadb

client = chromadb.Client()
collection = client.get_or_create_collection("coach_memory")


def store_in_memory(user_message, assistant_message):
    """Stores an old exchange in ChromaDB"""
    doc = f"User: {user_message}\nAssistant: {assistant_message}"
    collection.add(
        documents=[doc],
        ids=[str(uuid.uuid4())]
    )


def retrieve_from_memory(query, n_results=2):
    """Retrieves relevant past exchanges from ChromaDB"""
    if collection.count() == 0:
        return []
    results = collection.query(
        query_texts=[query],
        n_results=n_results
    )
    return results["documents"][0] if results["documents"] else []