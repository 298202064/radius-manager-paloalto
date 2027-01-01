from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse

from app.core.config import settings
from app.api.router import api_router
from app.core.redis import close_redis
from app.services import branding_service, dynamic_list_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle — Redis pool is created on demand."""
    yield
    await close_redis()


app = FastAPI(
    title="RADIUS Manager API",
    description="RADIUS认证系统管理接口",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(api_router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


# ── Public EDL feeds for PAN-OS external dynamic lists ──
@app.get("/dynamic/ip-list.txt", response_class=PlainTextResponse)
async def serve_ip_list():
    return dynamic_list_service.get_ip_list_text()


@app.get("/dynamic/url-list.txt", response_class=PlainTextResponse)
async def serve_url_list():
    return dynamic_list_service.get_url_list_text()


# ── Public branding feeds (no auth — consumed by the login page) ──
@app.get("/branding/settings")
async def serve_branding_settings():
    data = branding_service.get_settings()
    return {
        "welcome_text": data["welcome_text"],
        "has_logo": branding_service.get_logo_path() is not None,
        "logo_version": branding_service.logo_version(),
    }


@app.get("/branding/logo")
async def serve_branding_logo():
    path = branding_service.get_logo_path()
    if path is None:
        raise HTTPException(status_code=404, detail="未设置徽标")
    # An uploaded SVG could embed <script>; it renders harmlessly inside the
    # login page's <img>, but navigating directly to this URL would execute it
    # in our origin (token theft). Force download on navigation, block MIME
    # sniffing, and sandbox any script with CSP. <img> loads are unaffected.
    return FileResponse(
        path,
        headers={
            "Content-Disposition": "attachment",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox",
        },
    )
