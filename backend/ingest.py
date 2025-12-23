import pandas as pd
import chromadb
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv
from collections import defaultdict


load_dotenv()

# Configuration
DATA_PATH = "../data/faq_combined.xlsx"
DB_PATH = "./chroma_db"
COLLECTION_NAME = os.getenv("COLLECTION_NAME")
MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME")

def ingest_data():
    print("Loading data...")
    if not os.path.exists(DATA_PATH):
        print(f"Error: Data file not found at {DATA_PATH}")
        return

    df = pd.read_excel(DATA_PATH)
    
    # Clean data
    df = df.dropna(subset=['question', 'answer'])
    
    # Prepare documents, metadata, and ids
    documents = [f"{row['question']} {row['answer']}" for _, row in df.iterrows()]
    metadatas = [{'topic': row['topic'], 'answer': row['answer']} for _, row in df.iterrows()]
    ids = [str(i) for i in range(len(df))]

    print(f"Loading embedding model: {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    json_embeddings = model.encode(documents, normalize_embeddings=True).tolist()

    print("Initializing ChromaDB...")
    client = chromadb.PersistentClient(path=DB_PATH)
    collection = client.get_or_create_collection(name=COLLECTION_NAME)

    print(f"Adding {len(documents)} documents to collection...")
    collection.add(
        embeddings=json_embeddings,
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    print("Ingestion complete!")

    # Fetch only the first row INCLUDING embeddings
    print("\n=== VISUALIZING FIRST ROW IN CHROMADB ===")
    results = collection.get(ids=[ids[0]], include=["documents", "metadatas", "embeddings"])
    
    print(f"ID: {results['ids'][0]}")
    print(f"Document (Content): {results['documents'][0]}")
    print(f"Metadata: {results['metadatas'][0]}")
    
    embedding_vector = results['embeddings'][0]
    print(f"Embedding (Vector): [list of {len(embedding_vector)} numbers]")
    print(f"First 5 numbers: {embedding_vector[:5]}")
    print("===========================================")


if __name__ == "__main__":
    # Ensure script is run from backend directory or handle paths correctly
    # Adjusted paths to relative to this script location if run from root
    if not os.path.exists(DATA_PATH):
        # Try absolute path or adjustment
        DATA_PATH = "data/faq_combined.xlsx"
        DB_PATH = "backend/chroma_db"
        
    ingest_data()




 # # Initialize a dictionary to group questions and answers by topic
    # topic_groups = defaultdict(list)

    # # Group questions and answers by topic
    # for _, row in df.iterrows():
    #     topic = row['topic']
    #     question = row['question']
    #     answer = row['answer']
    #     # Combine question and answer for the same topic
    #     topic_groups[topic].append((question, answer))

    # # Create documents for each topic (by combining all Q&A for the topic)
    # documents = []
    # metadatas = []
    # ids = []

    # for topic, qna_pairs in topic_groups.items():
    #     # Join all Q&A pairs for this topic into one document
    #     document = " ".join([f"Q: {q} A: {a}" for q, a in qna_pairs])
    #     documents.append(document)
        
    #     # Add metadata containing topic, question, and answer for each Q&A pair
    #     for question, answer in qna_pairs:
    #         metadatas.append({'topic': topic, 'question': question, 'answer': answer})
        
    #     # Add an ID for each document (based on the number of topics)
    #     ids.append(str(len(ids)))

    # # Print the top 2 documents to check the format
    # print("Top 2 Documents:")
    # for i in range(min(2, len(documents))):
    #     print(f"Document {i+1}: {documents[i]}")
    #     print()