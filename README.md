# Quickeee — Luxury Stylist Concierge

AI-powered outfit recommendation engine using web scraping, RAG (Retrieval-Augmented Generation), and Groq (Llama 3.3 70B).

## Features

- **Web Scraping**: Automated scraping of Zara and H&M product catalogs using Playwright with stealth mode
- **Vector Search**: Semantic product search using ChromaDB and sentence-transformers
- **AI Stylist Agent**: LangChain-powered agent with Groq's Llama 3.3 70B for personalized outfit recommendations
- **Semantic Caching**: Intelligent caching to reduce API costs for similar queries
- **REST API**: FastAPI-based API with automatic documentation

## Architecture

```
User Query → Semantic Cache Check → RAG Retrieval → LLM Agent (Groq) → Styled Response
                ↓                         ↓
            Cache Hit              ChromaDB Vector Store
                                         ↓
                                  Scraped Products
```

## Prerequisites

- Python 3.11
- Groq API key (FREE at https://console.groq.com/keys)

### Why Groq?

- ✅ **FREE** - Generous free tier (30 requests/minute)
- ✅ **FAST** - Up to 750 tokens/second (15x faster than OpenAI)
- ✅ **QUALITY** - Llama 3.3 70B is excellent for structured tasks
- ✅ **NO CREDIT CARD** - Start using immediately

See [GROQ_MIGRATION.md](GROQ_MIGRATION.md) for more details.

## Installation

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### Step 2: Configure Environment

Edit the `.env` file and add your Groq API key:

```env
GROQ_API_KEY=your-actual-groq-api-key-here
```

**Get a free Groq API key at:** https://console.groq.com/keys

## Usage

### Step 1: Scrape Product Data

Run the scrapers to collect product data from Zara and H&M:

```bash
# Scrape Zara (t-shirts and trousers)
python -m scraper.zara_scraper

# Scrape H&M (t-shirts and trousers)
python -m scraper.hm_scraper
```

**Note**: Scrapers run in non-headless mode so you can see the browser automation. Each scraper takes 2-5 minutes depending on network speed.

### Step 2: Verify Data

Check that products were saved:

```bash
# Windows
type data\products.json

# Should show 100+ products from both Zara and H&M
```

### Step 3: Generate Embeddings

Process the scraped products and populate the ChromaDB vector database:

```bash
python -m rag.embedder
```

This will:
- Load all products from `data/products.json`
- Generate 384-dimensional embeddings using `all-MiniLM-L6-v2`
- Store everything in the local ChromaDB at `./chroma_db/`

### Step 4: Start the API Server

```bash
python -m api.main
```

The API will start at `http://localhost:8000`

### Step 5: Test the API

Open your browser and navigate to:

```
http://localhost:8000/docs
```

This opens the interactive Swagger UI. Try the `POST /api/v1/style-me` endpoint with:

```json
{
  "prompt": "I have dark navy chinos, what t-shirt should I wear for a summer yacht party?"
}
```

## API Endpoints

### POST `/api/v1/style-me`

Get personalized outfit recommendations.

**Request Body:**
```json
{
  "prompt": "Your styling request (minimum 10 characters)"
}
```

**Response:**
```json
{
  "recommended_items": [
    {
      "name": "Product Name",
      "price": "₹1,999",
      "color": "White",
      "image_url": "https://...",
      "product_url": "https://...",
      "source": "Zara"
    }
  ],
  "total_price": "₹3,998",
  "stylist_note": "This combination creates a sophisticated yet relaxed look perfect for a summer yacht party...",
  "cache_hit": false
}
```

## Project Structure

```
.
├── scraper/
│   ├── zara_scraper.py      # Zara product scraper
│   └── hm_scraper.py         # H&M product scraper
├── data/
│   └── products.json         # Scraped product catalog
├── rag/
│   ├── embedder.py           # Generate and store embeddings
│   └── retriever.py          # Semantic product search
├── agent/
│   └── stylist_agent.py      # LangChain stylist agent
├── api/
│   └── main.py               # FastAPI REST API
├── cache/
│   └── semantic_cache.py     # In-memory semantic cache
├── chroma_db/                # ChromaDB vector store (auto-created)
├── .env                      # Environment configuration
└── requirements.txt          # Python dependencies
```

## How It Works

1. **Scraping**: Playwright-based scrapers collect product data (name, price, color, image, URL) from Zara and H&M
2. **Embedding**: Products are converted to 384-dim vectors using sentence-transformers and stored in ChromaDB
3. **Retrieval**: User queries are embedded and matched against the product catalog using cosine similarity
4. **Agent**: LangChain agent receives top-K products and uses Groq's Llama 3.3 70B to recommend cohesive outfits
5. **Caching**: Similar queries (>92% similarity) return cached responses to save API costs

## Configuration

All configuration is in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key | Required |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path | `./chroma_db` |
| `COLLECTION_NAME` | ChromaDB collection name | `fashion_catalog` |
| `TOP_K_RESULTS` | Number of products to retrieve | `5` |
| `GROQ_MODEL` | Groq model name | `llama-3.3-70b-versatile` |

## Troubleshooting

### Scrapers fail with timeout errors
- Increase timeout values in scraper files
- Check your internet connection
- Some products may fail to load; this is normal

### ChromaDB errors
- Delete `chroma_db/` folder and re-run `python -m rag.embedder`

### API returns "LLM returned invalid JSON"
- The LLM occasionally returns malformed JSON
- The agent has retry logic (3 attempts)
- Check your Groq API key and quota
- Groq's Llama models are generally very good at JSON output

### Cache not working
- Cache is in-memory only; restarting the API clears it
- Similarity threshold is 92%; very similar queries will hit cache

## Performance

- **Scraping**: ~2-5 minutes per site
- **Embedding**: ~10-30 seconds for 100+ products
- **Query**: ~1-2 seconds (first query), <100ms (cached)
- **API**: Handles concurrent requests via FastAPI async

## 📚 Documentation

For more detailed information, check out these guides:

- **[GETTING_STARTED.md](GETTING_STARTED.md)** - Complete beginner's guide with step-by-step instructions
- **[SETUP_GUIDE.md](SETUP_GUIDE.md)** - Detailed setup and configuration guide
- **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** - Command reference card for daily use
- **[TECHNICAL_DETAILS.md](TECHNICAL_DETAILS.md)** - Deep dive into architecture and implementation
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - Visual diagrams and system flow
- **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** - Solutions to common problems
- **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** - Complete project overview
- **[INDEX.md](INDEX.md)** - Documentation navigation guide

## License

MIT
