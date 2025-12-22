# Project Tools and Technologies

## Data Source
- **Data**: `khalti_faqs` (Sourced from `data/khalti_faqs.csv`)

## AI & ML Pipeline
- **Embedding Model**: `sentence-transformers/all-mpnet-base-v2`
    - *Configuration*: L2 Normalized Embeddings
    - *Distance Metric*: Cosine Similarity
- **Re-Ranking Model**: `cross-encoder/ms-marco-MiniLM-L-6-v2` (Cross-Encoder)
    - *Strategy*: Two-Stage Retrieval (Top 30 Vector Search -> Re-Ranked by Question+Answer)
- **LLM Model**: `gemma3:1b` (via Ollama)

## Backend Stack
- **Framework**: FastAPI
- **Vector Database**: ChromaDB
- **Language**: Python 3.10+
- **Key Libraries**: `sentence-transformers`, `chromadb`, `ollama`

## Frontend Stack
- **Framework**: Streamlit
- **Features**: Real-time Chat, CSV History Download
