"""
UPST Intelligence Platform - Development Server Entry Point
Run: python run.py
"""
import uvicorn
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("🚀 Starting UPST Intelligence Platform Backend...")
    print("📊 API Docs: http://localhost:8000/docs")
    print("🔌 Frontend expects API at: http://localhost:8000")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_dirs=["app"],
        log_level="info",
    )
