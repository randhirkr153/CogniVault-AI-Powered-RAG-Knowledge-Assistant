import streamlit as st
import requests
import os
import time
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Local AI Document Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Backend Configuration
API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")

# Premium Custom CSS for Dark Modern Theme & Glassmorphism
st.markdown("""
<style>
    /* Import modern typography */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
    
    /* Apply globally */
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Main Background */
    .stApp {
        background: radial-gradient(circle at top right, #1b1c2b, #0c0d14);
        color: #e2e8f0;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #0b0c13 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Glassmorphic Container Cards */
    .glass-card {
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 24px;
        backdrop-filter: blur(10px);
        margin-bottom: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
    }
    
    /* Gradient Title Text */
    .gradient-title {
        background: linear-gradient(135deg, #a855f7 0%, #3b82f6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700;
        font-size: 2.5rem;
        margin-bottom: 10px;
    }
    
    .gradient-subtitle {
        background: linear-gradient(135deg, #a855f7 0%, #3b82f6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 600;
        font-size: 1.5rem;
    }
    
    /* Health Badges */
    .health-badge {
        display: inline-flex;
        align-items: center;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 8px;
    }
    .badge-online {
        background-color: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    .badge-offline {
        background-color: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }
    
    /* Custom buttons */
    .stButton>button {
        background: linear-gradient(135deg, #a855f7 0%, #3b82f6 100%);
        color: white !important;
        border: none !important;
        border-radius: 8px;
        padding: 10px 24px;
        font-weight: 500;
        transition: all 0.3s ease;
        box-shadow: 0 4px 14px rgba(168, 85, 247, 0.3);
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(168, 85, 247, 0.5);
        background: linear-gradient(135deg, #b566ff 0%, #4f94ff 100%);
    }
    
    /* Secondary Action Buttons (e.g. Delete) */
    .btn-danger {
        background-color: #ef4444 !important;
        color: white !important;
    }
    
    /* Chat bubbles modifications */
    .user-bubble {
        background: rgba(59, 130, 246, 0.1);
        border: 1px solid rgba(59, 130, 246, 0.2);
        padding: 14px;
        border-radius: 12px 12px 0 12px;
        margin-bottom: 12px;
        max-width: 80%;
        margin-left: auto;
    }
    
    .assistant-bubble {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.06);
        padding: 14px;
        border-radius: 12px 12px 12px 0;
        margin-bottom: 12px;
        max-width: 80%;
    }
</style>
""", unsafe_allow_html=True)

# Helper function to get HTTP auth headers
def get_auth_headers():
    if "token" in st.session_state:
        return {"Authorization": f"Bearer {st.session_state.token}"}
    return {}

