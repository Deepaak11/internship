# backend/app/main.py

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import os
from .api import router

app = FastAPI()

# ------------------------------------------------------------
# FRONTEND PATH (HARDCODED FOR YOUR SYSTEM)
# ------------------------------------------------------------
FRONTEND_PATH = r"C:\Users\kgmr1\Downloads\defense-agent-offline2\frontend"
print(f"[INFO] Using FRONTEND_PATH = {FRONTEND_PATH}")

# ------------------------------------------------------------
# CORS SETTINGS
# ------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all origins (offline mode)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------
# STATIC FILE MOUNT
# ------------------------------------------------------------
if os.path.exists(FRONTEND_PATH):
    app.mount("/static", StaticFiles(directory=FRONTEND_PATH), name="static")
else:
    print(f"[WARNING] FRONTEND_PATH does not exist: {FRONTEND_PATH}")

# ------------------------------------------------------------
# API ROUTES
# ------------------------------------------------------------
app.include_router(router, prefix="/api")

# ------------------------------------------------------------
# ROUTE: Serve Frontend Root "/"
# ------------------------------------------------------------
@app.get("/")
async def root():
    index_path = os.path.join(FRONTEND_PATH, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h1>Frontend Not Found</h1>", 404)

# ------------------------------------------------------------
# ROUTE: Serve Frontend Files & SPA Fallback
# ------------------------------------------------------------
@app.get("/{full_path:path}")
async def serve_frontend(full_path: str):

    # Do not override API or static routes
    if full_path.startswith("api/") or full_path.startswith("static/"):
        return HTMLResponse("<h1>404 Not Found</h1>", 404)

    # Try to serve exact file
    target_file = os.path.abspath(os.path.join(FRONTEND_PATH, full_path))

    # Security: file must remain inside the frontend folder
    if target_file.startswith(FRONTEND_PATH) and os.path.isfile(target_file):
        return FileResponse(target_file)

    # Fallback → return index.html (SPA mode)
    index_path = os.path.join(FRONTEND_PATH, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)

    # If nothing found, show frontend-not-found page
    return HTMLResponse(
        f"""
        <h1>Frontend Not Found</h1>
        <p>Expected folder: {FRONTEND_PATH}</p>
        """,
        404
    )
