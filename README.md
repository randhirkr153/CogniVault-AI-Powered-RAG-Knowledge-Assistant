# CogniVault – AI-Powered RAG Knowledge Assistant

CogniVault is an intelligent Retrieval-Augmented Generation (RAG) system that enables users to interact with documents and web content through natural language conversations. The application processes PDFs, DOCX files, and web pages, converts them into vector embeddings, and retrieves relevant context to generate accurate, context-aware responses using locally hosted Large Language Models (LLMs).

## Features

* Upload and process PDF and DOCX documents
* Ingest and analyze web content
* Semantic search using vector embeddings
* Retrieval-Augmented Generation (RAG) pipeline
* Context-aware question answering
* Fast similarity search with Qdrant Vector Database
* Locally hosted LLMs using Ollama
* RESTful APIs built with FastAPI
* Scalable and modular architecture

## Architecture

1. Document/Web Content Ingestion
2. Text Chunking & Preprocessing
3. Embedding Generation using Hugging Face Models
4. Vector Storage in Qdrant
5. Semantic Similarity Search
6. Context Retrieval
7. Response Generation using Ollama-hosted LLMs

## Tech Stack

### Backend

* Python
* FastAPI
* LangChain

### AI/ML

* Hugging Face Transformers
* Sentence Transformers
* Ollama
* Retrieval-Augmented Generation (RAG)

### Vector Database

* Qdrant

### Infrastructure

* Docker
* Docker Compose

## Project Structure

```bash
CogniVault/
│
├── backend/
├── frontend/
├── requirements.txt
├── docker-compose.yml
└── run.py
```

## Installation

### Clone Repository

```bash
git clone https://github.com/your-username/CogniVault-AI-Powered-RAG-Knowledge-Assistant.git
cd CogniVault-AI-Powered-RAG-Knowledge-Assistant
```

### Create Virtual Environment

```bash
python -m venv venv
```

### Activate Virtual Environment

```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Qdrant with Docker

```bash
docker-compose up -d
```

### Start Application

```bash
python run.py
```

## API Capabilities

* Upload Documents
* Index Content
* Generate Embeddings
* Perform Semantic Search
* Ask Questions from Knowledge Base
* Retrieve Context-Aware Responses

## Use Cases

* Personal Knowledge Management
* Research Assistance
* Enterprise Document Search
* Internal Knowledge Bases
* AI-Powered Document Q&A
* Educational Content Exploration

## Future Enhancements

* Multi-user authentication
* Chat history persistence
* Hybrid search (Keyword + Semantic)
* Streaming LLM responses
* Cloud deployment support
* Advanced document analytics

## Author

**Randhir Kumar**

Aspiring Full-Stack & AI Engineer focused on building scalable AI-powered applications.
