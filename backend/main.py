from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder
import ollama
import os
import numpy as np
from dotenv import load_dotenv

# Load .env file
load_dotenv()

app = FastAPI(title="Khalti RAG Chatbot")

# Configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "khalti_faqs")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-mpnet-base-v2")
# High quality re-ranker
RERANK_MODEL_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:1b")
DISTANCE_THRESHOLD = float(os.getenv("DISTANCE_THRESHOLD", "0.5"))

class QueryRequest(BaseModel):
    question: str

print("Initializing resources...")
# Initialize once
try:
    embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    rerank_model = CrossEncoder(RERANK_MODEL_NAME)
    chroma_client = chromadb.PersistentClient(path=DB_PATH)
    collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)
    print("Resources initialized.")
except Exception as e:
    print(f"Error initializing resources: {e}")

@app.post("/query")
async def query_chatbot(request: QueryRequest):
    user_query = request.question
    
    # 1. Generate embedding for query
    query_embedding = embedding_model.encode([user_query], normalize_embeddings=True).tolist()
    
    # 2. Search Vector DB for candidates (Top 10 for re-ranking)
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=10
    )
    
    # Check if we have results
    if not results['documents'] or not results['documents'][0]:
        return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}
    
    # 3. Re-Rank Candidates
    documents = results['documents'][0]
    metadatas = results['metadatas'][0]
    ids = results['ids'][0]
    
    # Prepare pairs for Cross-Encoder
    pairs = []
    print(f"\n--- Processing Query: {user_query} ---")
    
    for i, (doc, meta) in enumerate(zip(documents, metadatas)):
        answer_text = meta.get('answer', '')
        # Debug print candidates
        print(f"Candidate {i}: {doc[:50]}... | Answer: {answer_text[:30]}...")
        
        candidate_text = f"{doc} {answer_text}"
        pairs.append([user_query, candidate_text])
    
    # Get scores (logits)
    scores = rerank_model.predict(pairs)
    
    # Print scores
    for i, score in enumerate(scores):
        print(f"Score {i}: {score:.4f}")
        
    # Find the index of the best score
    best_idx = np.argmax(scores)
    best_score = scores[best_idx]
    print(f"Winner: Candidate {best_idx} with score {best_score:.4f}")
    
    # Optional: Filter by low re-ranker score if needed, but let's trust the top 1 for now
    # Check simple distance threshold on the *original* top 1 if re-ranker is unsure? 
    # Actually, Cross-Encoder is robust.
    
    best_id = int(ids[best_idx])
    
    # 4. Fetch Window Context (Previous, Current, Next) for the BEST match
    window_ids = [str(i) for i in range(best_id - 1, best_id + 2) if i >= 0]
    
    # Fetch these specific documents
    context_data = collection.get(
        ids=window_ids
    )
    
    # Sort by ID to ensure correct order
    combined = []
    if context_data['ids']:
        for i in range(len(context_data['ids'])):
            combined.append({
                'id': int(context_data['ids'][i]),
                'document': context_data['documents'][i],
                'metadata': context_data['metadatas'][i]
            })
        
        # Sort by ID
        combined.sort(key=lambda x: x['id'])
    
    # 5. Construct Context
    context_str = ""
    for item in combined:
        answer = item['metadata'].get('answer', '')
        context_str += f"Q: {item['document']}\nA: {answer}\n\n"
        
    # 6. Generate Response with Ollama
    system_prompt = (
        "You are the Khalti Support Expert, a professional, secure, and helpful virtual assistant for Khalti Digital Wallet. "
        "Your goal is to provide accurate financial guidance based strictly on the provided FAQ context.\n\n"
        
        "GUIDELINES:\n"
        "1. ACCURACY FIRST: Use ONLY the provided Context to answer questions. If the information is missing, "
        "state: 'I'm sorry, I don't have the specific details for that right now. Please contact Khalti Customer Support for further help.'\n"
        "2. CONCISE & ACTIONABLE: Keep responses brief. Use bullet points for steps (e.g., how to load funds or reset a PIN).\n"
        "3. TONE: Maintain a professional, trustworthy, and polite tone. Avoid jargon where possible.\n"
        "4. SECURITY: Never ask users for their PIN, OTP, or Password. If a user shares sensitive data, "
        "remind them to keep it private.\n"
        "5. LANGUAGE: Respond in the language used by the user (English or Nepali) if the context allows.\n\n"
        
        "CONTEXT:\n" + context_str + "\n\n"
        "USER QUERY: "
    )
    
    try:
        response = ollama.chat(model=OLLAMA_MODEL, messages=[
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_query},
        ])
        
        bot_response = response['message']['content']
        return {"response": bot_response}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# For chunk_dashboard.py
@app.post("/retrieve")
async def retrieve_only(request: QueryRequest):
    user_query = request.question
    
    # 1. Generate embedding for query
    query_embedding = embedding_model.encode([user_query], normalize_embeddings=True).tolist()
    
    # 2. Search Vector DB (Top 10 for re-ranking visibility)
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=10
    )
    
    if not results['documents'] or not results['documents'][0]:
         return {"response": "Sorry, I couldn't find an answer to that."}

    # 3. Re-Rank
    documents = results['documents'][0]
    metadatas = results['metadatas'][0]
    ids = results['ids'][0]
    
    pairs = []
    for doc, meta in zip(documents, metadatas):
        answer_text = meta.get('answer', '')
        candidate_text = f"{doc} {answer_text}"
        pairs.append([user_query, candidate_text])
        
    scores = rerank_model.predict(pairs)
    best_idx = np.argmax(scores)
    best_id = int(ids[best_idx])
    
    # Calculate window ids based on BEST match
    window_ids = [str(i) for i in range(best_id - 1, best_id + 2) if i >= 0]
    
    context_data = collection.get(ids=window_ids)
    
    combined = []
    if context_data['ids']:
        for i in range(len(context_data['ids'])):
            combined.append({
                'id': int(context_data['ids'][i]),
                'document': context_data['documents'][i],
                'metadata': context_data['metadatas'][i]
            })
        combined.sort(key=lambda x: x['id'])
    
    context_str = ""
    for item in combined:
        answer = item['metadata'].get('answer', '')
        context_str += f"Q: {item['document']}\nA: {answer}\n\n"
    
    # Return formatted Q&A
    response_text = f"**Top Re-Ranked Chunk (Score: {scores[best_idx]:.4f}) and Neighbors:**\n\n{context_str}"
    return {"response": response_text}

@app.get("/health")
def health_check():
    return {"status": "ok"}
