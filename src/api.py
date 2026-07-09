from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.routes.workbench import provider, prompt_registry, router as workbench_router
from src.routes.automation import router as automation_router
from src.routes.backoffice import router as backoffice_router
from src.security.auth import auth_enabled

BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
STATIC_DIR = WEB_DIR / "static"

app = FastAPI(title="AI Governance Agent Workbench", version="1.1.0")

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    index_file = WEB_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="UI index.html not found.")
    return FileResponse(str(index_file))


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "provider": provider.provider_name,
        "model": provider.model,
        "app": "AI Governance Agent Workbench",
        "active_prompt_versions": prompt_registry.get_active_versions(),
        "auth_enabled": str(auth_enabled()).lower(),
        "api_architecture": "modular_routes",
    }


app.include_router(workbench_router)
app.include_router(automation_router)
app.include_router(backoffice_router)
