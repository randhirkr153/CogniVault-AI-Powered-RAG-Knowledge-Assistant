import os
import requests
import chromadb
import re
from typing import List, Dict, Any

CHROMA_PATH = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db"))

# Lazy loading of embedding model to avoid startup delays
_embedding_model = None

def get_embedding_model():
    """Lazily load and cache the sentence-transformers model."""
    global _embedding_model
    if _embedding_model is None:
        # Import inside function to allow fastapi startup without waiting
        from sentence_transformers import SentenceTransformer
        # all-MiniLM-L6-v2 is 90MB, fast, and highly accurate for English text
        _embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    return _embedding_model

def get_chroma_client():
    """Initialize and return the persistent ChromaDB client."""
    os.makedirs(CHROMA_PATH, exist_ok=True)
    return chromadb.PersistentClient(path=CHROMA_PATH)

def get_collection():
    """Get or create the ChromaDB collection for documents."""
    client = get_chroma_client()
    return client.get_or_create_collection(name="local_ai_documents")

def add_document_chunks(chunks: List[str], doc_id: int, user_id: int, file_name: str):
    """Generate embeddings and store text chunks in ChromaDB."""
    collection = get_collection()
    model = get_embedding_model()
    
    # Generate embeddings
    embeddings = model.encode(chunks).tolist()
    
    # Prepare metadata and IDs
    ids = [f"doc_{doc_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "document_id": doc_id,
            "user_id": user_id,
            "chunk_index": i,
            "source": file_name
        }
        for i in range(len(chunks))
    ]
    
    # Add to collection
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=metadatas
    )

def delete_document_vectors(doc_id: int, user_id: int):
    """Delete all vector embeddings associated with a document."""
    collection = get_collection()
    # Delete by filtering on user_id and document_id metadata
    collection.delete(
        where={
            "$and": [
                {"document_id": {"$eq": doc_id}},
                {"user_id": {"$eq": user_id}}
            ]
        }
    )

def retrieve_context(query: str, user_id: int, k: int = 4) -> List[Dict[str, Any]]:
    """Retrieve top k relevant chunks from ChromaDB for the user."""
    collection = get_collection()
    model = get_embedding_model()
    
    # Generate query embedding
    query_vector = model.encode(query).tolist()
    
    # Perform semantic query with user_id filter
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=k,
        where={"user_id": user_id}
    )
    
    retrieved = []
    if not results or not results["documents"] or len(results["documents"][0]) == 0:
        return retrieved
        
    for i in range(len(results["documents"][0])):
        retrieved.append({
            "content": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i] if "distances" in results else None
        })
        
    return retrieved

def check_ollama_status(url: str = "http://localhost:11434") -> Dict[str, Any]:
    """Check if local Ollama is running and query available models."""
    try:
        # Check base health endpoint
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            # Try to get list of downloaded models
            try:
                models_response = requests.get(f"{url}/api/tags", timeout=2)
                if models_response.status_code == 200:
                    models_data = models_response.json()
                    models = [m["name"] for m in models_data.get("models", [])]
                    return {
                        "online": True, 
                        "models": models, 
                        "selected_model": models[0] if models else "None (Please run `ollama pull llama3` or `mistral`)"
                    }
            except Exception:
                pass
            return {"online": True, "models": [], "selected_model": "None (No models found)"}
    except Exception:
        pass
    return {"online": False, "models": [], "selected_model": None}