# System health fetcher
def fetch_system_health():
    try:
        response = requests.get(f"{API_BASE_URL}/api/health", timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        print(f"[DEBUG] Health check failed with exception: {str(e)}")
        import traceback
        traceback.print_exc()
    return {"status": "Offline", "database": "Offline", "vector_db": "Offline", "ollama": "Offline", "ollama_model": None}



# Initialize session states
if "token" not in st.session_state:
    st.session_state.token = None
if "user_info" not in st.session_state:
    st.session_state.user_info = {}
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "current_page" not in st.session_state:
    st.session_state.current_page = "Chat Assistant"
if "health_status" not in st.session_state:
    st.session_state.health_status = {"status": "Offline"}

# Poll health check at startup
st.session_state.health_status = fetch_system_health()

# Backend connection safety check
backend_alive = st.session_state.health_status["status"] != "Offline"

# --- AUTHENTICATION SCREEN ---
if not st.session_state.token:
    st.markdown("<div style='text-align: center; margin-top: 5vh;'>", unsafe_allow_html=True)
    st.markdown("<h1 class='gradient-title'>Local AI Document Assistant</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8; font-size: 1.1rem; margin-bottom: 40px;'>Private, local RAG-based knowledge retrieval system</p>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.5, 1])
    
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        
        if not backend_alive:
            st.error("⚠️ Backend server is offline. The API server might still be initializing (loading machine learning models).")
            if st.button("🔄 Retry Connection", use_container_width=True):
                st.session_state.health_status = fetch_system_health()
                st.rerun()
        
        tab1, tab2 = st.tabs(["🔒 Sign In", "📝 Create Account"])
        
        with tab1:
            with st.form("login_form"):
                email = st.text_input("Email Address")
                password = st.text_input("Password", type="password")
                submit_login = st.form_submit_button("Sign In")
                
                if submit_login:
                    if not email or not password:
                        st.warning("Please fill in all fields")
                    else:
                        try:
                            res = requests.post(
                                f"{API_BASE_URL}/api/auth/login",
                                json={"email": email, "password": password}
                            )
                            if res.status_code == 200:
                                data = res.json()
                                st.session_state.token = data["access_token"]
                                st.session_state.user_info = {
                                    "user_id": data["user_id"],
                                    "name": data["name"],
                                    "email": data["email"]
                                }
                                st.success(f"Welcome back, {data['name']}!")
                                time.sleep(0.5)
                                st.rerun()
                            else:
                                detail = res.json().get("detail", "Invalid credentials")
                                st.error(f"Login failed: {detail}")
                        except Exception as e:
                            st.error(f"Could not connect to API server: {str(e)}")
                            
        with tab2:
            with st.form("register_form"):
                reg_name = st.text_input("Full Name")
                reg_email = st.text_input("Email Address")
                reg_password = st.text_input("Password (min 6 characters)", type="password")
                submit_register = st.form_submit_button("Create Account")

                
                if submit_register:
                    if not reg_name or not reg_email or not reg_password:
                        st.warning("Please fill in all fields")
                    elif len(reg_password) < 6:
                        st.warning("Password must be at least 6 characters")
                    else:
                        try:
                            res = requests.post(
                                f"{API_BASE_URL}/api/auth/register",
                                json={"name": reg_name, "email": reg_email, "password": reg_password}
                            )
                            if res.status_code == 201:
                                st.success("Account created successfully! Please Sign In.")
                            else:
                                detail = res.json().get("detail", "Registration failed")
                                st.error(f"Error: {detail}")
                        except Exception as e:
                            st.error(f"Could not connect to API server: {str(e)}")
        st.markdown("</div>", unsafe_allow_html=True)
        
    # Stop processing if not logged in
    st.stop()

# --- MAIN DASHBOARD SCREEN (LOGGED IN) ---

# Sidebar Setup
with st.sidebar:
    st.markdown(f"<div style='padding: 10px 0;'><h2 class='gradient-subtitle'>Local AI Assistant</h2></div>", unsafe_allow_html=True)
    st.markdown(f"👤 Logged in as: **{st.session_state.user_info.get('name')}**")
    st.markdown("---")
    
    # Navigation
    pages = ["💬 Chat Assistant", "📁 Document Manager", "📊 System Analytics"]
    selected = st.radio("Navigation", pages)
    
    # Sync selected page to session state
    st.session_state.current_page = selected
    
    st.markdown("---")
    
    # System Status Panel
    st.markdown("🌐 **System Diagnostics**")
    
    # Query health periodically on page updates
    h = st.session_state.health_status
    
    db_badge = "<span class='health-badge badge-online'>DB: OK</span>" if h.get("database") == "Healthy" else "<span class='health-badge badge-offline'>DB: ERR</span>"
    v_badge = "<span class='health-badge badge-online'>VEC: OK</span>" if h.get("vector_db") == "Healthy" else "<span class='health-badge badge-offline'>VEC: ERR</span>"
    ol_badge = "<span class='health-badge badge-online'>LLM: OK</span>" if h.get("ollama") == "Online" else "<span class='health-badge badge-offline'>LLM: OFF</span>"
    
    st.markdown(f"{db_badge} {v_badge} {ol_badge}", unsafe_allow_html=True)
    
    if h.get("ollama") == "Online":
        st.markdown(f"🤖 Model: `{h.get('ollama_model')}`")
    else:
        st.markdown("⚠️ *Ollama Offline (RAG Fallback)*")
        
    st.markdown("---")
    
    # Logout button
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.token = None
        st.session_state.user_info = {}
        st.session_state.chat_history = []
        st.success("Logged out successfully!")
        time.sleep(0.5)
        st.rerun()

# Refresh health check
if st.sidebar.button("🔄 Refresh Health", use_container_width=True):
    st.session_state.health_status = fetch_system_health()
    st.rerun()

# Render appropriate page view
if st.session_state.current_page == "💬 Chat Assistant":
    st.markdown("<h1 class='gradient-title'>AI RAG Chat Assistant</h1>", unsafe_allow_html=True)
    
    # Dynamic banner if running in simulated mode
    if st.session_state.health_status.get("ollama") != "Online":
        st.warning(
            "⚠️ **Local LLM is offline.** The assistant is running in **Simulated RAG Mode**. "
            "It will perform semantic lookup and highlight relevant sections in your uploaded documents, "
            "but full natural text synthesis requires Ollama to be running."
        )
        
    # Get active documents
    try:
        docs_res = requests.get(f"{API_BASE_URL}/api/documents", headers=get_auth_headers(), timeout=3)
        if docs_res.status_code == 200:
            docs = docs_res.json()
            if docs:
                file_names = [d["file_name"] for d in docs]
                doc_labels = ", ".join(file_names[:3]) + ("..." if len(file_names) > 3 else "")
                st.info(f"📚 **Indexing Active:** Currently searching across {len(docs)} source(s): *{doc_labels}*")
            else:
                st.warning("⚠️ **No documents uploaded yet.** Go to the **Document Manager** to index documents or website content before chatting.")
    except Exception:
        st.error("Error connecting to database to list sources.")

    # Chat history load
    if not st.session_state.chat_history:
        try:
            hist_res = requests.get(f"{API_BASE_URL}/api/chat/history", headers=get_auth_headers(), timeout=3)
            if hist_res.status_code == 200:
                history_data = hist_res.json()
                for h_item in history_data:
                    st.session_state.chat_history.append({
                        "role": "user",
                        "content": h_item["query"]
                    })
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": h_item["response"],
                        "sources": [] # SQLite history contains plain response; sources can be extracted if needed
                    })
        except Exception:
            pass

    # Display Chat Bubbles
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("🔍 Citations & Sources"):
                    for idx, src in enumerate(msg["sources"]):
                        st.markdown(f"**Source {idx+1}:** `{src['source']}` (Chunk {src['chunk_index']})")
                        st.code(src["content"], language="text")

    # Chat Input Box
    query_input = st.chat_input("Ask about your database...")
    if query_input:
        # Display user message
        st.session_state.chat_history.append({"role": "user", "content": query_input})
        with st.chat_message("user"):
            st.markdown(query_input)
            
        # Call API for response
        with st.chat_message("assistant"):
            response_placeholder = st.empty()
            sources_placeholder = st.empty()
            
            with st.spinner("Analyzing documents & generating response..."):
                try:
                    res = requests.post(
                        f"{API_BASE_URL}/api/chat/query",
                        json={"query": query_input},
                        headers=get_auth_headers(),
                        timeout=45
                    )
                    
                    if res.status_code == 200:
                        data = res.json()
                        response_text = data["response"]
                        sources_list = data["sources"]
                        
                        # Simulated stream response typing animation
                        typed = ""
                        for word in response_text.split(" "):
                            typed += word + " "
                            response_placeholder.markdown(typed + "▌")
                            time.sleep(0.02)
                        response_placeholder.markdown(response_text)
                        
                        # Render sources
                        if sources_list:
                            with sources_placeholder.expander("🔍 Citations & Sources"):
                                for idx, src in enumerate(sources_list):
                                    st.markdown(f"**Source {idx+1}:** `{src['source']}` (Chunk {src['chunk_index']})")
                                    st.code(src["content"], language="text")
                                    
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": response_text,
                            "sources": sources_list
                        })
                    else:
                        err_detail = res.json().get("detail", "Failed to get answer")
                        response_placeholder.error(f"API Error: {err_detail}")
                except Exception as e:
                    response_placeholder.error(f"Network error: Could not contact backend server. {str(e)}")

