import os
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize at module level (once when imported)
_model = SentenceTransformer("all-MiniLM-L6-v2")

CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR")
COLLECTION_NAME = os.getenv("COLLECTION_NAME")

if not CHROMA_PERSIST_DIR:
    raise ValueError("CHROMA_PERSIST_DIR environment variable is required")
if not COLLECTION_NAME:
    raise ValueError("COLLECTION_NAME environment variable is required")

_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
_collection = _client.get_collection(name=COLLECTION_NAME)


def retrieve_products(query: str, top_k: int = 5) -> list[dict]:
    """
    Retrieve the most relevant products for a given query.
    
    Args:
        query: The user's search query
        top_k: Number of top results to return (default: 5)
    
    Returns:
        List of product dictionaries with metadata and relevance scores
    """
    # Encode the query
    query_embedding = _model.encode([query])[0].tolist()
    
    # Query ChromaDB
    results = _collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )
    
    # Build result list with relevance scores
    products = []
    for i, metadata in enumerate(results['metadatas'][0]):
        distance = results['distances'][0][i]
        relevance_score = round(1 - distance, 4)
        
        product = {
            **metadata,
            "relevance_score": relevance_score
        }
        products.append(product)
    
    # Sort by relevance score descending
    products.sort(key=lambda x: x['relevance_score'], reverse=True)
    
    return products
