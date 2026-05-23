import json
import os
from pathlib import Path
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get configuration from environment
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR")
COLLECTION_NAME = os.getenv("COLLECTION_NAME")

if not CHROMA_PERSIST_DIR:
    raise ValueError("CHROMA_PERSIST_DIR environment variable is required")
if not COLLECTION_NAME:
    raise ValueError("COLLECTION_NAME environment variable is required")

if __name__ == "__main__":
    # Load products from JSON file
    products_file = Path("data/products.json")
    if not products_file.exists():
        raise FileNotFoundError(
            f"Products file not found at {products_file}. "
            "Please run the scrapers first to generate product data."
        )
    
    with open(products_file, "r", encoding="utf-8") as f:
        products = json.load(f)
    
    print(f"Loaded {len(products)} products from {products_file}")
    
    # Load sentence transformer model
    print("Loading sentence transformer model...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    
    # Construct embedding text for each product
    for product in products:
        embedding_text = (
            f"{product['name']}. "
            f"Category: {product['category']}. "
            f"Color: {product['color']}. "
            f"Price: {product['price']}. "
            f"Source: {product['source']}. "
            f"Description: {product.get('description', '')}"
        )
        product['embedding_text'] = embedding_text
    
    # Generate embeddings in batch
    print("Generating embeddings...")
    embedding_texts = [p['embedding_text'] for p in products]
    embeddings = model.encode(embedding_texts, show_progress_bar=True)
    embeddings_list = [emb.tolist() for emb in embeddings]
    
    # Initialize ChromaDB
    print(f"Initializing ChromaDB at {CHROMA_PERSIST_DIR}...")
    client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    
    # Delete existing collection and create fresh
    try:
        client.delete_collection(COLLECTION_NAME)
        print(f"Deleted existing collection '{COLLECTION_NAME}'")
    except Exception:
        pass  # Collection doesn't exist yet
    
    collection = client.create_collection(name=COLLECTION_NAME)
    print(f"Created fresh collection '{COLLECTION_NAME}'")
    
    # Prepare data for upsert
    ids = [f"product_{i}" for i in range(len(products))]
    documents = [p['embedding_text'] for p in products]
    metadatas = [
        {
            "name": str(p['name']),
            "price": str(p['price']),
            "color": str(p['color']),
            "category": str(p['category']),
            "source": str(p['source']),
            "image_url": str(p['image_url']),
            "product_url": str(p['product_url'])
        }
        for p in products
    ]
    
    # Upsert all products
    print("Upserting products into ChromaDB...")
    collection.upsert(
        ids=ids,
        embeddings=embeddings_list,
        documents=documents,
        metadatas=metadatas
    )
    
    print(f"Upserted {len(products)} products into ChromaDB collection '{COLLECTION_NAME}'.")