elif st.session_state.current_page == "📁 Document Manager":
    st.markdown("<h1 class='gradient-title'>Document & Data Indexing</h1>", unsafe_allow_html=True)
    st.markdown("Manage private files and website text chunks stored in the semantic search vector database.")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("### 📤 Upload Document")
        st.write("Supports PDF and DOCX Word documents (Max 10MB).")
        uploaded_file = st.file_uploader("Select File", type=["pdf", "docx"])
        
        if st.button("Index Document", use_container_width=True):
            if uploaded_file is None:
                st.warning("Please select a file first")
            else:
                with st.spinner("Processing file, extracting text, generating vector embeddings..."):
                    try:
                        # Call upload endpoint
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                        res = requests.post(
                            f"{API_BASE_URL}/api/documents/upload",
                            files=files,
                            headers=get_auth_headers(),
                            timeout=60
                        )
                        if res.status_code == 200:
                            data = res.json()
                            st.success(f"Successfully indexed document: **{data['file_name']}**")
                            time.sleep(1)
                            st.rerun()
                        else:
                            detail = res.json().get("detail", "Upload failed")
                            st.error(f"Error: {detail}")
                    except Exception as e:
                        st.error(f"Error communicating with backend: {str(e)}")
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("### 🌐 Ingest Website URL")
        st.write("Scrapes content from public web URLs and segments them into searchable vectors.")
        web_url = st.text_input("Enter URL", placeholder="https://example.com/about")
        
        if st.button("Index Web Page", use_container_width=True):
            if not web_url:
                st.warning("Please enter a URL")
            elif not web_url.startswith(("http://", "https://")):
                st.warning("URL must start with http:// or https://")
            else:
                with st.spinner("Scraping web page content, cleaning text, compiling vector embeddings..."):
                    try:
                        res = requests.post(
                            f"{API_BASE_URL}/api/documents/website",
                            json={"url": web_url},
                            headers=get_auth_headers(),
                            timeout=60
                        )
                        if res.status_code == 200:
                            data = res.json()
                            st.success(f"Successfully indexed webpage: **{data['file_name']}**")
                            time.sleep(1)
                            st.rerun()
                        else:
                            detail = res.json().get("detail", "Scraping failed")
                            st.error(f"Error: {detail}")
                    except Exception as e:
                        st.error(f"Error communicating with backend: {str(e)}")
        st.markdown("</div>", unsafe_allow_html=True)
        
    # Display document table
    st.markdown("### 🗄️ Indexed Sources")
    try:
        res = requests.get(f"{API_BASE_URL}/api/documents", headers=get_auth_headers(), timeout=3)
        if res.status_code == 200:
            docs = res.json()
            if not docs:
                st.info("No documents have been indexed yet. Use the upload or URL options above to add sources.")
            else:
                # Custom table representation using Streamlit columns
                cols = st.columns([0.8, 3.5, 1.5, 2.5, 1.5])
                cols[0].markdown("**ID**")
                cols[1].markdown("**Source / File Name**")
                cols[2].markdown("**Type**")
                cols[3].markdown("**Indexed Date**")
                cols[4].markdown("**Action**")
                st.markdown("---")
                
                for idx, doc in enumerate(docs):
                    doc_id = doc["document_id"]
                    file_name = doc["file_name"]
                    file_type = doc["file_type"].upper()
                    
                    # Clean date formatting
                    try:
                        dt = datetime.fromisoformat(doc["upload_date"])
                        upload_date = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except Exception:
                        upload_date = doc["upload_date"]
                        
                    cols = st.columns([0.8, 3.5, 1.5, 2.5, 1.5])
                    cols[0].write(str(doc_id))
                    
                    # Limit file name length in UI
                    short_name = file_name
                    if len(file_name) > 40:
                        short_name = file_name[:37] + "..."
                    cols[1].write(short_name)
                    
                    # Icons for file types
                    icon = "📄"
                    if file_type == "WEBSITE":
                        icon = "🌐"
                    elif file_type == "DOCX":
                        icon = "📝"
                    elif file_type == "PDF":
                        icon = "📕"
                    cols[2].write(f"{icon} {file_type}")
                    
                    cols[3].write(upload_date)
                    
                    # Unique key for delete buttons
                    if cols[4].button("Delete", key=f"del_{doc_id}", use_container_width=True):
                        with st.spinner(f"Deleting and rebuilding indices..."):
                            try:
                                del_res = requests.delete(
                                    f"{API_BASE_URL}/api/documents/{doc_id}",
                                    headers=get_auth_headers(),
                                    timeout=10
                                )
                                if del_res.status_code == 200:
                                    st.success(f"Deleted successfully")
                                    time.sleep(0.5)
                                    st.rerun()
                                else:
                                    st.error("Failed to delete document")
                            except Exception as e:
                                st.error(f"Error: {str(e)}")
        else:
            st.error("Failed to fetch documents from API.")
    except Exception as e:
        st.error(f"Could not connect to database endpoint: {str(e)}")

