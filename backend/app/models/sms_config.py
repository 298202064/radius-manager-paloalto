from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SMSConfig(Base):
    """Single-row configuration for the cloud SMS gateway (AppCode auth).

    The AppCode is stored Fernet-encrypted; only one row is ever used.
    """

    __tablename__ = "sms_config"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    endpoint: Mapped[str] = mapped_column(String(512), nullable=False)
    appcode_encrypted: Mapped[str | None] = mapped_column(String(512), nullable=True)
    content_template: Mapped[str] = mapped_column(Text, nullable=False)
    code_length: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("6"))
    code_ttl_seconds: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("300"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
