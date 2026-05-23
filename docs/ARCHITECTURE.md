# Architecture Diagram

Visual representation of the Quickeee Luxury Stylist Concierge system.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                    (Browser / API Client)                       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ HTTP POST /api/v1/style-me
                             │ {"prompt": "..."}
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                         API LAYER                               │
│                      (FastAPI + Uvicorn)                        │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  • Request Validation (Pydantic)                         │  │
│  │  • Response Serialization                                │  │
│  │  • Error Handling                                        │  │
│  │  • OpenAPI Documentation                                 │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      AGENT LAYER                                │
│                   (LangChain + OpenAI)                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Stylist Agent (stylist_agent.py)                        │  │
│  │  ├─ Prompt Engineering                                   │  │
│  │  ├─ LLM Orchestration (GPT-4o-mini)                      │  │
│  │  ├─ JSON Output Parsing                                  │  │
│  │  └─ Retry Logic (Tenacity)                               │  │
│  └──────────────────────────────────────────────────────────┘  │
└──────────┬─────────────────────────────────────┬────────────────┘
           │                                     │
           │ Check Cache                         │ Retrieve Products
           ▼                                     ▼
┌──────────────────────────┐      ┌──────────────────────────────┐
│   SEMANTIC CACHE         │      │      RAG LAYER               │
│   (In-Memory)            │      │  (Retrieval-Augmented Gen)   │
│                          │      │                              │
│  ┌────────────────────┐  │      │  ┌────────────────────────┐ │
│  │ Cache Storage      │  │      │  │ Retriever              │ │
│  │ ├─ Query Embedding │  │      │  │ ├─ Query Encoding      │ │
│  │ ├─ Response Dict   │  │      │  │ ├─ Vector Search       │ │
│  │ └─ Similarity: 92% │  │      │  │ └─ Top-K Results       │ │
│  └────────────────────┘  │      │  └────────────────────────┘ │
│                          │      │                              │
│  Model: all-MiniLM-L6-v2 │      │  Model: all-MiniLM-L6-v2     │
└──────────────────────────┘      └──────────┬───────────────────┘
                                             │
                                             │ Cosine Similarity
                                             ▼
                                  ┌──────────────────────────────┐
                                  │   VECTOR DATABASE            │
                                  │   (ChromaDB)                 │
                                  │                              │
                                  │  ┌────────────────────────┐  │
                                  │  │ Collection:            │  │
                                  │  │ fashion_catalog        │  │
                                  │  │                        │  │
                                  │  │ ├─ IDs                 │  │
                                  │  │ ├─ Embeddings (384-dim)│  │
                                  │  │ ├─ Documents           │  │
                                  │  │ └─ Metadata            │  │
                                  │  └────────────────────────┘  │
                                  │                              │
                                  │  Storage: ./chroma_db/       │
                                  └──────────┬───────────────────┘
                                             │
                                             │ Populated by
                                             ▼
                                  ┌──────────────────────────────┐
                                  │   EMBEDDING LAYER            │
                                  │   (embedder.py)              │
                                  │                              │
                                  │  ┌────────────────────────┐  │
                                  │  │ • Load Products        │  │
                                  │  │ • Generate Embeddings  │  │
                                  │  │ • Batch Processing     │  │
                                  │  │ • Upsert to ChromaDB   │  │
                                  │  └────────────────────────┘  │
                                  └──────────┬───────────────────┘
                                             │
                                             │ Reads from
                                             ▼
                                  ┌──────────────────────────────┐
                                  │   DATA LAYER                 │
                                  │   (products.json)            │
                                  │                              │
                                  │  ┌────────────────────────┐  │
                                  │  │ Product Catalog        │  │
                                  │  │ ├─ Name                │  │
                                  │  │ ├─ Price               │  │
                                  │  │ ├─ Color               │  │
                                  │  │ ├─ Category            │  │
                                  │  │ ├─ Image URL           │  │
                                  │  │ ├─ Product URL         │  │
                                  │  │ └─ Source              │  │
                                  │  └────────────────────────┘  │
                                  └──────────┬───────────────────┘
                                             │
                                             │ Written by
                                             ▼
                                  ┌──────────────────────────────┐
                                  │   SCRAPING LAYER             │
                                  │   (Playwright + Stealth)     │
                                  │                              │
                                  │  ┌────────────────────────┐  │
                                  │  │ Zara Scraper           │  │
                                  │  │ ├─ T-shirts            │  │
                                  │  │ └─ Trousers            │  │
                                  │  └────────────────────────┘  │
                                  │                              │
                                  │  ┌────────────────────────┐  │
                                  │  │ H&M Scraper            │  │
                                  │  │ ├─ T-shirts            │  │
                                  │  │ └─ Trousers            │  │
                                  │  └────────────────────────┘  │
                                  │                              │
                                  │  Anti-Detection:             │
                                  │  • User-Agent Rotation       │
                                  │  • Random Delays             │
                                  │  • Stealth Mode              │
                                  │  • Incremental Scrolling     │
                                  └──────────┬───────────────────┘
                                             │
                                             │ Scrapes from
                                             ▼
                                  ┌──────────────────────────────┐
                                  │   EXTERNAL SOURCES           │
                                  │                              │
                                  │  • Zara.com                  │
                                  │  • H&M.com                   │
                                  └──────────────────────────────┘
