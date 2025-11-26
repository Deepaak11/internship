import os
import sys
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
import uvicorn
import logging

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_backend():

    # Add backend folder to Python path
    backend_path = os.path.join(os.path.dirname(__file__), "backend")
    if backend_path not in sys.path:
        sys.path.append(backend_path)

    # Import FastAPI backend
    from app.main import app as backend_app

    # Resolve frontend path
    frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "frontend"))
    logger.info(f"Frontend path: {frontend_path}")

    # Mount static folder (JS, CSS, images)
    backend_app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    # Main route — always returns HTML, never returns error JSON
    # This must be registered after importing the app to override the catch-all
    @backend_app.get("/", response_class=FileResponse)
    async def root():
        index_file = os.path.join(frontend_path, "index.html")
        logger.info(f"Serving root route. Looking for index.html at: {index_file}")
        logger.info(f"index.html exists: {os.path.exists(index_file)}")

        # If index.html exists → serve it normally
        if os.path.exists(index_file):
            logger.info("Serving index.html")
            return FileResponse(index_file)

        # If missing → show fallback HTML (NO ERROR)
        fallback_html = f"""
        <html>
            <head><title>Defense Agent</title></head>
            <body style='background:#0b1220;color:#fff;font-family:Arial;padding:20px'>
                <h1>Frontend Loaded</h1>
                <p>index.html is missing, but backend is running correctly.</p>
                <p>Looking in: <b>{frontend_path}</b></p>
                <p>Please place your frontend files in: <b>./frontend/</b></p>
            </body>
        </html>
        """
        logger.error(f"index.html not found at {index_file}! Showing fallback page instead.")
        return HTMLResponse(content=fallback_html, status_code=200)

    # Start server
    logger.info("Server running at: http://127.0.0.1:8001")
    uvicorn.run(backend_app, host="127.0.0.1", port=8001)

if __name__ == "__main__":
    # Automatically ensure correct API path in frontend JS
    try:
        frontend_js = os.path.join("frontend", "app.js")
        if os.path.exists(frontend_js):
            with open(frontend_js, "r+", encoding="utf-8") as f:
                content = f.read()
                # Update any absolute localhost URLs to relative path
                updated = content.replace(
                    'const API_ROOT = "http://localhost:8000/api"',
                    'const API_ROOT = "/api"'
                ).replace(
                    'const API_ROOT = "http://localhost:8001/api"',
                    'const API_ROOT = "/api"'
                )
                if updated != content:
                    f.seek(0)
                    f.write(updated)
                    f.truncate()
                    logger.info("Updated API_ROOT in app.js to use relative path")
    except Exception as e:
        logger.error(f"Error updating app.js: {e}")

    # Run the backend
    run_backend()
