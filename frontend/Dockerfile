FROM python:3.11-slim

# Prevent python from buffering stdout/stderr
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-configure Streamlit to skip email onboarding prompts
RUN mkdir -p /root/.streamlit && \
    echo "[general]\nemail = \"\"" > /root/.streamlit/credentials.toml

# Copy frontend files
COPY frontend /app/frontend

EXPOSE 8501

CMD ["streamlit", "run", "frontend/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