```

## Data Flow

### 1. Scraping Phase (Offline)

```
Zara.com ──┐
           ├──> Playwright ──> products.json
H&M.com  ──┘
```

### 2. Embedding Phase (Offline)

```
products.json ──> SentenceTransformer ──> ChromaDB
                  (all-MiniLM-L6-v2)      (384-dim vectors)
```

### 3. Query Phase (Online)

```
User Query
    │
    ├──> Semantic Cache ──> Cache Hit? ──> Return Cached Response
    │                            │
    │                            └──> Cache Miss
    │                                     │
    └─────────────────────────────────────┘
                                          │
                                          ▼
                                    Query Embedding
                                          │
                                          ▼
                                    ChromaDB Search
                                          │
                                          ▼
                                    Top-K Products
                                          │
                                          ▼
                                    LangChain Agent
                                          │
                                          ▼
                                    GPT-4o-mini
                                          │
                                          ▼
                                    JSON Response
                                          │
                                          ▼
                                    Cache Response
                                          │
                                          ▼
                                    Return to User
```

## Component Interactions

### Scraper → Data

```python
# scraper/zara_scraper.py
products = scrape_category(page, url, "tops")
save_to_json("data/products.json", products)
```

### Data → Embeddings → ChromaDB

```python
# rag/embedder.py
products = load_json("data/products.json")
embeddings = model.encode([p['text'] for p in products])
collection.upsert(ids, embeddings, documents, metadatas)
```

### Query → Retrieval

```python
# rag/retriever.py
query_embedding = model.encode([query])[0]
results = collection.query(query_embeddings=[query_embedding], n_results=5)
return results['metadatas'][0]
```

### Retrieval → Agent → Response

```python
# agent/stylist_agent.py
products = retrieve_products(user_prompt, top_k=5)
prompt = build_prompt(user_prompt, products)
response = llm.invoke(prompt)
return parse_json(response)
```

## Technology Stack Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                       │
│                  FastAPI + Swagger UI                       │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    APPLICATION LAYER                        │
│              LangChain + Custom Agent Logic                 │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    INTELLIGENCE LAYER                       │
│         OpenAI GPT-4o-mini + Sentence Transformers          │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    DATA LAYER                               │
│              ChromaDB + JSON File Storage                   │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    ACQUISITION LAYER                        │
│              Playwright + Stealth Mode                      │
└─────────────────────────────────────────────────────────────┘
```

## Deployment Architecture (Future)

```
                    ┌─────────────────┐
                    │  Load Balancer  │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
        ┌─────────┐    ┌─────────┐    ┌─────────┐
        │ API     │    │ API     │    │ API     │
        │ Server 1│    │ Server 2│    │ Server 3│
        └────┬────┘    └────┬────┘    └────┬────┘
             │              │              │
             └──────────────┼──────────────┘
                            │
              ┌─────────────┼─────────────┐
              │             │             │
              ▼             ▼             ▼
        ┌─────────┐   ┌──────────┐  ┌─────────┐
        │ Redis   │   │ Pinecone │  │ OpenAI  │
        │ Cache   │   │ Vector DB│  │ API     │
        └─────────┘   └──────────┘  └─────────┘
```

## Security Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    AUTHENTICATION                           │
│                  (JWT Tokens - Future)                      │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    RATE LIMITING                            │
│              (FastAPI Middleware - Future)                  │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    INPUT VALIDATION                         │
│                  (Pydantic Models)                          │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    API KEY MANAGEMENT                       │
│                  (.env + Environment)                       │
└─────────────────────────────────────────────────────────────┘
```

## Monitoring & Observability (Future)

```
┌─────────────────────────────────────────────────────────────┐
│                    METRICS                                  │
│              Prometheus + Grafana                           │
│  • Request Rate                                             │
│  • Response Time                                            │
│  • Cache Hit Rate                                           │
│  • Error Rate                                               │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    LOGGING                                  │
│              Structured Logs + ELK Stack                    │
│  • Request/Response Logs                                    │
│  • Error Logs                                               │
│  • Performance Logs                                         │
└─────────────────────────────────────────────────────────────┘
                             │
┌─────────────────────────────────────────────────────────────┐
│                    TRACING                                  │
│              OpenTelemetry + Jaeger                         │
│  • End-to-End Request Tracing                               │
│  • Service Dependencies                                     │
│  • Performance Bottlenecks                                  │
└─────────────────────────────────────────────────────────────┘
```

---

This architecture is designed for:
- **Scalability**: Horizontal scaling of API servers
- **Performance**: Caching and batch processing
- **Reliability**: Retry logic and error handling
- **Maintainability**: Modular design and clear separation of concerns
- **Cost Efficiency**: Semantic caching and local embeddings
