from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.db.session import engine, Base, apply_runtime_migrations
from app.api.v1.endpoints import auth, introducer, customer, admin
import os

Base.metadata.create_all(bind=engine)
apply_runtime_migrations()

app = FastAPI(title="CFC Backend - Admin Enabled")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_HTML_PATH = os.path.join(BASE_DIR, "web-frontend", "index.HTML")
FRONTEND_ASSETS_PATH = os.path.join(BASE_DIR, "web-frontend", "assets")

if os.path.isdir(FRONTEND_ASSETS_PATH):
    app.mount("/assets", StaticFiles(directory=FRONTEND_ASSETS_PATH), name="assets")

@app.get("/")
async def serve_frontend():
    if os.path.exists(FRONTEND_HTML_PATH):
        return FileResponse(FRONTEND_HTML_PATH)
    return {"error": "File not found", "path": FRONTEND_HTML_PATH}

# API Endpoints
app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(introducer.router, prefix="/introducer", tags=["Introducer"])
app.include_router(customer.router, prefix="/customer", tags=["Customer"])
app.include_router(admin.router, prefix="/superadmin", tags=["SuperAdmin"])
