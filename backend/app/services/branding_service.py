"""Branding service — logo + login-page welcome text.

File-based persistence in a mounted volume (mirrors dynamic_list_service),
so no DB migration is required. The logo is a single image file; metadata
(welcome text) lives in settings.json next to it.
"""
import json
import os
from pathlib import Path

BRANDING_DIR = Path(os.getenv("BRANDING_DIR", "/app/branding"))
SETTINGS_FILE = BRANDING_DIR / "settings.json"
LOGO_STEM = "logo"

# Accepted logo MIME types → file extension
LOGO_MIME_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/svg+xml": ".svg",
    "image/webp": ".webp",
}
_LOGO_EXTS = (".png", ".jpg", ".svg", ".webp")
MAX_LOGO_BYTES = 2 * 1024 * 1024  # 2 MB


def _ensure_dir() -> None:
    BRANDING_DIR.mkdir(parents=True, exist_ok=True)


def get_settings() -> dict:
    """Return branding settings with safe defaults."""
    _ensure_dir()
    data: dict = {"welcome_text": ""}
    if SETTINGS_FILE.exists():
        try:
            loaded = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update(loaded)
        except (ValueError, OSError):
            pass
    return {"welcome_text": str(data.get("welcome_text", "") or "")}


def _save_settings(data: dict) -> None:
    _ensure_dir()
    SETTINGS_FILE.write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8"
    )


def set_welcome_text(text: str) -> dict:
    data = get_settings()
    data["welcome_text"] = text or ""
    _save_settings(data)
    return data


def get_logo_path() -> Path | None:
    """Return the path to the current logo file, or None if unset."""
    _ensure_dir()
    for ext in _LOGO_EXTS:
        candidate = BRANDING_DIR / f"{LOGO_STEM}{ext}"
        if candidate.exists():
            return candidate
    return None


def logo_version() -> int:
    """Monotonic-ish version (file mtime) used for cache-busting; 0 if no logo."""
    path = get_logo_path()
    return int(path.stat().st_mtime) if path else 0


def clear_logo() -> None:
    for ext in _LOGO_EXTS:
        candidate = BRANDING_DIR / f"{LOGO_STEM}{ext}"
        if candidate.exists():
            candidate.unlink()


def save_logo(content: bytes, ext: str) -> None:
    """Replace the current logo with the given bytes (ext includes dot)."""
    _ensure_dir()
    clear_logo()
    (BRANDING_DIR / f"{LOGO_STEM}{ext}").write_bytes(content)
