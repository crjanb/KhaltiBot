# Khalti RAG Chatbot

A customer support chatbot for Khalti Digital Wallet using RAG (Retrieval Augmented Generation).

## Prerequisites
- **Python 3.10+** installed.
- **Ollama** installed and running on your machine.
- Pull the LLM model: `ollama pull gemma3:1b`

## Step-by-Step Run Instructions

### 1. Environment Setup
Create and activate a virtual environment, then install dependencies.

```powershell
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration
Ensure you have a `.env` file in the root directory. You can copy the structure from the provided documentation or use defaults.

### 3. Ingest Data
Process the FAQ data and store it in the vector database (ChromaDB).

```powershell
cd backend
python ingest.py
cd ..
```

### 4. Run the Backend (API)
Start the FastAPI server. Keep this terminal open.

```powershell
# From the root directory
python -m uvicorn backend.main:app --reload
```
*Server will start at `http://localhost:8000`*

### 5. Run the Frontend (UI)
Open a **new terminal**, activate the environment, and start the Streamlit app.

```powershell
# Activate environment first
.\venv\Scripts\activate

cd frontend
streamlit run app.py
```
*Access the chatbot at `http://localhost:8501`*

---

## Docker Run (Alternative)
You can also run the entire stack using Docker.

```powershell
docker-compose up --build
```
