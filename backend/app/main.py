import os
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from typing import List

from .database import init_db, get_db_conn, DB_PATH
from .models import (
    UserRegister, UserLogin, Token, DocumentResponse, 
    WebsiteIngestRequest, ChatQuery, ChatResponse, 
    ChatHistoryResponse, HealthResponse, AdminStatsResponse
)
from .auth import (
    hash_password, verify_password, create_access_token, 
    get_current_user
)
from .documents import (
    extract_text_from_pdf, extract_text_from_docx, 
    extract_text_from_url, split_text
)
from .rag import (
    add_document_chunks, delete_document_vectors, 
    retrieve_context, query_llm_rag, check_ollama_status, 
    get_collection
)

app = FastAPI(
    title="Local AI Document Assistant API",
    description="RAG-Based Knowledge Retrieval System Backend",
    version="1.0.0"
)

# Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database at startup
@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/api/health", response_model=HealthResponse)
def health_check():
    """System health check including DB, ChromaDB, and Ollama status."""
    # Check SQLite DB
    db_status = "Healthy"
    try:
        with get_db_conn() as conn:
            conn.execute("SELECT 1")
    except Exception as e:
        db_status = f"Unhealthy: {str(e)}"
        
    # Check Vector DB
    vector_status = "Healthy"
    try:
        collection = get_collection()
        collection.count()
    except Exception as e:
        vector_status = f"Unhealthy: {str(e)}"
        
    # Check Ollama
    ollama_info = check_ollama_status()
    ollama_status = "Online" if ollama_info["online"] else "Offline"
    
    return HealthResponse(
        status="Healthy" if db_status == "Healthy" and "Unhealthy" not in vector_status else "Degraded",
        database=db_status,
        vector_db=vector_status,
        ollama=ollama_status,
        ollama_model=ollama_info["selected_model"]
    )

# --- AUTHENTICATION ENDPOINTS ---

@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(user_data: UserRegister):
    """Register a new user in the database."""
    hashed = hash_password(user_data.password)
    with get_db_conn() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (user_data.name, user_data.email.lower(), hashed)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already registered"
            )
    return {"message": "User registered successfully"}