def query_llm_rag(query: str, context_chunks: List[Dict[str, Any]], user_id: int) -> Dict[str, Any]:
    """
    Run RAG prompt: Retrieve context, build prompt, feed to local Ollama.
    Falls back to intelligent extraction summary if Ollama is offline.
    """
    ollama_url = "http://localhost:11434"
    status = check_ollama_status(ollama_url)
    
    # Format sources for response payload
    sources = []
    for chunk in context_chunks:
        meta = chunk["metadata"]
        sources.append({
            "source": meta.get("source", "Unknown"),
            "content": chunk["content"],
            "chunk_index": meta.get("chunk_index", 0)
        })
        
    if not context_chunks:
        # No documents uploaded yet
        if status["online"]:
            response_text = "I don't have any uploaded documents or website data to reference yet. Please upload a PDF/Word document or ingest a website URL using the sidebar so I can help answer your questions!"
        else:
            response_text = "I don't have any uploaded documents or website data to reference yet. Please upload a PDF/Word document or ingest a website URL using the sidebar so I can help answer your questions!\n\n*(Also, note that Ollama is currently offline.)*"
        return {
            "response": response_text,
            "sources": [],
            "ollama_active": status["online"]
        }

    # Format context string
    context_str = "\n\n".join([
        f"--- Source: {c['metadata'].get('source', 'Unknown')} (Chunk {c['metadata'].get('chunk_index', 0)}) ---\n{c['content']}"
        for c in context_chunks
    ])
    
    prompt = f"""You are a helpful and precise assistant. Answer the user's question based strictly on the provided context. If the context does not contain the answer, say "I cannot find the answer in the uploaded documents."
    
Context:
{context_str}

Question: {query}
Answer:"""

    if status["online"] and status["models"]:
        # Select first available model or default to 'llama3' or 'mistral'
        selected_model = status["selected_model"]
        # If the model is an alias or raw name, check if it's there
        # Let's use the actual selected model from tags
        model_name = selected_model.split(":")[0] if ":" in selected_model else selected_model
        
        try:
            response = requests.post(
                f"{ollama_url}/api/generate",
                json={
                    "model": selected_model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=30
            )
            if response.status_code == 200:
                result = response.json()
                return {
                    "response": result.get("response", "No response text generated.").strip(),
                    "sources": sources,
                    "ollama_active": True
                }
        except Exception as e:
            # Fall back to simulation if request crashes
            pass

    # --- SIMULATION MODE FALLBACK ---
    # Build a beautiful, structured answer summarizing the context and listing sources
    simulated_response = (
        "💡 **[System Info: Running in Offline/Simulated Mode]**\n"
        "Ollama is not running locally, or no model was found. However, I have retrieved the most relevant "
        "passages from your uploaded documents using semantic search:\n\n"
    )
    
    # Try a simple extractive answer
    # We will look for sentences in the context that match words from the query
    query_words = set(re.findall(r'\w+', query.lower())) - {'what', 'is', 'the', 'and', 'a', 'of', 'in', 'to', 'for', 'on', 'with', 'at', 'by', 'an', 'are', 'was', 'were', 'it', 'its', 'their', 'them', 'they', 'you', 'your', 'my', 'me', 'how', 'why', 'where', 'when', 'who'}
    
    extractive_bullets = []
    
    for c in context_chunks:
        # Split chunk into sentences
        sentences = re.split(r'(?<=[.!?]) +', c["content"])
        source_name = c["metadata"].get("source", "Unknown Document")
        
        # Rank sentences by word overlap with query
        best_sentences = []
        for sentence in sentences:
            sentence_words = set(re.findall(r'\w+', sentence.lower()))
            overlap = len(query_words.intersection(sentence_words))
            if overlap > 0:
                best_sentences.append((overlap, sentence))
                
        # Sort sentences by relevance
        best_sentences.sort(key=lambda x: x[0], reverse=True)
        
        # Take top 2 sentences that contain query terms
        for score, sentence in best_sentences[:2]:
            cleaned_s = sentence.strip().replace('\n', ' ')
            bullet = f"- **From {source_name}:** \"... {cleaned_s} ...\""
            if bullet not in extractive_bullets:
                extractive_bullets.append(bullet)

    if extractive_bullets:
        simulated_response += "### Relevant Highlights:\n"
        simulated_response += "\n".join(extractive_bullets) + "\n\n"
    else:
        simulated_response += "### Relevant Snippets:\n"
        for i, c in enumerate(context_chunks):
            snippet = c["content"][:250].replace('\n', ' ') + "..."
            simulated_response += f"**{i+1}. {c['metadata'].get('source')}**: *\"{snippet}\"*\n"
        simulated_response += "\n"
        
    simulated_response += (
        "---\n"
        "🛠️ **To enable AI-synthesized responses:**\n"
        "1. Download and install [Ollama](https://ollama.com).\n"
        "2. Run a model in your terminal: `ollama run llama3` (or `ollama run mistral`).\n"
        "3. Keep the Ollama application running in the background and refresh this page!"
    )
    
    return {
        "response": simulated_response,
        "sources": sources,
        "ollama_active": False
    }
