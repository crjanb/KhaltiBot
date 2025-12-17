from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import chromadb
from sentence_transformers import SentenceTransformer
import ollama
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

app = FastAPI(title="Khalti RAG Chatbot")

# Configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "khalti_faqs")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-mpnet-base-v2")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:1b")
DISTANCE_THRESHOLD = float(os.getenv("DISTANCE_THRESHOLD", "1.6"))

# Chroma default is L2 (Euclidean). 
# For L2, 0 is identical.
# Since we haven't seen the distances yet, I'll set a reasonable loose threshold and refine in verification.
# Actually, let's just retrieve and if the distance is too large, we trigger fallback.

class QueryRequest(BaseModel):
    question: str

print("Initializing resources...")
# Initialize once
try:
    embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    chroma_client = chromadb.PersistentClient(path=DB_PATH)
    collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)
    print("Resources initialized.")
except Exception as e:
    print(f"Error initializing resources: {e}")

@app.post("/query")
async def query_chatbot(request: QueryRequest):
    user_query = request.question
    
    # 1. Generate embedding for query
    query_embedding = embedding_model.encode([user_query]).tolist()
    
    # 2. Search Vector DB for relevent chunk (top 1)
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=1
    )
    
    # Check if we have results
    if not results['documents'] or not results['documents'][0]:
        return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}
    
    # Check distance
    if results['distances'] and results['distances'][0]:
        closest_distance = results['distances'][0][0]
        if closest_distance > DISTANCE_THRESHOLD:
             return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}

    # Get the ID of the best match
    best_id = int(results['ids'][0][0])
    
    # Calculate window IDs (Previous, Current, Next)
    # IDs are 0, 1, 2... so we check >= 0
    window_ids = [str(i) for i in range(best_id - 1, best_id + 2) if i >= 0]
    
    # Fetch these specific documents
    context_data = collection.get(
        ids=window_ids
    )
    
    # Sort by ID to ensure correct order
    # Context data lists are not guaranteed to be in order of 'ids' param, so we zip and sort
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
    
    # 3. Construct Context
    context_str = ""
    for item in combined:
        answer = item['metadata'].get('answer', '')
        context_str += f"Q: {item['document']}\nA: {answer}\n\n"
        
    # 4. Generate Response with Ollama
    system_prompt = (
        "You are a helpful customer support assistant for Khalti Digital Wallet. "
        "Use the following FAQ context to answer the user's question. "
        "If the answer is not in the context, say you don't know, but the fallback logic might handle it separately. "
        "Keep the answer concise and helpful."
        "\n\nContext:\n" + context_str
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
    
    # # 1. Generate embedding
    # query_embedding = embedding_model.encode([user_query]).tolist()
    
    # # 2. Query Vector DB (Top 1 only)
    # results = collection.query(
    #     query_embeddings=query_embedding,
    #     n_results=1
    # )
    
    # # Check checks
    # if not results['documents'] or not results['documents'][0]:
    #     return {"response": "No relevant data found."}
        
    # documents = results['documents'][0]
    # metadatas = results['metadatas'][0]
    # distances = results['distances'][0] if results['distances'] else [0]
    
    # # Check distance (reuse threshold logic if desired, or return anyway)
    # # The user asked for "top similar chunk generated by retriever", implying they want to see what it finds.
    # # I will still apply the threshold to avoid showing complete garbage, or maybe label it.
    
    # if distances[0] > 1.5:
    #     return {"response": "No relevant data found (distance too high)."}

    # # Construct the chunk text
    # top_doc = documents[0]
    # top_answer = metadatas[0].get('answer', '')

    # # Return formatted Q&A
    # response_text = f"**Top Retrieved Chunk**\n\n**Question:** {top_doc}\n**Answer:** {top_answer}\n\n*(Distance: {distances[0]:.4f})*"
    # return {"response": response_text}

    # 1. Generate embedding for query
    query_embedding = embedding_model.encode([user_query]).tolist()
    
    # 2. Search Vector DB for relevent chunk (top 1)
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=1
    )
    
    # Check if we have results
    if not results['documents'] or not results['documents'][0]:
        return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}
    
    # Check distance
    if results['distances'] and results['distances'][0]:
        closest_distance = results['distances'][0][0]
        if closest_distance > DISTANCE_THRESHOLD:
             return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}

    # Get the ID of the best match
    best_id = int(results['ids'][0][0])
    
    # Calculate window IDs (Previous, Current, Next)
    # IDs are 0, 1, 2... so we check >= 0
    window_ids = [str(i) for i in range(best_id - 1, best_id + 2) if i >= 0]
    
    # Fetch these specific documents
    context_data = collection.get(
        ids=window_ids
    )
    
    # Sort by ID to ensure correct order
    # Context data lists are not guaranteed to be in order of 'ids' param, so we zip and sort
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
    
    # 3. Construct Context
    context_str = ""
    for item in combined:
        answer = item['metadata'].get('answer', '')
        context_str += f"Q: {item['document']}\nA: {answer}\n\n"
    
    # Return formatted Q&A
    # Return formatted Q&A
    response_text = f"**Top Retrieved Chunk and id +- 1 chunks:**\n\n{context_str}"
    return {"response": response_text}

@app.get("/health")
def health_check():
    return {"status": "ok"}
