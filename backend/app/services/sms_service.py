"""Cloud SMS gateway service (Aliyun Marketplace "content"-style API).

Send path is a plain HTTP POST:
    POST <endpoint>
    Authorization: APPCODE <appcode>
    Content-Type: application/x-www-form-urlencoded
    body: mobile=<phone>&content=<full urlencoded message>

The message content is fully composed by us (signature + code) from a
configurable template containing a ``{code}`` placeholder.
"""
import logging
import secrets

import requests
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models.sms_config import SMSConfig
from app.utils.encryption import decrypt_secret, encrypt_secret

logger = logging.getLogger(__name__)

DEFAULT_ENDPOINT = "https://zwp.market.alicloudapi.com/sms/sendv2"
DEFAULT_TEMPLATE = "【智能云】您的验证码是{code}。如非本人操作，请忽略本短信"
REQUEST_TIMEOUT = 10


async def get_config(db: AsyncSession) -> SMSConfig:
    """Return the single SMS config row, creating a default one if absent."""
    result = await db.execute(select(SMSConfig).order_by(SMSConfig.id).limit(1))
    cfg = result.scalar_one_or_none()
    if cfg is None:
        cfg = SMSConfig(
            enabled=False,
            endpoint=DEFAULT_ENDPOINT,
            content_template=DEFAULT_TEMPLATE,
            code_length=6,
            code_ttl_seconds=300,
        )
        db.add(cfg)
        await db.flush()
    return cfg


async def update_config(
    db: AsyncSession,
    *,
    enabled: bool | None = None,
    endpoint: str | None = None,
    appcode: str | None = None,
    content_template: str | None = None,
    code_length: int | None = None,
    code_ttl_seconds: int | None = None,
) -> SMSConfig:
    cfg = await get_config(db)
    if enabled is not None:
        cfg.enabled = enabled
    if endpoint is not None:
        cfg.endpoint = endpoint.strip() or DEFAULT_ENDPOINT
    if content_template is not None:
        cfg.content_template = content_template
    if code_length is not None:
        cfg.code_length = code_length
    if code_ttl_seconds is not None:
        cfg.code_ttl_seconds = code_ttl_seconds
    # Only overwrite the AppCode when a non-empty value is supplied, so the UI
    # can save other fields without re-entering the secret.
    if appcode:
        cfg.appcode_encrypted = encrypt_secret(appcode.strip())
    await db.flush()
    return cfg


def _decrypt_appcode(cfg: SMSConfig) -> str | None:
    if not cfg.appcode_encrypted:
        return None
    try:
        return decrypt_secret(cfg.appcode_encrypted)
    except Exception:  # noqa: BLE001 — corrupt/old ciphertext → treat as unset
        logger.warning("Failed to decrypt stored SMS AppCode")
        return None


def generate_code(length: int) -> str:
    length = max(4, min(length, 8))
    return "".join(secrets.choice("0123456789") for _ in range(length))


def render_content(template: str, code: str) -> str:
    """Substitute the {code} placeholder (plain replace — avoids str.format
    choking on other braces in the template)."""
    return template.replace("{code}", code)


async def send_sms(cfg: SMSConfig, mobile: str, content: str) -> dict:
    """Send one SMS. Returns a dict with ok/status/response/error (raw body
    included so the caller can inspect the provider's JSON)."""
    appcode = _decrypt_appcode(cfg)
    if not appcode:
        return {"ok": False, "status": 0, "response": "", "error": "未配置 AppCode"}

    def _do() -> requests.Response:
        return requests.post(
            cfg.endpoint,
            data={"mobile": mobile, "content": content},
            headers={
                "Authorization": f"APPCODE {appcode}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=REQUEST_TIMEOUT,
        )

    try:
        resp = await run_in_threadpool(_do)
    except Exception as exc:  # noqa: BLE001 — surface any transport error to the admin
        logger.warning("SMS send failed: %s", exc)
        return {"ok": False, "status": 0, "response": "", "error": f"请求失败: {exc}"}

    # Provider returns HTTP 200 even on business errors; the real verdict is in
    # the JSON body's ``error_code`` (0 = success), e.g. 201709 = content does
    # not match an approved template.
    body = resp.text
    ok = False
    error = ""
    try:
        data = resp.json()
    except ValueError:
        data = None

    if isinstance(data, dict):
        code = data.get("error_code")
        ok = resp.status_code == 200 and (code == 0 or code == "0")
        if not ok:
            reason = data.get("reason")
            error = str(reason) if reason else f"error_code={code}"
    else:
        # Non-JSON body — fall back to the HTTP status.
        ok = resp.status_code == 200
        if not ok:
            error = f"HTTP {resp.status_code}"

    return {
        "ok": ok,
        "status": resp.status_code,
        "response": body,
        "error": error,
    }
