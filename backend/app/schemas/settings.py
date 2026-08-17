from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


# ---- PrestaShop connection ----
class PrestashopConnectionIn(BaseModel):
    db_host: str = ""
    db_port: int = 3306
    db_name: str = ""
    db_user: str = ""
    db_password: str | None = None  # write-only; unchanged if omitted
    table_prefix: str = "ps_"
    api_url: str = ""
    api_key: str | None = None  # write-only; unchanged if omitted


class PrestashopConnectionOut(BaseModel):
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password_set: bool
    table_prefix: str
    api_url: str
    api_key_set: bool
    is_active: bool

    model_config = {"from_attributes": True}


# ---- SMTP ----
class SmtpConfigIn(BaseModel):
    host: str = ""
    port: int = 1025
    username: str = ""
    password: str | None = None  # write-only
    use_tls: bool = False
    use_starttls: bool = False
    from_email: EmailStr = "reports@example.com"
    from_name: str = "PrestaShop Reports"


class SmtpConfigOut(BaseModel):
    host: str
    port: int
    username: str
    password_set: bool
    use_tls: bool
    use_starttls: bool
    from_email: EmailStr
    from_name: str

    model_config = {"from_attributes": True}


class ConnectionTestResult(BaseModel):
    ok: bool
    path: str = Field(description="Which path was tested: 'db' or 'api'")
    detail: str
