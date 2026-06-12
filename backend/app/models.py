from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional

# Authentication Schemas
class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    name: str
    email: str

class TokenData(BaseModel):
    email: Optional[str] = None
    user_id: Optional[int] = None

# Document Schemas
class DocumentResponse(BaseModel):
    document_id: int
    user_id: int
    file_name: str
    file_type: str
    upload_date: str

class WebsiteIngestRequest(BaseModel):
    url: str

# Chat Schemas
class ChatQuery(BaseModel):
    query: str

class ChatSource(BaseModel):
    source: str
    content: str
    chunk_index: int

class ChatResponse(BaseModel):
    response: str
    sources: List[ChatSource]
    ollama_active: bool

class ChatHistoryResponse(BaseModel):
    chat_id: int
    user_id: int
    query: str
    response: str
    timestamp: str

# Admin & Health Schemas
class HealthResponse(BaseModel):
    status: str
    database: str
    vector_db: str
    ollama: str
    ollama_model: Optional[str] = None

class AdminStatsResponse(BaseModel):
    total_users: int
    total_documents: int
    total_chunks: int
    total_chat_messages: int
    database_size_kb: float
