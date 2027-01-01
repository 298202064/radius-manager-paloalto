"""System management endpoints (admin only): branding + SMS gateway config."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.services import branding_service, sms_service

router = APIRouter(
    prefix="/system",
    tags=["系统管理"],
    dependencies=[Depends(get_current_admin)],
)


class WelcomeUpdate(BaseModel):
    welcome_text: str = Field(default="", max_length=500)


class BrandingResponse(BaseModel):
    welcome_text: str
    has_logo: bool
    logo_version: int


def _branding_response() -> BrandingResponse:
    settings = branding_service.get_settings()
    return BrandingResponse(
        welcome_text=settings["welcome_text"],
        has_logo=branding_service.get_logo_path() is not None,
        logo_version=branding_service.logo_version(),
    )


@router.get("/branding", response_model=BrandingResponse)
async def get_branding():
    return _branding_response()


@router.put("/branding/welcome", response_model=BrandingResponse)
async def update_welcome(data: WelcomeUpdate):
    branding_service.set_welcome_text(data.welcome_text)
    return _branding_response()


@router.post("/branding/logo", response_model=BrandingResponse)
async def upload_logo(file: UploadFile = File(...)):
    ext = branding_service.LOGO_MIME_EXT.get(file.content_type or "")
    if not ext:
        raise HTTPException(status_code=400, detail="仅支持 PNG / JPG / SVG / WEBP 格式")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="文件为空")
    if len(content) > branding_service.MAX_LOGO_BYTES:
        raise HTTPException(status_code=400, detail="徽标文件不能超过 2MB")
    branding_service.save_logo(content, ext)
    return _branding_response()


@router.delete("/branding/logo", response_model=BrandingResponse)
async def delete_logo():
    branding_service.clear_logo()
    return _branding_response()


# ── SMS gateway configuration ──────────────────────────────────────────────
class SmsConfigResponse(BaseModel):
    enabled: bool
    endpoint: str
    has_appcode: bool
    content_template: str
    code_length: int
    code_ttl_seconds: int


class SmsConfigUpdate(BaseModel):
    enabled: bool | None = None
    endpoint: str | None = Field(default=None, max_length=512)
    appcode: str | None = Field(default=None, max_length=256)
    content_template: str | None = Field(default=None, max_length=500)
    code_length: int | None = Field(default=None, ge=4, le=8)
    code_ttl_seconds: int | None = Field(default=None, ge=60, le=1800)


class SmsTestRequest(BaseModel):
    mobile: str = Field(..., min_length=5, max_length=20)


class SmsTestResponse(BaseModel):
    ok: bool
    status: int
    response: str
    error: str


def _sms_response(cfg) -> SmsConfigResponse:
    return SmsConfigResponse(
        enabled=cfg.enabled,
        endpoint=cfg.endpoint,
        has_appcode=bool(cfg.appcode_encrypted),
        content_template=cfg.content_template,
        code_length=cfg.code_length,
        code_ttl_seconds=cfg.code_ttl_seconds,
    )


@router.get("/sms/config", response_model=SmsConfigResponse)
async def get_sms_config(db: AsyncSession = Depends(get_db)):
    cfg = await sms_service.get_config(db)
    return _sms_response(cfg)


@router.put("/sms/config", response_model=SmsConfigResponse)
async def update_sms_config(data: SmsConfigUpdate, db: AsyncSession = Depends(get_db)):
    if data.content_template is not None and "{code}" not in data.content_template:
        raise HTTPException(status_code=400, detail="内容模板必须包含 {code} 占位符")
    # Restrict the outbound SMS endpoint to HTTPS — blocks http:// SSRF targets
    # such as cloud metadata (169.254.169.254) and non-HTTP schemes.
    if data.endpoint is not None and not data.endpoint.strip().lower().startswith("https://"):
        raise HTTPException(status_code=400, detail="短信 API 地址必须以 https:// 开头")
    cfg = await sms_service.update_config(
        db,
        enabled=data.enabled,
        endpoint=data.endpoint,
        appcode=data.appcode,
        content_template=data.content_template,
        code_length=data.code_length,
        code_ttl_seconds=data.code_ttl_seconds,
    )
    return _sms_response(cfg)


@router.post("/sms/test", response_model=SmsTestResponse)
async def test_sms(data: SmsTestRequest, db: AsyncSession = Depends(get_db)):
    cfg = await sms_service.get_config(db)
    code = sms_service.generate_code(cfg.code_length)
    content = sms_service.render_content(cfg.content_template, code)
    result = await sms_service.send_sms(cfg, data.mobile, content)
    return SmsTestResponse(**result)
