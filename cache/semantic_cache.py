import os
import numpy as np
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize model at module level
_model = SentenceTransformer("all-MiniLM-L6-v2")

# In-memory cache storage
_cache = []

# Similarity threshold for cache hits (92% similarity)
SIMILARITY_THRESHOLD = 0.92


def get_cached_response(query: str) -> dict | None:
    """
    Check if a similar query exists in cache and return its response.
    
    Args:
        query: The user's query string
    
    Returns:
        Cached response dict if found, None otherwise
    """
    if not _cache:
        return None
    
    # Encode the query
    query_embedding = _model.encode([query])[0]
    
    # Find most similar cached query
    max_similarity = 0.0
    best_match = None
    
    for entry in _cache:
        cached_embedding = entry["embedding"]
        
        # Compute cosine similarity
        similarity = np.dot(query_embedding, cached_embedding) / (
            np.linalg.norm(query_embedding) * np.linalg.norm(cached_embedding)
        )
        
        if similarity > max_similarity:
            max_similarity = similarity
            best_match = entry
    
    # Return cached response if similarity exceeds threshold
    if max_similarity >= SIMILARITY_THRESHOLD:
        return best_match["response"]
    
    return None


def set_cached_response(query: str, response: dict) -> None:
    """
    Store a query and its response in the cache.
    
    Args:
        query: The user's query string
        response: The agent's response dict
    """
    # Encode the query
    query_embedding = _model.encode([query])[0]
    
    # Add to cache
    _cache.append({
        "embedding": query_embedding,
        "response": response
    })