# Support JSON body login (Streamlit frontend)
@app.post("/api/auth/login", response_model=Token)
def login_user(user_credentials: UserLogin):
    """Authenticate user and return a JWT access token."""
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, name, email, password_hash FROM users WHERE email = ?", (user_credentials.email.lower(),))
        user = cursor.fetchone()
        
    if not user or not verify_password(user_credentials.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    token = create_access_token(data={"sub": user["email"], "user_id": user["user_id"]})
    return Token(
        access_token=token,
        token_type="bearer",
        user_id=user["user_id"],
        name=user["name"],
        email=user["email"]
    )

# Support Swagger OAuth2 Form login
@app.post("/token", response_model=Token)
def login_oauth_form(form_data: OAuth2PasswordRequestForm = Depends()):
    """OAuth2 compatible token login for Swagger UI."""
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT user_id, name, email, password_hash FROM users WHERE email = ?", (form_data.username.lower(),))
        user = cursor.fetchone()
        
    if not user or not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    token = create_access_token(data={"sub": user["email"], "user_id": user["user_id"]})
    return Token(
        access_token=token,
        token_type="bearer",
        user_id=user["user_id"],
        name=user["name"],
        email=user["email"]
    )

# --- DOCUMENT ENDPOINTS ---

@app.post("/api/documents/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """Upload PDF or DOCX document, chunk it, index it in ChromaDB."""
    filename = file.filename
    if not filename.endswith(('.pdf', '.docx')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only PDF and DOCX are allowed."
        )
        
    # Read file content
    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024: # 10MB limit
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the 10MB limit."
        )
        
    file_type = "pdf" if filename.endswith('.pdf') else "docx"
    
    # Extract text based on file type
    try:
        if file_type == "pdf":
            text = extract_text_from_pdf(contents)
        else:
            text = extract_text_from_docx(contents)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract text from document: {str(e)}"
        )
        
    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded document contains no readable text."
        )
        
    # Split text into chunks
    chunks = split_text(text)
    
    # Save document metadata in SQLite
    upload_date = datetime.now().isoformat()
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO documents (user_id, file_name, file_type, upload_date) VALUES (?, ?, ?, ?)",
            (current_user["user_id"], filename, file_type, upload_date)
        )
        doc_id = cursor.lastrowid
        conn.commit()
        
    # Generate embeddings and add to ChromaDB vector store
    try:
        add_document_chunks(chunks, doc_id, current_user["user_id"], filename)
    except Exception as e:
        # Rollback SQLite insertion on ChromaDB failure
        with get_db_conn() as conn:
            conn.execute("DELETE FROM documents WHERE document_id = ?", (doc_id,))
            conn.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate embeddings / store vectors: {str(e)}"
        )
        
    return DocumentResponse(
        document_id=doc_id,
        user_id=current_user["user_id"],
        file_name=filename,
        file_type=file_type,
        upload_date=upload_date
    )

@app.post("/api/documents/website", response_model=DocumentResponse)
def ingest_website(
    payload: WebsiteIngestRequest,
    current_user: dict = Depends(get_current_user)
):
    """Crawl a website URL, extract its text, chunk it, and index it in ChromaDB."""
    url = payload.url.strip()
    if not url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid URL format. Must start with http:// or https://"
        )
        
    try:
        text = extract_text_from_url(url)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The web page contains no readable text."
        )
        
    chunks = split_text(text)
    
    # Save document metadata in SQLite
    upload_date = datetime.now().isoformat()
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO documents (user_id, file_name, file_type, upload_date) VALUES (?, ?, ?, ?)",
            (current_user["user_id"], url, "website", upload_date)
        )
        doc_id = cursor.lastrowid
        conn.commit()
        
    # Index chunks in ChromaDB
    try:
        add_document_chunks(chunks, doc_id, current_user["user_id"], url)
    except Exception as e:
        # Rollback SQLite on ChromaDB failure
        with get_db_conn() as conn:
            conn.execute("DELETE FROM documents WHERE document_id = ?", (doc_id,))
            conn.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate embeddings / store vectors: {str(e)}"
        )
        
    return DocumentResponse(
        document_id=doc_id,
        user_id=current_user["user_id"],
        file_name=url,
        file_type="website",
        upload_date=upload_date
    )

@app.get("/api/documents", response_model=List[DocumentResponse])
def get_user_documents(current_user: dict = Depends(get_current_user)):
    """Retrieve all uploaded documents/websites metadata for the current user."""
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT document_id, user_id, file_name, file_type, upload_date FROM documents WHERE user_id = ? ORDER BY document_id DESC",
            (current_user["user_id"],)
        )
        docs = cursor.fetchall()
        return [dict(doc) for doc in docs]

@app.delete("/api/documents/{id}")
def delete_document(
    id: int,
    current_user: dict = Depends(get_current_user)
):
    """Delete a document metadata from SQLite and its corresponding vectors from ChromaDB."""
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT document_id, file_name FROM documents WHERE document_id = ? AND user_id = ?",
            (id, current_user["user_id"])
        )
        doc = cursor.fetchone()
        
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found or access denied"
            )
            
        # Delete from SQLite
        cursor.execute("DELETE FROM documents WHERE document_id = ?", (id,))
        conn.commit()
        
    # Delete from ChromaDB
    try:
        delete_document_vectors(id, current_user["user_id"])
    except Exception as e:
        # Log vector db deletion error, but don't crash since metadata is already removed
        print(f"ChromaDB deletion failed for doc {id}: {str(e)}")
        
    return {"message": "Document and indexing vectors deleted successfully"}

# --- CHAT & RAG ENDPOINTS ---

@app.post("/api/chat/query", response_model=ChatResponse)
def query_rag(
    chat_query: ChatQuery,
    current_user: dict = Depends(get_current_user)
):
    """Semantic search retrieved passages and query LLM (RAG). Stores chat in history."""
    query = chat_query.query.strip()
    if not query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query cannot be empty"
        )
        
    # Retrieve top 4 context chunks
    context_chunks = retrieve_context(query, current_user["user_id"], k=4)
    
    # Query LLM (or Simulated Fallback)
    rag_result = query_llm_rag(query, context_chunks, current_user["user_id"])
    
    # Store interaction in SQLite chat history
    timestamp = datetime.now().isoformat()
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_history (user_id, query, response, timestamp) VALUES (?, ?, ?, ?)",
            (current_user["user_id"], query, rag_result["response"], timestamp)
        )
        conn.commit()
        
    return ChatResponse(
        response=rag_result["response"],
        sources=rag_result["sources"],
        ollama_active=rag_result["ollama_active"]
    )

@app.get("/api/chat/history", response_model=List[ChatHistoryResponse])
def get_chat_history(current_user: dict = Depends(get_current_user)):
    """Retrieve chat history for the logged-in user."""
    with get_db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT chat_id, user_id, query, response, timestamp FROM chat_history WHERE user_id = ? ORDER BY chat_id ASC",
            (current_user["user_id"],)
        )
        history = cursor.fetchall()
        return [dict(item) for item in history]

# --- ADMIN MONITORING ENDPOINTS ---

@app.get("/api/admin/stats", response_model=AdminStatsResponse)
def get_admin_stats(current_user: dict = Depends(get_current_user)):
    """System analytics endpoint for file uploads, DB size, and activity."""
    total_users = 0
    total_documents = 0
    total_chat_messages = 0
    
    with get_db_conn() as conn:
        cursor = conn.cursor()
        
        # User count
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]
        
        # Documents count
        cursor.execute("SELECT COUNT(*) FROM documents")
        total_documents = cursor.fetchone()[0]
        
        # Chat count
        cursor.execute("SELECT COUNT(*) FROM chat_history")
        total_chat_messages = cursor.fetchone()[0]
        
    # Count chunks in vector collection
    total_chunks = 0
    try:
        collection = get_collection()
        total_chunks = collection.count()
    except Exception:
        pass
        
    # DB File Size
    db_size = 0.0
    if os.path.exists(DB_PATH):
        db_size = os.path.getsize(DB_PATH) / 1024.0 # Convert bytes to KB
        
    return AdminStatsResponse(
        total_users=total_users,
        total_documents=total_documents,
        total_chunks=total_chunks,
        total_chat_messages=total_chat_messages,
        database_size_kb=round(db_size, 2)
    )
import sqlite3 # Import specifically for exceptions
