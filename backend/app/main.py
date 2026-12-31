import logging
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .core.config import get_settings
from .core.errors import AppError
from .routers import auth, catalog, orders, stock, highlights, extras

log = logging.getLogger("waremind")

app = FastAPI(title="WareMind API")
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins.split(","),
                   allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
                   max_age=86400)  # cache preflight checks so they are not repeated on every call


@app.exception_handler(AppError)
def app_error(_: Request, error: AppError):
    return JSONResponse({"detail": error.message}, status_code=error.status)


@app.middleware("http")
async def timing(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    response.headers["X-Response-Time-ms"] = f"{ms:.0f}"
    if ms > 500:
        log.warning("slow request %s %s %.0f ms", request.method, request.url.path, ms)
    return response


for module in (auth, catalog, stock, orders, highlights, extras):
    app.include_router(module.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


def serve_frontend(folder: Path):
    """In production one server hands out both the API and the built website."""
    app.mount("/assets", StaticFiles(directory=folder / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str):
        if path == "api" or path.startswith("api/"):
            raise AppError("Not found", 404)
        file = (folder / path).resolve()
        if path and file.is_file() and file.is_relative_to(folder):
            return FileResponse(file)
        # Every other address is a screen inside the app. Never cache it, so updates show at once.
        return FileResponse(folder / "index.html", headers={"Cache-Control": "no-cache"})


built = Path(get_settings().static_dir).resolve()
if (built / "index.html").is_file():
    serve_frontend(built)