elif st.session_state.current_page == "📊 System Analytics":
    st.markdown("<h1 class='gradient-title'>System Analytics & Usage</h1>", unsafe_allow_html=True)
    st.markdown("Live monitoring of resources, usage stats, database storage, and model configurations.")
    
    # Query admin stats
    stats = {"total_users": 0, "total_documents": 0, "total_chunks": 0, "total_chat_messages": 0, "database_size_kb": 0.0}
    try:
        res = requests.get(f"{API_BASE_URL}/api/admin/stats", headers=get_auth_headers(), timeout=3)
        if res.status_code == 200:
            stats = res.json()
    except Exception as e:
        st.error(f"Error fetching stats from API: {str(e)}")
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
    
    with col1:
        st.markdown(f"""
        <div class='glass-card' style='text-align: center;'>
            <h4 style='color: #94a3b8; font-weight: 500;'>Registered Users</h4>
            <h1 class='gradient-title' style='margin: 10px 0;'>{stats['total_users']}</h1>
            <p style='color: #10b981; font-size: 0.85rem;'>● Active accounts</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
        <div class='glass-card' style='text-align: center;'>
            <h4 style='color: #94a3b8; font-weight: 500;'>Indexed Documents</h4>
            <h1 class='gradient-title' style='margin: 10px 0;'>{stats['total_documents']}</h1>
            <p style='color: #a855f7; font-size: 0.85rem;'>Files + websites</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
        <div class='glass-card' style='text-align: center;'>
            <h4 style='color: #94a3b8; font-weight: 500;'>Vector DB Chunks</h4>
            <h1 class='gradient-title' style='margin: 10px 0;'>{stats['total_chunks']}</h1>
            <p style='color: #3b82f6; font-size: 0.85rem;'>Searchable passages</p>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        st.markdown(f"""
        <div class='glass-card' style='text-align: center;'>
            <h4 style='color: #94a3b8; font-weight: 500;'>Chat Conversations</h4>
            <h1 class='gradient-title' style='margin: 10px 0;'>{stats['total_chat_messages']}</h1>
            <p style='color: #e2e8f0; font-size: 0.85rem;'>Queries handled</p>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    col_left, col_right = st.columns([1.5, 1])
    
    with col_left:
        st.markdown("<div class='glass-card' style='height: 100%;'>", unsafe_allow_html=True)
        st.markdown("### ⚙️ System Environments")
        
        # Details table
        h = st.session_state.health_status
        st.markdown(f"""
        - **FastAPI Core Status**: `ONLINE`
        - **Relational Metadata Database**: `{h.get('database')}`
        - **Vector Database (ChromaDB)**: `{h.get('vector_db')}`
        - **SQLite Database Size**: `{stats['database_size_kb']} KB`
        - **Embedding Model**: `SentenceTransformer ('all-MiniLM-L6-v2' / 384 dimensions)`
        - **Hardware Accelerator Status**: `CPU Inference`
        """)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col_right:
        st.markdown("<div class='glass-card' style='height: 100%;'>", unsafe_allow_html=True)
        st.markdown("### 🧠 Local LLM Connection (Ollama)")
        
        if h.get("ollama") == "Online":
            st.success("🟢 Ollama server is running and connected!")
            st.markdown(f"""
            - **Ollama Host**: `http://localhost:11434`
            - **Current Model**: `{h.get('ollama_model')}`
            """)
        else:
            st.error("🔴 Ollama server is offline or unreachable.")
            st.markdown("""
            No running Ollama daemon was found at `http://localhost:11434`.
            
            **How to install and run Ollama:**
            1. Download it from the [Ollama Download Page](https://ollama.com/download).
            2. Run the installer and launch the application.
            3. Open your terminal and fetch a model:
               ```bash
               ollama run llama3
               ```
            4. Once downloaded, query again!
            """)
        st.markdown("</div>", unsafe_allow_html=True)
