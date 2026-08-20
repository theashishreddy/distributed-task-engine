import os
import sys
from pathlib import Path

# Ensure UTF-8 stdout on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import uvicorn

if __name__ == "__main__":
    print("=" * 70)
    print(">> TaskPulse -- Distributed Asynchronous Task Engine")
    print(">> Dashboard UI:      http://localhost:8000")
    print(">> Swagger Docs:      http://localhost:8000/docs")
    print(">> ReDoc Specs:       http://localhost:8000/redoc")
    print("=" * 70)
    
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )
