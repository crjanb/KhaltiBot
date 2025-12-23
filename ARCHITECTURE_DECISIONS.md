# Architecture Decisions & Rationale

This document outlines the technical choices made for the Khalti RAG Chatbot and the reasoning behind them.

## 1. Embedding Model
**Choice:** `sentence-transformers/all-mpnet-base-v2`
**Reasoning:**
- **Performance:** It acts as a "Gold Standard" for semantic search, consistently ranking in the top tier of the MTEB (Massive Text Embedding Benchmark) for sentence similarity.
- **Normalization:** It is designed to work well with cosine similarity and euclidean distance. We explicitly enabled `normalize_embeddings=True` to ensure all vectors have unit length, making distance thresholding consistent.
- **Dimension:** Output dimension of 768 captures rich semantic nuance without being excessively heavy like larger LLM embeddings.

## 2. Large Language Model (LLM)
**Choice:** `gemma3:1b` (via Ollama)
**Reasoning:**
- **Efficiency:** A 1-billion parameter model is extremely lightweight and fast, making it suitable for local execution on standard hardware.
- **Competence:** despite its size, Gemma 3 demonstrates strong instruction-following capabilities for RAG tasks compared to older small models.
- **Local Privacy:** Running locally via Ollama ensures no customer data leaves the premise during inference.

## 3. Vector Database
**Choice:** `ChromaDB`
**Reasoning:**
- **Simplicity:** It is a lightweight, embedded database that requires no separate server setup (unlike Milvus or Weaviate), perfect for this scale.
- **Integration:** Has excellent native support for python and `sentence-transformers`.
- **Functionality:** Supports persistent storage on disk easily.

## 4. Similarity Searching Mechanism
**Choice:** `L2 (Euclidean) Distance` with Semantic Search (Top-3)
**Reasoning:**
- **Why Semantic?** Traditional keyword search fails when users use synonyms (e.g., "money stuck" vs "pending transaction"). Semantic search understands the *meaning*.
- **Why Top-3?** Retrieving a single chunk (Top-1) often misses context if the answer is slit across multiple FAQs. Retrieving Top-3 ensures the LLM has a broader context window to synthesize a complete answer.
- **Why L2?** ChromaDB's default. With normalized vectors, L2 distance is mathematically equivalent to ranking by Cosine Similarity.

## 5. Distance Threshold
**Choice:** `1.2`
**Reasoning:**
- **Range:** Since we use normalized vectors, L2 distance ranges from `0.0` (identical) to `2.0` (opposites).
- **The Sweet Spot:** 
    - `< 0.5`: Extremely strict (exact wording matches).
    - `1.0 - 1.2`: Allows for natural language variation (typos, different phrasing) while keeping the topic relevant.
    - `> 1.2`: Starts accepting irrelevant topics.
- **Decision:** Set to **1.2** to be permissive enough for user queries while preventing "hallucinations" on completely unrelated questions.

## 6. Prompt Engineering Strategy
**Choice:** Single Source of Truth Instruction
**Reasoning:**
- We explicitly instruct the LLM: *"Answer only using the retrieved context... If the answer is missing... say you do not have enough information."*
- This reduces hallucinations by constraining the model to the provided facts (the chunks) rather than its pre-trained knowledge base.
