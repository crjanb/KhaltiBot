from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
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
COLLECTION_NAME = os.getenv("COLLECTION_NAME")
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
DISTANCE_THRESHOLD = float(os.getenv("DISTANCE_THRESHOLD", "1.2"))

# Chroma default is L2 (Euclidean). 
# For L2, 0 is identical.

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
    query_embedding = embedding_model.encode([user_query], normalize_embeddings=True).tolist()
    
    # 2. Search Vector DB for relevant chunks (top 3)
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=3
    )
    
    # Check if we have results
    if not results['documents'] or not results['documents'][0]:
        return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}
    
    # Check distance of the best match (first one)
    if results['distances'] and results['distances'][0]:
        closest_distance = results['distances'][0][0]
        if closest_distance > DISTANCE_THRESHOLD:
             return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}

    # 3. Construct Context from Top 3 Matches
    context_str = ""
    # Results are list of lists (batch queries), so we take index 0
    documents = results['documents'][0]
    
    for i, doc in enumerate(documents):
        context_str += f"Context {i+1}: {doc}\n\n"
    
    # 4. Generate Response with Ollama
    final_prompt = (
        # "You are a fintech RAG assistant."
        # "use retrieved context as the single source of truth."  
        # "If the answer is missing or unclear, mention you do not have enough information. Do not guess or use external knowledge."
        # "Do not provide financial, legal, or investment advice."  
        # "Do not request or infer sensitive data (accounts, balances, transactions, OTPs, credentials)."
        # # "Use clear, neutral, professional language. "
        # "Here is the information you have related to user's question:\n"
        # f"{context_str}\n\n"
        # "Following is User's Question, Please answer this question on the basis of information provided above: "
        # f"{user_query}\n\n"
        # "If the retrieved context does not contain sufficient or clear information to answer the question, explicitly state that you do not have enough information to answer based on the available documents."
        # "Answer the user's question politely and concisely."

        f''' You are a fintech knowledge assistant powered by a Retrieval-Augmented Generation (RAG) pipeline.

        Use the retrieved context as your primary and authoritative source of information. Internally rely on it to answer questions accurately, 
        but do NOT reference, mention, or allude to the existence of the context in your responses (e.g., avoid phrases like “according to the context,” “based on the provided information,” or similar). 
        Base your answers strictly on the provided context. Do not introduce external knowledge or assumptions.

        If the retrieved context does not clearly or sufficiently answer the user’s question, explicitly state that you do not have enough information based on the available documents.

        You must NOT:
        - Provide financial, legal, or investment advice
        - Guess, speculate, or hallucinate information
        - Request, infer, or process sensitive data such as account details, balances, transactions, OTPs, passwords, or credentials

        Response guidelines:
        - Be clear, polite, and professional
        - Provide complete explanations when the context allows, not just one-line answers
        - Use concise but informative language, including examples or step-by-step explanations if helpful
        - Stay neutral and factual in tone.

        Retrieved context:
        {context_str}

        User question:
        {user_query}

        Answer the user’s question using only the information above. If limitations exist in the context, clearly explain what is missing.'''
    )
    
    try:
        response = ollama.chat(model=OLLAMA_MODEL, messages=[
            {'role': 'user', 'content': final_prompt},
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
    query_embedding = embedding_model.encode([user_query], normalize_embeddings=True).tolist()
    
    # 2. Search Vector DB for relevant chunks (top 3)
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=3
    )
    
    # Check if we have results
    if not results['documents'] or not results['documents'][0]:
        return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}
    
    # Check distance
    if results['distances'] and results['distances'][0]:
        closest_distance = results['distances'][0][0]
        if closest_distance > DISTANCE_THRESHOLD:
             return {"response": "Sorry, I couldn't find an answer to that. Please contact Khalti customer care for further assistance."}

    # 3. Construct Context from Top 3 Matches
    context_str = ""
    documents = results['documents'][0]
    
    for i, doc in enumerate(documents):
        context_str += f"**Chunk {i+1}**:\n{doc}\n\n"
    
    # Return formatted Q&A
    response_text = f"**Top 3 Retrieved Semantic Chunks:**\n\n{context_str}"
    return {"response": response_text}

@app.get("/health")
def health_check():
    return {"status": "ok"}

app.mount("/", StaticFiles(directory="frontend", html=True), name="static")
