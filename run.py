import os
import sys
import subprocess
import time
import webbrowser
import threading

def log_output(process, prefix, color_code):
    """Read process output and print with prefix and color."""
    # Color codes: 36 = Cyan, 35 = Magenta, 31 = Red
    reset = "\033[0m"
    color = f"\033[{color_code}m"
    
    for line in iter(process.stdout.readline, ""):
        if line:
            print(f"{color}{prefix} | {line.strip()}{reset}")
    process.stdout.close()

def main():
    # Force ANSI colors in Windows terminal if supported
    os.system("")
    
    print("\033[1;32m=== Starting Local AI Document Assistant Orchestrator ===\033[0m")
    
    workspace_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Path to venv binaries on Windows
    python_exe = os.path.join(workspace_dir, "venv", "Scripts", "python.exe")
    uvicorn_exe = os.path.join(workspace_dir, "venv", "Scripts", "uvicorn.exe")
    streamlit_exe = os.path.join(workspace_dir, "venv", "Scripts", "streamlit.exe")
    
    # Validation checks
    if not os.path.exists(python_exe):
        print("\033[1;31mError: Virtual environment python not found. Did you run pip install?\033[0m")
        sys.exit(1)
        
    print("[OK] Virtual environment verified.")
    
    # Start Backend (FastAPI on Port 8000)
    print("Starting FastAPI backend on http://127.0.0.1:8000...")
    backend_cmd = [
        uvicorn_exe, 
        "backend.app.main:app", 
        "--host", "127.0.0.1", 
        "--port", "8000"
    ]
    
    backend_proc = subprocess.Popen(
        backend_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=workspace_dir
    )
    
    # Start thread for backend logging (Color 36 = Cyan)
    backend_log_thread = threading.Thread(
        target=log_output, 
        args=(backend_proc, "BACKEND ", "36"),
        daemon=True
    )
    backend_log_thread.start()
    
    # Wait for backend to warm up
    time.sleep(2)
    
    # Start Frontend (Streamlit on Port 8501)
    print("Starting Streamlit frontend on http://127.0.0.1:8501...")
    frontend_cmd = [
        streamlit_exe, 
        "run", 
        os.path.join(workspace_dir, "frontend", "app.py"),
        "--server.port", "8501",
        "--server.address", "127.0.0.1"
    ]
    
    frontend_proc = subprocess.Popen(
        frontend_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        cwd=workspace_dir
    )
    
    # Start thread for frontend logging (Color 35 = Magenta)
    frontend_log_thread = threading.Thread(
        target=log_output, 
        args=(frontend_proc, "FRONTEND", "35"),
        daemon=True
    )
    frontend_log_thread.start()
    
    # Wait for frontend to initialize and open the browser
    time.sleep(3)
    print("\033[1;32m[OK] System is fully running! Opening web interface in browser...\033[0m")
    try:
        webbrowser.open("http://127.0.0.1:8501")
    except Exception:
        pass
        
    try:
        # Keep orchestrator running and monitor subprocesses
        while True:
            if backend_proc.poll() is not None:
                print("\033[1;31mBackend crashed or stopped.\033[0m")
                break
            if frontend_proc.poll() is not None:
                print("\033[1;31mFrontend crashed or stopped.\033[0m")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\033[1;33mShutting down services cleanly...\033[0m")
    finally:
        # Clean termination of subprocesses
        try:
            backend_proc.terminate()
            backend_proc.wait(timeout=3)
        except Exception:
            backend_proc.kill()
            
        try:
            frontend_proc.terminate()
            frontend_proc.wait(timeout=3)
        except Exception:
            frontend_proc.kill()
            
        print("\033[1;32mShutdown complete. Goodbye!\033[0m")

if __name__ == "__main__":
    main()
