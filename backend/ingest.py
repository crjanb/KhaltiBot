import pandas as pd
import chromadb
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
DATA_PATH = "../data/khalti_faqs.csv"
DB_PATH = "./chroma_db"
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "khalti_faqs")
MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-mpnet-base-v2")

def ingest_data():
    print("Loading data...")
    if not os.path.exists(DATA_PATH):
        print(f"Error: Data file not found at {DATA_PATH}")
        return

    df = pd.read_csv(DATA_PATH)
    
    # Clean data
    df = df.dropna(subset=['question', 'answer'])
    
    # Prepare documents, metadata, and ids
    documents = df['question'].tolist()
    metadatas = [{'topic': row['topic'], 'answer': row['answer']} for _, row in df.iterrows()]
    ids = [str(i) for i in range(len(df))]

    print(f"Loading embedding model: {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    # L2 Normalization enabled explicitly
    json_embeddings = model.encode(documents, normalize_embeddings=True).tolist()

    print("Initializing ChromaDB...")
    client = chromadb.PersistentClient(path=DB_PATH)
    
    # Delete existing collection to reset distance metric if needed, or if modifying schema
    try:
        client.delete_collection(name=COLLECTION_NAME)
        print(f"Deleted existing collection '{COLLECTION_NAME}' to ensure clean state.")
    except Exception:
        pass # Collection didn't exist

    # Create with Cosine distance
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    print(f"Adding {len(documents)} documents to collection...")
    collection.add(
        embeddings=json_embeddings,
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    print("Ingestion complete!")

if __name__ == "__main__":
    # Ensure script is run from backend directory or handle paths correctly
    # Adjusted paths to relative to this script location if run from root
    if not os.path.exists(DATA_PATH):
        # Try absolute path or adjustment
        DATA_PATH = "data/khalti_faqs.csv"
        DB_PATH = "backend/chroma_db"
        
    ingest_data()
