# run.py
import subprocess
import time

# Start backend in a separate process
backend_proc = subprocess.Popen(["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"])

# Wait a bit for backend to be ready
time.sleep(2)

# Start Streamlit frontend
subprocess.Popen(["streamlit", "run", "frontend/app.py"])

# Wait for processes (optional)
backend_proc.wait()
